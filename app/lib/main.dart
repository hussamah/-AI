import 'package:material_ui/material_ui.dart';
import 'package:sentry_flutter/sentry_flutter.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import 'src/app.dart';
import 'src/backend/backend.dart';
import 'src/backend/demo_backend.dart';
import 'src/backend/remote_backend.dart';
import 'src/config.dart';
import 'src/observability.dart';
import 'src/state/app_state.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  Backend backend = DemoBackend();
  if (!AppConfig.isDemo) {
    await Supabase.initialize(
      url: AppConfig.supabaseUrl,
      publishableKey: AppConfig.supabaseAnonKey,
    );
    backend = RemoteBackend();
  }
  final state = AppState(backend);
  await state.loadPreferences();
  if (state.signedIn) state.refreshEntitlement();

  void run() => runApp(DetectorApp(state: state));
  if (AppConfig.sentryDsn.isNotEmpty) {
    await SentryFlutter.init(
      (o) => configureSentry(o, AppConfig.sentryDsn),
      appRunner: run,
    );
  } else {
    run();
  }
}
