import 'dart:typed_data';

import '../models.dart';

/// Everything the app needs from the server. Detection logic lives only on the server.
abstract class Backend {
  bool get isDemo;
  bool get signedIn;
  Stream<bool> get authChanges;

  Future<void> signInWithEmail(String email, String password);

  /// Returns true when the account still needs email confirmation.
  Future<bool> signUpWithEmail(String email, String password);
  Future<void> signInWithGoogle();
  Future<void> signInWithApple();
  Future<void> signOut();

  /// Returns a result immediately for short texts, or after polling a background job.
  Future<ScanResult> scanText(String text);
  Future<ScanResult> scanFile(String filename, Uint8List bytes);
  Future<List<HistoryItem>> history();
  Future<ScanResult> result(String id);
  Future<Uint8List> report(
    String id, {
    required String format,
    required String lang,
  });

  Future<Entitlement> entitlement();
  Future<Entitlement> startTrial();
  Future<Entitlement> verifyPurchase({
    required String store,
    required String productId,
    required String token,
    String? userStoreId,
  });

  Future<Profile> profile();
  Future<Profile> setTrainingOptOut(bool value);
  Future<void> deleteAllTexts();
  Future<void> deleteAccount();
}
