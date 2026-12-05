import 'dart:async';
import 'dart:typed_data';

import '../models.dart';
import '../word_count.dart';
import 'backend.dart';

/// Offline demo used when no backend is configured. It never analyzes text: the app
/// never runs detection on the device. Scans are refused unless [sampleResults] is set
/// (tests and screenshots only), so a demo build cannot show a score that looks real.
class DemoBackend implements Backend {
  DemoBackend({this.sampleResults = false});

  /// Return fixed sample results instead of refusing scans. For tests only.
  final bool sampleResults;
  final _auth = StreamController<bool>.broadcast();
  bool _signedIn = false;
  bool _optOut = false;
  int _trials = 0;
  DateTime? _trialEnds;
  final _items = <HistoryItem>[];
  final _results = <String, ScanResult>{};

  @override
  bool get isDemo => true;
  @override
  bool get signedIn => _signedIn;
  @override
  Stream<bool> get authChanges => _auth.stream;

  void _setSignedIn(bool v) {
    _signedIn = v;
    _auth.add(v);
  }

  static final _emailPattern = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

  void _checkCredentials(String email, String password) {
    if (!_emailPattern.hasMatch(email)) {
      throw ApiException(400, 'invalid_email');
    }
    if (password.length < 8) {
      throw ApiException(400, 'weak_password');
    }
  }

  @override
  Future<void> signInWithEmail(String email, String password) async {
    _checkCredentials(email, password);
    _setSignedIn(true);
  }

  @override
  Future<bool> signUpWithEmail(String email, String password) async {
    _checkCredentials(email, password);
    _setSignedIn(true);
    return false;
  }

  @override
  Future<void> signInWithGoogle() async =>
      throw ApiException(503, 'demo_no_server');
  @override
  Future<void> signInWithApple() async =>
      throw ApiException(503, 'demo_no_server');
  @override
  Future<void> signOut() async => _setSignedIn(false);

  bool get _canScan =>
      _trialEnds != null && _trialEnds!.isAfter(DateTime.now());

  @override
  Future<ScanResult> scanText(String text) async {
    if (!sampleResults) throw ApiException(503, 'demo_no_engine');
    if (!_canScan) throw ApiException(402, 'no_entitlement');
    await Future<void>.delayed(const Duration(milliseconds: 600));
    final paras = splitParagraphs(text);
    final id = 'demo-${_items.length + 1}';
    final labels = [
      ResultLabel.likelyHuman,
      ResultLabel.inconclusive,
      ResultLabel.likelyAi,
    ];
    final scores = [0.22, 0.51, 0.81];
    final r = ScanResult(
      id: id,
      score: 0.51,
      label: ResultLabel.inconclusive,
      engines: {'classifier': 0.55, 'statistics': 0.46, 'structure': 0.30},
      weights: {'classifier': 0.6, 'statistics': 0.3, 'structure': 0.1},
      paragraphs: [
        for (var i = 0; i < paras.length; i++)
          ParagraphScore(
            index: i,
            score: scores[i % 3],
            label: labels[i % 3],
            text: paras[i],
          ),
      ],
      explanationAr: const [
        'هذه نتيجة تجريبية للعرض فقط، ولم يُحلَّل النص.',
        'النتيجة غير حاسمة (51%): المؤشرات متضاربة ولا تسمح بترجيح أي اتجاه.',
        'أطوال الجمل متنوعة، وهذا شائع في الكتابة البشرية.',
        'يتكرر استخدام عبارات ربط نمطية (مثل «علاوة على ذلك»).',
      ],
      explanationEn: const [
        'This is a demo result for display only; the text was not analyzed.',
        'The result is inconclusive (51%): the signals are mixed and do not point either way.',
        'Sentence lengths vary a lot, which is common in human writing.',
        'Stock transition phrases (such as "moreover") appear often.',
      ],
    );
    _results[id] = r;
    _items.insert(
      0,
      HistoryItem(
        id: id,
        createdAt: DateTime.now(),
        status: 'done',
        wordCount: countWords(text),
        score: r.score,
        label: r.label,
        textAvailable: true,
      ),
    );
    return r;
  }

  @override
  Future<ScanResult> scanFile(String filename, Uint8List bytes) =>
      scanText('ملف تجريبي: $filename\n\nDemo file: $filename');

  @override
  Future<List<HistoryItem>> history() async => List.of(_items);
  @override
  Future<ScanResult> result(String id) async => _results[id]!;
  @override
  Future<Uint8List> report(
    String id, {
    required String format,
    required String lang,
  }) async => throw ApiException(503, 'demo_no_reports');

  Entitlement _ent() => Entitlement(
    trialNumber: _trials,
    trialsTotal: 2,
    trialActive: _canScan,
    trialDaysRemaining: _canScan
        ? _trialEnds!.difference(DateTime.now()).inHours / 24
        : null,
    subscriptionActive: false,
    canScan: _canScan,
  );

  @override
  Future<Entitlement> entitlement() async => _ent();
  @override
  Future<Entitlement> startTrial() async {
    if (_canScan) throw ApiException(409, 'trial_active');
    if (_trials >= 2) throw ApiException(409, 'no_trials_left');
    _trials++;
    _trialEnds = DateTime.now().add(const Duration(days: 3));
    return _ent();
  }

  @override
  Future<Entitlement> verifyPurchase({
    required String store,
    required String productId,
    required String token,
    String? userStoreId,
  }) async => throw ApiException(503, 'demo_no_purchases');

  @override
  Future<Profile> profile() async => Profile(trainingOptOut: _optOut);
  @override
  Future<Profile> setTrainingOptOut(bool value) async {
    _optOut = value;
    return Profile(trainingOptOut: value);
  }

  @override
  Future<void> deleteAllTexts() async {}
  @override
  Future<void> deleteAccount() async {
    _items.clear();
    _results.clear();
    _trials = 0;
    _trialEnds = null;
    _setSignedIn(false);
  }
}
