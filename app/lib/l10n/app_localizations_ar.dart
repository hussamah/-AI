// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Arabic (`ar`).
class AppLocalizationsAr extends AppLocalizations {
  AppLocalizationsAr([String locale = 'ar']) : super(locale);

  @override
  String get appTitle => 'كشّاف النصوص';

  @override
  String get tagline =>
      'يقدّر احتمال أن يكون النص مكتوباً بالذكاء الاصطناعي. النتيجة احتمال مع تفسير، وليست حكماً قاطعاً.';

  @override
  String get navScan => 'فحص';

  @override
  String get navHistory => 'السجل';

  @override
  String get navSubscription => 'الاشتراك';

  @override
  String get navSettings => 'الإعدادات';

  @override
  String get comingSoon => 'قيد الإنشاء: المرحلة 3';
}
