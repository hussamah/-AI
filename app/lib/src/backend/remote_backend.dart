import 'dart:async';
import 'dart:convert';
import 'dart:io' show Platform;
import 'dart:math';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:http/http.dart' as http;
import 'package:sign_in_with_apple/sign_in_with_apple.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import '../config.dart';
import '../models.dart';
import 'backend.dart';

/// Talks to Supabase Auth for sign-in and to the Detector API for everything else.
class RemoteBackend implements Backend {
  RemoteBackend({http.Client? client}) : _http = client ?? http.Client() {
    // Free hosting tiers sleep when idle: wake the API while the user signs in.
    unawaited(
      _http
          .get(Uri.parse('${AppConfig.apiBaseUrl}/health'))
          .timeout(const Duration(seconds: 90))
          .then((_) {}, onError: (_) {}),
    );
  }

  final http.Client _http;
  static const _redirect = 'app.detector.detector://login-callback';

  GoTrueClient get _auth => Supabase.instance.client.auth;

  @override
  bool get isDemo => false;

  @override
  bool get signedIn => _auth.currentSession != null;

  @override
  Stream<bool> get authChanges =>
      _auth.onAuthStateChange.map((s) => s.session != null);

  @override
  Future<void> signInWithEmail(String email, String password) =>
      _auth.signInWithPassword(email: email, password: password);

  @override
  Future<bool> signUpWithEmail(String email, String password) async {
    final res = await _auth.signUp(
      email: email,
      password: password,
      emailRedirectTo: _redirect,
    );
    return res.session == null;
  }

  @override
  Future<void> signInWithGoogle() =>
      _auth.signInWithOAuth(OAuthProvider.google, redirectTo: _redirect);

  @override
  Future<void> signInWithApple() async {
    if (Platform.isIOS || Platform.isMacOS) {
      // Native Sign in with Apple (required on iOS when third-party sign-in is offered).
      final rawNonce = _nonce();
      final credential = await SignInWithApple.getAppleIDCredential(
        scopes: [AppleIDAuthorizationScopes.email],
        nonce: sha256.convert(utf8.encode(rawNonce)).toString(),
      );
      final idToken = credential.identityToken;
      if (idToken == null) throw ApiException(401, 'apple_no_token');
      await _auth.signInWithIdToken(
        provider: OAuthProvider.apple,
        idToken: idToken,
        nonce: rawNonce,
      );
    } else {
      await _auth.signInWithOAuth(OAuthProvider.apple, redirectTo: _redirect);
    }
  }

  String _nonce([int length = 32]) {
    const chars =
        '0123456789ABCDEFGHIJKLMNOPQRSTUVXYZabcdefghijklmnopqrstuvwxyz-._';
    final r = Random.secure();
    return List.generate(length, (_) => chars[r.nextInt(chars.length)]).join();
  }

  @override
  Future<void> signOut() => _auth.signOut();

  Map<String, String> _headers({bool json = true}) {
    final token = _auth.currentSession?.accessToken;
    if (token == null) throw ApiException(401, 'signed_out');
    return {
      'Authorization': 'Bearer $token',
      if (json) 'Content-Type': 'application/json',
    };
  }

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse('${AppConfig.apiBaseUrl}$path').replace(queryParameters: query);

  dynamic _decode(http.Response r) {
    if (r.statusCode >= 200 && r.statusCode < 300) {
      return r.body.isEmpty ? null : jsonDecode(utf8.decode(r.bodyBytes));
    }
    var code = 'http_${r.statusCode}';
    String? message;
    try {
      final detail = (jsonDecode(utf8.decode(r.bodyBytes)) as Map)['detail'];
      if (detail is Map) {
        code = detail['code'] as String? ?? code;
        message = detail['message'] as String?;
      }
    } catch (_) {}
    throw ApiException(r.statusCode, code, message);
  }

  Future<dynamic> _get(String path, [Map<String, String>? q]) async =>
      _decode(await _http.get(_uri(path, q), headers: _headers()));

