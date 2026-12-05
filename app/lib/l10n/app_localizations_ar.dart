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
  String get demoBanner =>
      'نسخة تجريبية غير مربوطة بالخادم: لا يوجد تسجيل دخول حقيقي ولا تحليل للنص.';

  @override
  String get signInTitle => 'سجّل الدخول للمتابعة';

  @override
  String get signInSubtitle => 'التسجيل مطلوب لإجراء أي فحص.';

  @override
  String get email => 'البريد الإلكتروني';

  @override
  String get password => 'كلمة المرور';

  @override
  String get signIn => 'تسجيل الدخول';

  @override
  String get signUp => 'إنشاء حساب';

  @override
  String get haveAccount => 'لديك حساب؟ سجّل الدخول';

  @override
  String get noAccount => 'ليس لديك حساب؟ أنشئ حساباً';

  @override
  String get continueGoogle => 'المتابعة باستخدام Google';

  @override
  String get continueApple => 'المتابعة باستخدام Apple';

  @override
  String get orDivider => 'أو';

  @override
  String get signOut => 'تسجيل الخروج';

  @override
  String get checkEmail => 'أرسلنا رابط تأكيد إلى بريدك الإلكتروني.';

  @override
  String get tabPaste => 'لصق نص';

  @override
  String get tabUpload => 'رفع ملف';

  @override
  String get pasteHint => 'الصق النص هنا (عربي أو إنجليزي)';

  @override
  String wordCount(int count, int max) {
    return '$count كلمة من $max';
  }

  @override
  String wordLimitWarning(int max) {
    return 'تجاوز النص حد $max كلمة. اختصره قبل الفحص.';
  }

  @override
  String wordLimitNear(int max) {
    return 'اقترب النص من حد $max كلمة.';
  }

  @override
  String get scanButton => 'افحص النص';

  @override
  String get scanning => 'جارٍ التحليل…';

  @override
  String get queued => 'النص طويل، يُحلَّل في الخلفية…';

  @override
  String get chooseFile => 'اختر ملفاً';

  @override
  String get fileFormats => 'PDF أو DOCX أو TXT، حتى 25 ميغابايت و25,000 كلمة';

  @override
  String get fileTooLarge => 'الملف أكبر من 25 ميغابايت.';

  @override
  String selectedFile(String name) {
    return 'الملف: $name';
  }

  @override
  String get resultTitle => 'النتيجة';

  @override
  String get scoreCaption => 'احتمال أن يكون النص مولَّداً بالذكاء الاصطناعي';

  @override
  String get labelLikelyHuman => 'يُرجَّح بشري';

  @override
  String get labelInconclusive => 'غير حاسم';

  @override
  String get labelLikelyAi => 'يُرجَّح مولَّد';

  @override
  String get paraHuman => 'بشري';

  @override
  String get paraMixed => 'مختلط';

  @override
  String get paraAi => 'مولَّد';

  @override
  String get inconclusiveNote =>
      'النتيجة غير حاسمة: المؤشرات متضاربة ولا تسمح بترجيح أي اتجاه.';

  @override
  String get contributions => 'مساهمة المحركات';

  @override
  String get engineClassifier => 'المصنّف';

  @override
  String get engineStatistics => 'الإحصاء';

  @override
  String get engineStructure => 'البنية';

  @override
  String get notAvailable => 'غير متاح';

  @override
  String get explanation => 'التفسير';

  @override
  String get paragraphs => 'الفقرات';

  @override
  String paragraphN(int n) {
    return 'الفقرة $n';
  }

  @override
  String get exportPdf => 'تصدير PDF';

  @override
  String get exportDocx => 'تصدير DOCX';

  @override
  String get disclaimer =>
      'هذه النتيجة تقدير احتمالي وليست دليلاً على أن النص مكتوب بالذكاء الاصطناعي.';

  @override
  String get historyEmpty => 'لا توجد فحوص بعد.';

  @override
  String get historyTextGone => 'حُذف النص';

  @override
  String get historyNote =>
      'يُحذف النص الأصلي بعد 15 يوماً، وتبقى الدرجة والتاريخ.';

  @override
  String words(int count) {
    return '$count كلمة';
  }

  @override
  String trialStatus(int n, int total) {
    return 'التجربة $n من $total';
  }

  @override
  String trialRemaining(String days) {
    return 'متبقٍّ $days يوم';
  }

  @override
  String get trialNone => 'لم تبدأ أي تجربة بعد.';

  @override
  String get trialsUsedUp => 'استُخدمت التجربتان المجانيتان.';

  @override
  String get startTrial => 'ابدأ تجربة مجانية (3 أيام)';

  @override
  String get subscriptionActive => 'الاشتراك فعّال';

  @override
  String subscriptionExpires(String date) {
    return 'ينتهي في $date';
  }

  @override
  String get subscribe => 'اشترك';

  @override
  String get restorePurchases => 'استعادة المشتريات';

  @override
  String get storeUnavailable => 'المتجر غير متاح على هذا الجهاز.';

  @override
  String get needEntitlement => 'ابدأ تجربة أو اشترك لإجراء الفحص.';

  @override
  String get language => 'اللغة';

  @override
  String get languageSystem => 'لغة النظام';

  @override
  String get theme => 'المظهر';

  @override
  String get themeSystem => 'حسب النظام';

  @override
  String get themeLight => 'فاتح';

  @override
  String get themeDark => 'داكن';

  @override
  String get privacy => 'الخصوصية';

  @override
  String get trainingOptOut => 'عدم استخدام بياناتي في التدريب';

  @override
  String get trainingOptOutHelp =>
      'نحتفظ فقط بخصائص مشتقة مجهولة الهوية، ولا نحتفظ بالنص.';

  @override
  String get deleteTexts => 'حذف كل نصوصي';

  @override
  String get deleteTextsDone => 'حُذفت النصوص.';

  @override
  String get deleteAccount => 'حذف الحساب';

  @override
  String get deleteAccountConfirm =>
      'سيُحذف حسابك وكل بياناتك نهائياً. هل أنت متأكد؟';

  @override
  String get cancel => 'إلغاء';

  @override
  String get confirm => 'تأكيد';

  @override
  String get privacyPolicy => 'سياسة الخصوصية';

  @override
  String get terms => 'شروط الاستخدام';

  @override
  String get pendingLegal => 'مسودة بانتظار المراجعة القانونية';

  @override
  String get errorGeneric => 'حدث خطأ. حاول مرة أخرى.';

  @override
  String get errorNetwork => 'تعذّر الاتصال بالخادم.';

  @override
  String get retry => 'إعادة المحاولة';

  @override
  String get comingSoon => 'قيد الإنشاء';

  @override
  String get errInvalidEmail => 'أدخل بريداً إلكترونياً صحيحاً.';

  @override
  String get errWeakPassword => 'كلمة المرور يجب أن تكون 8 أحرف على الأقل.';

  @override
  String get errDemoNoServer =>
      'هذه النسخة غير مربوطة بخادم، لذلك الدخول عبر Google وApple غير متاح.';

  @override
  String get errDemoNoEngine =>
      'هذه النسخة غير مربوطة بخادم التحليل، لذلك لا يمكن فحص النص. ثبّت النسخة المربوطة بالخادم لتحصل على نتيجة حقيقية.';
}
