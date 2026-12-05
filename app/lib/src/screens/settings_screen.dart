import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../l10n/app_localizations.dart';
import '../models.dart';
import '../state/app_state.dart';
import 'common.dart';
import 'legal_screen.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  Profile? _profile;

  @override
  void initState() {
    super.initState();
    context
        .read<AppState>()
        .backend
        .profile()
        .then((p) {
          if (mounted) setState(() => _profile = p);
        })
        .catchError((Object _) {});
  }

  Future<void> _confirmDeleteAccount() async {
    final l10n = AppLocalizations.of(context);
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(l10n.deleteAccount),
        content: Text(l10n.deleteAccountConfirm),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: Text(l10n.cancel),
          ),
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: Theme.of(ctx).colorScheme.error,
            ),
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(l10n.confirm),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    try {
      await context.read<AppState>().backend.deleteAccount();
    } catch (e) {
      if (mounted) showError(context, e);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final state = context.watch<AppState>();
    final theme = Theme.of(context);

    return Constrained(
      maxWidth: 700,
      child: ListView(
        padding: const EdgeInsets.symmetric(vertical: 8),
        children: [
          ListTile(
            leading: const Icon(Icons.language),
            title: Text(l10n.language),
            trailing: DropdownButton<String>(
              value: state.locale?.languageCode ?? 'system',
              onChanged: (v) =>
                  state.setLocale(v == 'system' ? null : Locale(v!)),
              items: [
                DropdownMenuItem(
                  value: 'system',
                  child: Text(l10n.languageSystem),
                ),
                const DropdownMenuItem(value: 'ar', child: Text('العربية')),
                const DropdownMenuItem(value: 'en', child: Text('English')),
              ],
            ),
          ),
          ListTile(
            leading: const Icon(Icons.brightness_6_outlined),
            title: Text(l10n.theme),
            trailing: DropdownButton<ThemeMode>(
              value: state.themeMode,
              onChanged: (v) => state.setThemeMode(v!),
              items: [
                DropdownMenuItem(
                  value: ThemeMode.system,
                  child: Text(l10n.themeSystem),
                ),
                DropdownMenuItem(
                  value: ThemeMode.light,
                  child: Text(l10n.themeLight),
                ),
                DropdownMenuItem(
                  value: ThemeMode.dark,
                  child: Text(l10n.themeDark),
                ),
              ],
            ),
          ),
          const Divider(),
          Padding(
            padding: const EdgeInsetsDirectional.fromSTEB(16, 8, 16, 0),
            child: Text(l10n.privacy, style: theme.textTheme.titleSmall),
          ),
          SwitchListTile(
            secondary: const Icon(Icons.model_training_outlined),
            title: Text(l10n.trainingOptOut),
            subtitle: Text(l10n.trainingOptOutHelp),
            value: _profile?.trainingOptOut ?? false,
            onChanged: _profile == null
                ? null
                : (v) async {
                    try {
                      final p = await state.backend.setTrainingOptOut(v);
                      if (mounted) setState(() => _profile = p);
                    } catch (e) {
                      if (context.mounted) showError(context, e);
                    }
                  },
          ),
          ListTile(
            leading: const Icon(Icons.delete_sweep_outlined),
            title: Text(l10n.deleteTexts),
            onTap: () async {
              try {
                await state.backend.deleteAllTexts();
                if (context.mounted) {
                  ScaffoldMessenger.of(
                    context,
                  ).showSnackBar(SnackBar(content: Text(l10n.deleteTextsDone)));
                }
              } catch (e) {
                if (context.mounted) showError(context, e);
              }
            },
          ),
          ListTile(
            leading: const Icon(Icons.policy_outlined),
            title: Text(l10n.privacyPolicy),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (_) =>
                    const LegalScreen(document: LegalDocument.privacy),
              ),
            ),
          ),
          ListTile(
            leading: const Icon(Icons.gavel_outlined),
            title: Text(l10n.terms),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (_) =>
                    const LegalScreen(document: LegalDocument.terms),
              ),
            ),
          ),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.logout),
            title: Text(l10n.signOut),
            onTap: () => state.backend.signOut(),
          ),
          ListTile(
            leading: Icon(
              Icons.person_remove_outlined,
              color: theme.colorScheme.error,
            ),
            title: Text(
              l10n.deleteAccount,
              style: TextStyle(color: theme.colorScheme.error),
            ),
            onTap: _confirmDeleteAccount,
          ),
        ],
      ),
    );
  }
}
