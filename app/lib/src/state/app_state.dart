import 'dart:async';

import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../backend/backend.dart';
import '../models.dart';

/// App-wide state: session, language and theme preferences, entitlement.
/// No user text is ever persisted on the device.
class AppState extends ChangeNotifier {
  AppState(this.backend) {
    _signedIn = backend.signedIn;
    _sub = backend.authChanges.listen((v) {
      _signedIn = v;
      if (v) refreshEntitlement();
      notifyListeners();
    });
  }

  final Backend backend;
  late final StreamSubscription<bool> _sub;
  bool _signedIn = false;
  Locale? _locale;
  ThemeMode _themeMode = ThemeMode.system;
  Entitlement? entitlement;

  bool get signedIn => _signedIn;
  Locale? get locale => _locale;
  ThemeMode get themeMode => _themeMode;

  Future<void> loadPreferences() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final l = prefs.getString('locale');
      _locale = l == null ? null : Locale(l);
      _themeMode = ThemeMode.values.byName(
        prefs.getString('theme') ?? 'system',
      );
    } catch (_) {
      // Preferences are a convenience; defaults apply if unavailable.
    }
    notifyListeners();
  }

  Future<void> setLocale(Locale? locale) async {
    _locale = locale;
    notifyListeners();
    try {
      final prefs = await SharedPreferences.getInstance();
      locale == null
          ? await prefs.remove('locale')
          : await prefs.setString('locale', locale.languageCode);
    } catch (_) {}
  }

  Future<void> setThemeMode(ThemeMode mode) async {
    _themeMode = mode;
    notifyListeners();
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('theme', mode.name);
    } catch (_) {}
  }

  Future<void> refreshEntitlement() async {
    try {
      entitlement = await backend.entitlement();
      notifyListeners();
    } catch (_) {}
  }

  void setEntitlement(Entitlement e) {
    entitlement = e;
    notifyListeners();
  }

  @override
  void dispose() {
    _sub.cancel();
    super.dispose();
  }
}