  Future<dynamic> _send(String method, String path, [Object? body]) async {
    final req = http.Request(method, _uri(path))..headers.addAll(_headers());
    if (body != null) req.body = jsonEncode(body);
    return _decode(await http.Response.fromStream(await _http.send(req)));
  }

  Future<ScanResult> _finish(
    Map<String, dynamic> created, {
    String? text,
  }) async {
    final id = created['id'] as String;
    if (created['result'] != null) {
      return ScanResult.fromJson(
        id,
        created['result'] as Map<String, dynamic>,
        sourceText: text,
      );
    }
    // Background job: poll with growing intervals.
    var wait = const Duration(seconds: 1);
    for (var i = 0; i < 60; i++) {
      await Future<void>.delayed(wait);
      final status = await _get('/v1/scans/$id') as Map<String, dynamic>;
      if (status['status'] == 'done') return result(id, text: text);
      if (status['status'] == 'failed') {
        throw ApiException(500, 'analysis_failed');
      }
      if (wait < const Duration(seconds: 5)) wait *= 2;
    }
    throw ApiException(504, 'timeout');
  }

  @override
  Future<ScanResult> scanText(String text) async {
    final created = await _send('POST', '/v1/scans', {
      'text': text,
    }) as Map<String, dynamic>;
    return _finish(created, text: text);
  }

  @override
  Future<ScanResult> scanFile(String filename, Uint8List bytes) async {
    final req = http.MultipartRequest('POST', _uri('/v1/scans/file'))
      ..headers.addAll(_headers(json: false))
      ..files.add(
        http.MultipartFile.fromBytes('file', bytes, filename: filename),
      );
    final created = _decode(
      await http.Response.fromStream(await _http.send(req)),
    ) as Map<String, dynamic>;
    return _finish(created);
  }

  @override
  Future<List<HistoryItem>> history() async {
    final body = await _get('/v1/scans') as Map<String, dynamic>;
    return [
      for (final j in (body['items'] as List).cast<Map<String, dynamic>>())
        HistoryItem.fromJson(j),
    ];
  }

  @override
  Future<ScanResult> result(String id, {String? text}) async =>
      ScanResult.fromJson(
        id,
        await _get('/v1/scans/$id/result') as Map<String, dynamic>,
        sourceText: text,
      );

  @override
  Future<Uint8List> report(
    String id, {
    required String format,
    required String lang,
  }) async {
    final r = await _http.get(
      _uri('/v1/scans/$id/report', {'format': format, 'lang': lang}),
      headers: _headers(json: false),
    );
    if (r.statusCode != 200) _decode(r);
    return r.bodyBytes;
  }

  @override
  Future<Entitlement> entitlement() async => Entitlement.fromJson(
    await _get('/v1/me/entitlement') as Map<String, dynamic>,
  );

  @override
  Future<Entitlement> startTrial() async => Entitlement.fromJson(
    await _send('POST', '/v1/me/trials') as Map<String, dynamic>,
  );

  @override
  Future<Entitlement> verifyPurchase({
    required String store,
    required String productId,
    required String token,
    String? userStoreId,
  }) async => Entitlement.fromJson(
    await _send('POST', '/v1/purchases/verify', {
      'store': store,
      'product_id': productId,
      'token': token,
      'user_store_id': ?userStoreId,
    }) as Map<String, dynamic>,
  );

  @override
  Future<Profile> profile() async {
    final me = await _get('/v1/me') as Map<String, dynamic>;
    return Profile(
      trainingOptOut: (me['profile'] as Map)['training_opt_out'] as bool,
    );
  }

  @override
  Future<Profile> setTrainingOptOut(bool value) async {
    final p = await _send('PUT', '/v1/me/training-opt-out', {
      'opt_out': value,
    }) as Map;
    return Profile(trainingOptOut: p['training_opt_out'] as bool);
  }

  @override
  Future<void> deleteAllTexts() => _send('DELETE', '/v1/scans/text');

  @override
  Future<void> deleteAccount() async {
    await _send('DELETE', '/v1/me');
    await _auth.signOut();
  }
}
