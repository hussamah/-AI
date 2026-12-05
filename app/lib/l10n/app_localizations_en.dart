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
  String get comingSoon => 'Under construction: Phase 3';
}
