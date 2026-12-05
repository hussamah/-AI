import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:material_ui/material_ui.dart' show GlobalMaterialLocalizations;
import 'package:intl/intl.dart' as intl;

import 'app_localizations_ar.dart';
import 'app_localizations_en.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegates.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        ...GlobalMaterialLocalizations.delegates,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('ar'),
    Locale('en'),
  ];

  /// No description provided for @appTitle.
  ///
  /// In ar, this message translates to:
  /// **'كشّاف النصوص'**
  String get appTitle;

  /// No description provided for @tagline.
  ///
  /// In ar, this message translates to:
  /// **'يقدّر احتمال أن يكون النص مكتوباً بالذكاء الاصطناعي. النتيجة احتمال مع تفسير، وليست حكماً قاطعاً.'**
  String get tagline;

  /// No description provided for @navScan.
  ///
  /// In ar, this message translates to:
  /// **'فحص'**
  String get navScan;

  /// No description provided for @navHistory.
  ///
  /// In ar, this message translates to:
  /// **'السجل'**
  String get navHistory;

  /// No description provided for @navSubscription.
  ///
  /// In ar, this message translates to:
  /// **'الاشتراك'**
  String get navSubscription;

  /// No description provided for @navSettings.
  ///
  /// In ar, this message translates to:
  /// **'الإعدادات'**
  String get navSettings;

  /// No description provided for @demoBanner.
  ///
  /// In ar, this message translates to:
  /// **'نسخة تجريبية غير مربوطة بالخادم: لا يوجد تسجيل دخول حقيقي ولا تحليل للنص.'**
  String get demoBanner;

  /// No description provided for @signInTitle.
  ///
  /// In ar, this message translates to:
  /// **'سجّل الدخول للمتابعة'**
  String get signInTitle;

  /// No description provided for @signInSubtitle.
  ///
  /// In ar, this message translates to:
  /// **'التسجيل مطلوب لإجراء أي فحص.'**
  String get signInSubtitle;

  /// No description provided for @email.
  ///
  /// In ar, this message translates to:
  /// **'البريد الإلكتروني'**
  String get email;

  /// No description provided for @password.
  ///
  /// In ar, this message translates to:
  /// **'كلمة المرور'**
  String get password;

  /// No description provided for @signIn.
  ///
  /// In ar, this message translates to:
  /// **'تسجيل الدخول'**
  String get signIn;

  /// No description provided for @signUp.
  ///
  /// In ar, this message translates to:
  /// **'إنشاء حساب'**
  String get signUp;

  /// No description provided for @haveAccount.
  ///
  /// In ar, this message translates to:
  /// **'لديك حساب؟ سجّل الدخول'**
  String get haveAccount;

  /// No description provided for @noAccount.
  ///
  /// In ar, this message translates to:
  /// **'ليس لديك حساب؟ أنشئ حساباً'**
  String get noAccount;

  /// No description provided for @continueGoogle.
  ///
  /// In ar, this message translates to:
  /// **'المتابعة باستخدام Google'**
  String get continueGoogle;

  /// No description provided for @continueApple.
  ///
  /// In ar, this message translates to:
  /// **'المتابعة باستخدام Apple'**
  String get continueApple;

  /// No description provided for @orDivider.
  ///
  /// In ar, this message translates to:
  /// **'أو'**
  String get orDivider;

  /// No description provided for @signOut.
  ///
  /// In ar, this message translates to:
  /// **'تسجيل الخروج'**
  String get signOut;

  /// No description provided for @checkEmail.
  ///
  /// In ar, this message translates to:
  /// **'أرسلنا رابط تأكيد إلى بريدك الإلكتروني.'**
  String get checkEmail;

  /// No description provided for @tabPaste.
  ///
  /// In ar, this message translates to:
  /// **'لصق نص'**
  String get tabPaste;

  /// No description provided for @tabUpload.
  ///
  /// In ar, this message translates to:
  /// **'رفع ملف'**
  String get tabUpload;

  /// No description provided for @pasteHint.
  ///
  /// In ar, this message translates to:
  /// **'الصق النص هنا (عربي أو إنجليزي)'**
  String get pasteHint;

  /// No description provided for @wordCount.
  ///
  /// In ar, this message translates to:
  /// **'{count} كلمة من {max}'**
  String wordCount(int count, int max);

  /// No description provided for @wordLimitWarning.
  ///
  /// In ar, this message translates to:
  /// **'تجاوز النص حد {max} كلمة. اختصره قبل الفحص.'**
  String wordLimitWarning(int max);

  /// No description provided for @wordLimitNear.
  ///
  /// In ar, this message translates to:
  /// **'اقترب النص من حد {max} كلمة.'**
  String wordLimitNear(int max);

  /// No description provided for @scanButton.
  ///
  /// In ar, this message translates to:
  /// **'افحص النص'**
  String get scanButton;

  /// No description provided for @scanning.
  ///
  /// In ar, this message translates to:
  /// **'جارٍ التحليل…'**
  String get scanning;

  /// No description provided for @queued.
  ///
  /// In ar, this message translates to:
  /// **'النص طويل، يُحلَّل في الخلفية…'**
  String get queued;

  /// No description provided for @chooseFile.
  ///
  /// In ar, this message translates to:
  /// **'اختر ملفاً'**
  String get chooseFile;

  /// No description provided for @fileFormats.
  ///
  /// In ar, this message translates to:
  /// **'PDF أو DOCX أو TXT، حتى 25 ميغابايت و25,000 كلمة'**
  String get fileFormats;

  /// No description provided for @fileTooLarge.
  ///
  /// In ar, this message translates to:
  /// **'الملف أكبر من 25 ميغابايت.'**
  String get fileTooLarge;

  /// No description provided for @selectedFile.
  ///
  /// In ar, this message translates to:
  /// **'الملف: {name}'**
  String selectedFile(String name);

  /// No description provided for @resultTitle.
  ///
  /// In ar, this message translates to:
  /// **'النتيجة'**
  String get resultTitle;

  /// No description provided for @scoreCaption.
  ///
  /// In ar, this message translates to:
  /// **'احتمال أن يكون النص مولَّداً بالذكاء الاصطناعي'**
  String get scoreCaption;

  /// No description provided for @labelLikelyHuman.
  ///
  /// In ar, this message translates to:
  /// **'يُرجَّح بشري'**
  String get labelLikelyHuman;

  /// No description provided for @labelInconclusive.
  ///
  /// In ar, this message translates to:
  /// **'غير حاسم'**
  String get labelInconclusive;

  /// No description provided for @labelLikelyAi.
  ///
  /// In ar, this message translates to:
  /// **'يُرجَّح مولَّد'**
  String get labelLikelyAi;

  /// No description provided for @paraHuman.
  ///
  /// In ar, this message translates to:
  /// **'بشري'**
  String get paraHuman;

  /// No description provided for @paraMixed.
  ///
  /// In ar, this message translates to:
  /// **'مختلط'**
  String get paraMixed;

  /// No description provided for @paraAi.
  ///
  /// In ar, this message translates to:
  /// **'مولَّد'**
  String get paraAi;

  /// No description provided for @inconclusiveNote.
  ///
  /// In ar, this message translates to:
  /// **'النتيجة غير حاسمة: المؤشرات متضاربة ولا تسمح بترجيح أي اتجاه.'**
  String get inconclusiveNote;

  /// No description provided for @contributions.
  ///
  /// In ar, this message translates to:
  /// **'مساهمة المحركات'**
  String get contributions;

  /// No description provided for @engineClassifier.
  ///
  /// In ar, this message translates to:
  /// **'المصنّف'**
  String get engineClassifier;

  /// No description provided for @engineStatistics.
  ///
  /// In ar, this message translates to:
  /// **'الإحصاء'**
  String get engineStatistics;

  /// No description provided for @engineStructure.
  ///
  /// In ar, this message translates to:
  /// **'البنية'**
  String get engineStructure;

  /// No description provided for @notAvailable.
  ///
  /// In ar, this message translates to:
  /// **'غير متاح'**
  String get notAvailable;

  /// No description provided for @explanation.
  ///
  /// In ar, this message translates to:
  /// **'التفسير'**
  String get explanation;

  /// No description provided for @paragraphs.
  ///
  /// In ar, this message translates to:
  /// **'الفقرات'**
  String get paragraphs;

  /// No description provided for @paragraphN.
  ///
  /// In ar, this message translates to:
  /// **'الفقرة {n}'**
  String paragraphN(int n);

  /// No description provided for @exportPdf.
  ///
  /// In ar, this message translates to:
  /// **'تصدير PDF'**
  String get exportPdf;

  /// No description provided for @exportDocx.
  ///
  /// In ar, this message translates to:
  /// **'تصدير DOCX'**
  String get exportDocx;

  /// No description provided for @disclaimer.
  ///
  /// In ar, this message translates to:
  /// **'هذه النتيجة تقدير احتمالي وليست دليلاً على أن النص مكتوب بالذكاء الاصطناعي.'**
  String get disclaimer;

  /// No description provided for @historyEmpty.
  ///
  /// In ar, this message translates to:
  /// **'لا توجد فحوص بعد.'**
  String get historyEmpty;

  /// No description provided for @historyTextGone.
  ///
  /// In ar, this message translates to:
  /// **'حُذف النص'**
  String get historyTextGone;

  /// No description provided for @historyNote.
  ///
  /// In ar, this message translates to:
  /// **'يُحذف النص الأصلي بعد 15 يوماً، وتبقى الدرجة والتاريخ.'**
  String get historyNote;

  /// No description provided for @words.
  ///
  /// In ar, this message translates to:
  /// **'{count} كلمة'**
  String words(int count);

  /// No description provided for @trialStatus.
  ///
  /// In ar, this message translates to:
  /// **'التجربة {n} من {total}'**
  String trialStatus(int n, int total);

  /// No description provided for @trialRemaining.
  ///
  /// In ar, this message translates to:
  /// **'متبقٍّ {days} يوم'**
  String trialRemaining(String days);

  /// No description provided for @trialNone.
  ///
  /// In ar, this message translates to:
  /// **'لم تبدأ أي تجربة بعد.'**
  String get trialNone;

  /// No description provided for @trialsUsedUp.
  ///
  /// In ar, this message translates to:
  /// **'استُخدمت التجربتان المجانيتان.'**
  String get trialsUsedUp;

  /// No description provided for @startTrial.
  ///
  /// In ar, this message translates to:
  /// **'ابدأ تجربة مجانية (3 أيام)'**
  String get startTrial;

  /// No description provided for @subscriptionActive.
  ///
  /// In ar, this message translates to:
  /// **'الاشتراك فعّال'**
  String get subscriptionActive;

  /// No description provided for @subscriptionExpires.
  ///
  /// In ar, this message translates to:
  /// **'ينتهي في {date}'**
  String subscriptionExpires(String date);

  /// No description provided for @subscribe.
  ///
  /// In ar, this message translates to:
  /// **'اشترك'**
  String get subscribe;

  /// No description provided for @restorePurchases.
  ///
  /// In ar, this message translates to:
  /// **'استعادة المشتريات'**
  String get restorePurchases;

  /// No description provided for @storeUnavailable.
  ///
  /// In ar, this message translates to:
  /// **'المتجر غير متاح على هذا الجهاز.'**
  String get storeUnavailable;

  /// No description provided for @needEntitlement.
  ///
  /// In ar, this message translates to:
  /// **'ابدأ تجربة أو اشترك لإجراء الفحص.'**
  String get needEntitlement;

  /// No description provided for @language.
  ///
  /// In ar, this message translates to:
  /// **'اللغة'**
  String get language;

  /// No description provided for @languageSystem.
  ///
  /// In ar, this message translates to:
  /// **'لغة النظام'**
  String get languageSystem;

  /// No description provided for @theme.
  ///
  /// In ar, this message translates to:
  /// **'المظهر'**
  String get theme;

  /// No description provided for @themeSystem.
  ///
  /// In ar, this message translates to:
  /// **'حسب النظام'**
  String get themeSystem;

  /// No description provided for @themeLight.
  ///
  /// In ar, this message translates to:
  /// **'فاتح'**
  String get themeLight;

  /// No description provided for @themeDark.
  ///
  /// In ar, this message translates to:
  /// **'داكن'**
  String get themeDark;

  /// No description provided for @privacy.
  ///
  /// In ar, this message translates to:
  /// **'الخصوصية'**
  String get privacy;

  /// No description provided for @trainingOptOut.
  ///
  /// In ar, this message translates to:
  /// **'عدم استخدام بياناتي في التدريب'**
  String get trainingOptOut;

  /// No description provided for @trainingOptOutHelp.
  ///
  /// In ar, this message translates to:
  /// **'نحتفظ فقط بخصائص مشتقة مجهولة الهوية، ولا نحتفظ بالنص.'**
  String get trainingOptOutHelp;

  /// No description provided for @deleteTexts.
  ///
  /// In ar, this message translates to:
  /// **'حذف كل نصوصي'**
  String get deleteTexts;

  /// No description provided for @deleteTextsDone.
  ///
  /// In ar, this message translates to:
  /// **'حُذفت النصوص.'**
  String get deleteTextsDone;

  /// No description provided for @deleteAccount.
  ///
  /// In ar, this message translates to:
  /// **'حذف الحساب'**
  String get deleteAccount;

  /// No description provided for @deleteAccountConfirm.
  ///
  /// In ar, this message translates to:
  /// **'سيُحذف حسابك وكل بياناتك نهائياً. هل أنت متأكد؟'**
  String get deleteAccountConfirm;

  /// No description provided for @cancel.
  ///
  /// In ar, this message translates to:
  /// **'إلغاء'**
  String get cancel;

  /// No description provided for @confirm.
  ///
  /// In ar, this message translates to:
  /// **'تأكيد'**
  String get confirm;

  /// No description provided for @privacyPolicy.
  ///
  /// In ar, this message translates to:
  /// **'سياسة الخصوصية'**
  String get privacyPolicy;

  /// No description provided for @terms.
  ///
  /// In ar, this message translates to:
  /// **'شروط الاستخدام'**
  String get terms;

  /// No description provided for @pendingLegal.
  ///
  /// In ar, this message translates to:
  /// **'مسودة بانتظار المراجعة القانونية'**
  String get pendingLegal;

  /// No description provided for @errorGeneric.
  ///
  /// In ar, this message translates to:
  /// **'حدث خطأ. حاول مرة أخرى.'**
  String get errorGeneric;

  /// No description provided for @errorNetwork.
  ///
  /// In ar, this message translates to:
  /// **'تعذّر الاتصال بالخادم.'**
  String get errorNetwork;

  /// No description provided for @retry.
  ///
  /// In ar, this message translates to:
  /// **'إعادة المحاولة'**
  String get retry;

  /// No description provided for @comingSoon.
  ///
  /// In ar, this message translates to:
  /// **'قيد الإنشاء'**
  String get comingSoon;

  /// No description provided for @errInvalidEmail.
  ///
  /// In ar, this message translates to:
  /// **'أدخل بريداً إلكترونياً صحيحاً.'**
  String get errInvalidEmail;

  /// No description provided for @errWeakPassword.
  ///
  /// In ar, this message translates to:
  /// **'كلمة المرور يجب أن تكون 8 أحرف على الأقل.'**
  String get errWeakPassword;

  /// No description provided for @errDemoNoServer.
  ///
  /// In ar, this message translates to:
  /// **'هذه النسخة غير مربوطة بخادم، لذلك الدخول عبر Google وApple غير متاح.'**
  String get errDemoNoServer;

  /// No description provided for @errDemoNoEngine.
  ///
  /// In ar, this message translates to:
  /// **'هذه النسخة غير مربوطة بخادم التحليل، لذلك لا يمكن فحص النص. ثبّت النسخة المربوطة بالخادم لتحصل على نتيجة حقيقية.'**
  String get errDemoNoEngine;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['ar', 'en'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'ar':
      return AppLocalizationsAr();
    case 'en':
      return AppLocalizationsEn();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
