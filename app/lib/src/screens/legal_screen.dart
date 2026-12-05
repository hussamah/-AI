import 'package:flutter/services.dart' show rootBundle;
import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';

enum LegalDocument { privacy, terms }

/// Shows the bundled policy text. Drafts are marked "pending legal review".
class LegalScreen extends StatelessWidget {
  const LegalScreen({super.key, required this.document});
  final LegalDocument document;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final lang = Localizations.localeOf(context).languageCode == 'ar'
        ? 'ar'
        : 'en';
    final name = document == LegalDocument.privacy ? 'privacy' : 'terms';
    return Scaffold(
      appBar: AppBar(
        title: Text(
          document == LegalDocument.privacy ? l10n.privacyPolicy : l10n.terms,
        ),
      ),
      body: FutureBuilder<String>(
        future: rootBundle.loadString('assets/legal/${name}_$lang.md'),
        builder: (context, snap) {
          if (!snap.hasData) {
            return const Center(child: CircularProgressIndicator());
          }
          return SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  color: Theme.of(context).colorScheme.tertiaryContainer,
                  child: Text(l10n.pendingLegal),
                ),
                const SizedBox(height: 12),
                SelectableText(
                  snap.data!.replaceAll(RegExp(r'^#+\s*', multiLine: true), ''),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}
