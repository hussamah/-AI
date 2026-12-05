/// Build-time configuration, passed with --dart-define. No secrets live here:
/// the Supabase anon key is public by design and is protected by Row Level Security.
/// The service-role key never reaches the app.
abstract final class AppConfig {
  static const supabaseUrl = String.fromEnvironment('SUPABASE_URL');
  static const supabaseAnonKey = String.fromEnvironment('SUPABASE_ANON_KEY');
  static const apiBaseUrl = String.fromEnvironment('API_BASE_URL');
  static const sentryDsn = String.fromEnvironment('SENTRY_DSN');

  /// Demo mode shows sample results so the app can be explored without a backend.
  static const forceDemo = bool.fromEnvironment('DEMO');

  static bool get isDemo =>
      forceDemo ||
      supabaseUrl.isEmpty ||
      supabaseAnonKey.isEmpty ||
      apiBaseUrl.isEmpty;

  static const maxWords = 25000;
  static const maxFileBytes = 25 * 1024 * 1024;
  static const subscriptionProductIds = {'detector_monthly', 'detector_yearly'};
}
