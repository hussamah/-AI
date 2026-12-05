import 'dart:io' show Platform;

import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../l10n/app_localizations.dart';
import '../state/app_state.dart';
import 'common.dart';

class SignInScreen extends StatefulWidget {
  const SignInScreen({super.key});

  @override
  State<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends State<SignInScreen> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _signUp = false;
  bool _busy = false;

  Future<void> _run(Future<void> Function() action) async {
    setState(() => _busy = true);
    try {
      await action();
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final backend = context.read<AppState>().backend;
    final demo = backend.isDemo;
    final theme = Theme.of(context);
    // Apple sign-in is offered everywhere; on iOS it is required when Google is offered.
    final showApple =
        Platform.isIOS ||
        Platform.isMacOS ||
        Platform.isAndroid ||
        Platform.isWindows;

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: AutofillGroup(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Center(
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(20),
                        child: Image.asset(
                          'assets/logo.png',
                          width: 88,
                          height: 88,
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      l10n.appTitle,
                      textAlign: TextAlign.center,
                      style: theme.textTheme.headlineMedium,
                    ),
                    const SizedBox(height: 8),
                    Text(l10n.tagline, textAlign: TextAlign.center),
                    if (demo) ...[
                      const SizedBox(height: 16),
                      Container(
                        key: const Key('demo-notice'),
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: theme.colorScheme.tertiaryContainer,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Text(
                          l10n.demoBanner,
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            color: theme.colorScheme.onTertiaryContainer,
                          ),
                        ),
                      ),
                    ],
                    const SizedBox(height: 24),
                    Text(l10n.signInTitle, style: theme.textTheme.titleLarge),
                    Text(l10n.signInSubtitle, style: theme.textTheme.bodySmall),
                    const SizedBox(height: 16),
                    TextField(
                      controller: _email,
                      keyboardType: TextInputType.emailAddress,
                      textDirection: TextDirection.ltr,
                      autofillHints: const [AutofillHints.email],
                      decoration: InputDecoration(
                        labelText: l10n.email,
                        border: const OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _password,
                      obscureText: true,
                      textDirection: TextDirection.ltr,
                      autofillHints: const [AutofillHints.password],
                      decoration: InputDecoration(
                        labelText: l10n.password,
                        border: const OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 16),
                    FilledButton(
                      onPressed: _busy
                          ? null
                          : () => _run(() async {
                              if (_signUp) {
                                final needsConfirm = await backend
                                    .signUpWithEmail(
                                      _email.text.trim(),
                                      _password.text,
                                    );
                                if (needsConfirm && context.mounted) {
                                  ScaffoldMessenger.of(context).showSnackBar(
                                    SnackBar(content: Text(l10n.checkEmail)),
                                  );
                                }
                              } else {
                                await backend.signInWithEmail(
                                  _email.text.trim(),
                                  _password.text,
                                );
                              }
                            }),
                      child: Text(_signUp ? l10n.signUp : l10n.signIn),
                    ),
                    TextButton(
                      onPressed: () => setState(() => _signUp = !_signUp),
                      child: Text(_signUp ? l10n.haveAccount : l10n.noAccount),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        const Expanded(child: Divider()),
                        Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 8),
                          child: Text(l10n.orDivider),
                        ),
                        const Expanded(child: Divider()),
                      ],
                    ),
                    const SizedBox(height: 8),
                    if (showApple)
                      FilledButton.tonalIcon(
                        onPressed: _busy
                            ? null
                            : () => _run(backend.signInWithApple),
                        icon: const Icon(Icons.apple),
                        label: Text(l10n.continueApple),
                      ),
                    const SizedBox(height: 8),
                    OutlinedButton.icon(
                      onPressed: _busy
                          ? null
                          : () => _run(backend.signInWithGoogle),
                      icon: const Text(
                        'G',
                        style: TextStyle(fontWeight: FontWeight.bold),
                      ),
                      label: Text(l10n.continueGoogle),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
