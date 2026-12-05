import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';
import '../models.dart';

String errorText(BuildContext context, Object error) {
  final l10n = AppLocalizations.of(context);
  if (error is ApiException) {
    return switch (error.code) {
      'no_entitlement' => l10n.needEntitlement,
      'too_many_words' => l10n.wordLimitWarning(25000),
      'file_too_large' => l10n.fileTooLarge,
      'no_trials_left' => l10n.trialsUsedUp,
      'invalid_email' => l10n.errInvalidEmail,
      'weak_password' => l10n.errWeakPassword,
      'demo_no_server' => l10n.errDemoNoServer,
      'demo_no_engine' => l10n.errDemoNoEngine,
      _ => error.message ?? l10n.errorGeneric,
    };
  }
  return l10n.errorGeneric;
}

void showError(BuildContext context, Object error) {
  ScaffoldMessenger.of(context)
      .showSnackBar(SnackBar(content: Text(errorText(context, error))));
}

/// Centers content and caps its width on large screens.
class Constrained extends StatelessWidget {
  const Constrained({super.key, required this.child, this.maxWidth = 1100});
  final Widget child;
  final double maxWidth;

  @override
  Widget build(BuildContext context) => Align(
    alignment: Alignment.topCenter,
    child: ConstrainedBox(
      constraints: BoxConstraints(maxWidth: maxWidth),
      child: child,
    ),
  );
}
