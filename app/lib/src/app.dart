import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import 'backend/backend.dart';
import 'backend/demo_backend.dart';
import 'screens/sign_in_screen.dart';
import 'shell/home_shell.dart';
import 'state/app_state.dart';
import 'theme/app_theme.dart';

class DetectorApp extends StatelessWidget {
  const DetectorApp({super.key, this.locale, this.backend, this.state});

  /// Forces a locale (tests). Otherwise the user's choice or the device locale applies.
  final Locale? locale;
  final Backend? backend;
  final AppState? state;

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider<AppState>(
      create: (_) => state ?? AppState(backend ?? DemoBackend()),
      child: Consumer<AppState>(
        builder: (context, app, _) => MaterialApp(
          onGenerateTitle: (context) => AppLocalizations.of(context).appTitle,
          debugShowCheckedModeBanner: false,
          locale: locale ?? app.locale,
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
          themeMode: app.themeMode,
          builder: (context, child) {
            final current = Localizations.localeOf(context);
            final dark = switch (app.themeMode) {
              ThemeMode.dark => true,
              ThemeMode.light => false,
              ThemeMode.system =>
                MediaQuery.platformBrightnessOf(context) == Brightness.dark,
            };
            return Theme(
              data: dark ? AppTheme.dark(current) : AppTheme.light(current),
              child: child!,
            );
          },
          home: app.signedIn ? const HomeShell() : const SignInScreen(),
        ),
      ),
    );
  }
}
