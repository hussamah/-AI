import 'package:material_ui/material_ui.dart';

/// Brand and paragraph colors from the product spec.
abstract final class AppColors {
  static const primary = Color(0xFF0F4C5C);

  // Paragraph coloring. Always paired with an icon and a text label
  // so the meaning never depends on color alone.
  static const humanLight = Color(0xFFD7F2DC);
  static const mixedLight = Color(0xFFFFE9B8);
  static const aiLight = Color(0xFFF9D2D0);
  static const humanDark = Color(0xFF1E4D2B);
  static const mixedDark = Color(0xFF5C4413);
  static const aiDark = Color(0xFF5E2220);
}

abstract final class AppTheme {
  static const arabicFont = 'NotoSansArabic';
  static const latinFont = 'Inter';

  static ThemeData light(Locale locale) => _build(Brightness.light, locale);
  static ThemeData dark(Locale locale) => _build(Brightness.dark, locale);

  static ThemeData _build(Brightness brightness, Locale locale) {
    final isArabic = locale.languageCode == 'ar';
    return ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(
        seedColor: AppColors.primary,
        primary: brightness == Brightness.light ? AppColors.primary : null,
        brightness: brightness,
      ),
      // Arabic text uses Noto Sans Arabic; Latin falls back to Inter, and vice versa,
      // so mixed Arabic/English text renders with proper glyphs in both scripts.
      fontFamily: isArabic ? arabicFont : latinFont,
      fontFamilyFallback: isArabic ? const [latinFont] : const [arabicFont],
    );
  }
}
