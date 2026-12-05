// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appTitle => 'Detector';

  @override
  String get tagline =>
      'Estimates the probability that a text was AI-generated. The result is a probability with an explanation, not a definitive verdict.';

  @override
  String get navScan => 'Scan';

  @override
  String get navHistory => 'History';

  @override
  String get navSubscription => 'Subscription';

  @override
  String get navSettings => 'Settings';

  @override
  String get demoBanner =>
      'Demo build with no server: no real sign-in and no text analysis.';

  @override
  String get signInTitle => 'Sign in to continue';

  @override
  String get signInSubtitle => 'An account is required for any scan.';

  @override
  String get email => 'Email';

  @override
  String get password => 'Password';

  @override
  String get signIn => 'Sign in';

  @override
  String get signUp => 'Create account';

  @override
  String get haveAccount => 'Have an account? Sign in';

  @override
  String get noAccount => 'No account? Create one';

  @override
  String get continueGoogle => 'Continue with Google';

  @override
  String get continueApple => 'Continue with Apple';

  @override
  String get orDivider => 'or';

  @override
  String get signOut => 'Sign out';

  @override
  String get checkEmail => 'We sent a confirmation link to your email.';

  @override
  String get tabPaste => 'Paste text';

  @override
  String get tabUpload => 'Upload file';

  @override
  String get pasteHint => 'Paste text here (Arabic or English)';

  @override
  String wordCount(int count, int max) {
    return '$count of $max words';
  }

  @override
  String wordLimitWarning(int max) {
    return 'The text exceeds $max words. Shorten it before scanning.';
  }

  @override
  String wordLimitNear(int max) {
    return 'The text is close to the $max-word limit.';
  }

  @override
  String get scanButton => 'Scan text';

  @override
  String get scanning => 'Analyzing…';

  @override
  String get queued => 'Long text, analyzing in the background…';

  @override
  String get chooseFile => 'Choose a file';

  @override
  String get fileFormats => 'PDF, DOCX or TXT, up to 25 MB and 25,000 words';

  @override
  String get fileTooLarge => 'The file is larger than 25 MB.';

  @override
  String selectedFile(String name) {
    return 'File: $name';
  }

  @override
  String get resultTitle => 'Result';

  @override
  String get scoreCaption => 'Probability that the text is AI-generated';

  @override
  String get labelLikelyHuman => 'Likely human';

  @override
  String get labelInconclusive => 'Inconclusive';

  @override
  String get labelLikelyAi => 'Likely AI-generated';

  @override
  String get paraHuman => 'Human';

  @override
  String get paraMixed => 'Mixed';

  @override
  String get paraAi => 'AI-generated';

  @override
  String get inconclusiveNote =>
      'Inconclusive: the signals are mixed and do not point either way.';

  @override
  String get contributions => 'Engine contributions';

  @override
  String get engineClassifier => 'Classifier';

  @override
  String get engineStatistics => 'Statistics';

  @override
  String get engineStructure => 'Structure';

  @override
  String get notAvailable => 'n/a';

  @override
  String get explanation => 'Explanation';

  @override
  String get paragraphs => 'Paragraphs';

  @override
  String paragraphN(int n) {
    return 'Paragraph $n';
  }

  @override
  String get exportPdf => 'Export PDF';

  @override
  String get exportDocx => 'Export DOCX';

  @override
  String get disclaimer =>
      'This result is a probabilistic estimate, not proof that the text was AI-generated.';

  @override
  String get historyEmpty => 'No scans yet.';

  @override
  String get historyTextGone => 'Text deleted';

  @override
  String get historyNote =>
      'Original text is deleted after 15 days; the score and date remain.';

  @override
  String words(int count) {
    return '$count words';
  }

  @override
  String trialStatus(int n, int total) {
    return 'Trial $n of $total';
  }

  @override
  String trialRemaining(String days) {
    return '$days days left';
  }

  @override
  String get trialNone => 'No trial started yet.';

  @override
  String get trialsUsedUp => 'Both free trials have been used.';

  @override
  String get startTrial => 'Start a free trial (3 days)';

  @override
  String get subscriptionActive => 'Subscription active';

  @override
  String subscriptionExpires(String date) {
    return 'Renews or ends on $date';
  }

  @override
  String get subscribe => 'Subscribe';

  @override
  String get restorePurchases => 'Restore purchases';

  @override
  String get storeUnavailable => 'The store is not available on this device.';

  @override
  String get needEntitlement => 'Start a trial or subscribe to scan.';

  @override
  String get language => 'Language';

  @override
  String get languageSystem => 'System language';

  @override
  String get theme => 'Appearance';

  @override
  String get themeSystem => 'Follow system';

  @override
  String get themeLight => 'Light';

  @override
  String get themeDark => 'Dark';

  @override
  String get privacy => 'Privacy';

  @override
  String get trainingOptOut => 'Don\'t use my data for training';

  @override
  String get trainingOptOutHelp =>
      'We only keep anonymized derived features, never the text.';

  @override
  String get deleteTexts => 'Delete all my texts';

  @override
  String get deleteTextsDone => 'Texts deleted.';

  @override
  String get deleteAccount => 'Delete account';

  @override
  String get deleteAccountConfirm =>
      'Your account and all your data will be deleted permanently. Are you sure?';

  @override
  String get cancel => 'Cancel';

  @override
  String get confirm => 'Confirm';

  @override
  String get privacyPolicy => 'Privacy policy';

  @override
  String get terms => 'Terms of use';

  @override
  String get pendingLegal => 'Draft pending legal review';

  @override
  String get errorGeneric => 'Something went wrong. Please try again.';

  @override
  String get errorNetwork => 'Could not reach the server.';

  @override
  String get retry => 'Retry';

  @override
  String get comingSoon => 'Under construction';

  @override
  String get errInvalidEmail => 'Enter a valid email address.';

  @override
  String get errWeakPassword => 'The password must be at least 8 characters.';

  @override
  String get errDemoNoServer =>
      'This build is not connected to a server, so Google and Apple sign-in are unavailable.';

  @override
  String get errDemoNoEngine =>
      'This build is not connected to the analysis server, so it cannot scan text. Install the server-connected build to get a real result.';
}
