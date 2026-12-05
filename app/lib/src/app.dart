import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import 'shell/home_shell.dart';
import 'theme/app_theme.dart';

class DetectorApp extends StatelessWidget {
  const DetectorApp({super.key, this.locale});

  /// Null follows the device locale. Arabic is the first supported locale (RTL-first).
  final Locale? locale;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      onGenerateTitle: (context) => AppLocalizations.of(context).appTitle,
      debugShowCheckedModeBanner: false,
      locale: locale,
      supportedLocales: AppLocalizations.supportedLocales,
      // `delegates` (plural) also registers Cupertino localizations, so iOS-style
      // widgets get Arabic strings too.
      localizationsDelegates: const [
        AppLocalizations.delegate,
        ...GlobalMaterialLocalizations.delegates,
      ],
      localeResolutionCallback: (device, supported) {
        for (final l in supported) {
          if (l.languageCode == device?.languageCode) return l;
        }
        return const Locale('ar');
      },
      themeMode: ThemeMode.system,
      builder: (context, child) {
        final current = Localizations.localeOf(context);
        return Theme(
          data: MediaQuery.platformBrightnessOf(context) == Brightness.dark
              ? AppTheme.dark(current)
              : AppTheme.light(current),
          child: child!,
        );
      },
      home: const HomeShell(),
    );
  }
}
