import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:share_plus/share_plus.dart';

import '../../l10n/app_localizations.dart';
import '../models.dart';
import '../state/app_state.dart';
import '../widgets/contribution_bar.dart';
import '../widgets/label_style.dart';
import 'common.dart';

class ResultScreen extends StatelessWidget {
  const ResultScreen({super.key, required this.result});
  final ScanResult result;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(l10n.resultTitle)),
      body: ResultView(result: result),
    );
  }
}

class ResultView extends StatelessWidget {
  const ResultView({super.key, required this.result});
  final ScanResult result;

  static const desktopBreakpoint = 840.0;

  @override
  Widget build(BuildContext context) {
    final summary = _Summary(result: result);
    final paragraphs = _Paragraphs(result: result);
    return LayoutBuilder(
      builder: (context, c) {
        if (c.maxWidth >= desktopBreakpoint) {
          return Constrained(
            maxWidth: 1200,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  flex: 5,
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(20),
                    child: summary,
                  ),
                ),
                const VerticalDivider(width: 1),
                Expanded(
                  flex: 6,
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(20),
                    child: paragraphs,
                  ),
                ),
              ],
            ),
          );
        }
        return SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [summary, const SizedBox(height: 24), paragraphs],
          ),
        );
      },
    );
  }
}

class _Summary extends StatelessWidget {
  const _Summary({required this.result});
  final ScanResult result;

  Future<void> _export(BuildContext context, String format) async {
    final state = context.read<AppState>();
    final lang = Localizations.localeOf(context).languageCode;
    try {
      final bytes = await state.backend.report(
        result.id,
        format: format,
        lang: lang,
      );
      final mime = format == 'pdf'
          ? 'application/pdf'
          : 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
      await SharePlus.instance.share(
        ShareParams(
          files: [
            XFile.fromData(
              bytes,
              mimeType: mime,
              name: 'detector-report.$format',
            ),
          ],
          fileNameOverrides: ['detector-report.$format'],
        ),
      );
    } catch (e) {
      if (context.mounted) showError(context, e);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final lang = Localizations.localeOf(context).languageCode;
    final pct = (result.score * 100).round();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              children: [
                Text(
                  l10n.scoreCaption,
                  textAlign: TextAlign.center,
                  style: theme.textTheme.bodyMedium,
                ),
                const SizedBox(height: 8),
                Semantics(
                  label: '${l10n.scoreCaption}: $pct%',
                  child: Text(
                    '$pct%',
                    key: const Key('score'),
                    style: theme.textTheme.displayLarge?.copyWith(
                      fontWeight: FontWeight.w700,
                      color: theme.colorScheme.primary,
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                LabelChip(label: result.label, overall: true),
                if (result.label == ResultLabel.inconclusive) ...[
                  const SizedBox(height: 12),
                  Text(l10n.inconclusiveNote, textAlign: TextAlign.center),
                ],
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        ContributionBar(result: result),
        const SizedBox(height: 20),
        Text(l10n.explanation, style: theme.textTheme.titleMedium),
        const SizedBox(height: 8),
        for (final point in result.explanation(lang))
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 4),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Padding(
                  padding: EdgeInsets.only(top: 6),
                  child: Icon(Icons.circle, size: 6),
                ),
                const SizedBox(width: 10),
                Expanded(child: Text(point)),
              ],
            ),
          ),
        const SizedBox(height: 16),
        Wrap(
          spacing: 12,
          runSpacing: 8,
          children: [
            OutlinedButton.icon(
              onPressed: () => _export(context, 'pdf'),
              icon: const Icon(Icons.picture_as_pdf_outlined),
              label: Text(l10n.exportPdf),
            ),
            OutlinedButton.icon(
              onPressed: () => _export(context, 'docx'),
              icon: const Icon(Icons.description_outlined),
              label: Text(l10n.exportDocx),
            ),
          ],
        ),
        const SizedBox(height: 16),
        Text(l10n.disclaimer, style: theme.textTheme.bodySmall),
      ],
    );
  }
}

class _Paragraphs extends StatelessWidget {
  const _Paragraphs({required this.result});
  final ScanResult result;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(l10n.paragraphs, style: theme.textTheme.titleMedium),
        const SizedBox(height: 8),
        for (final p in result.paragraphs)
          Builder(
            builder: (context) {
              final s = LabelStyle.paragraph(context, p.label);
              return Container(
                margin: const EdgeInsets.only(bottom: 10),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: s.background,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(s.icon, size: 18),
                        const SizedBox(width: 6),
                        Text(
                          '${l10n.paragraphN(p.index + 1)} · ${s.text} · ${(p.score * 100).round()}%',
                          style: theme.textTheme.labelLarge,
                        ),
                      ],
                    ),
                    if (p.text != null) ...[
                      const SizedBox(height: 6),
                      // Each paragraph keeps its own direction, so mixed Arabic/English renders correctly.
                      SizedBox(
                        width: double.infinity,
                        child: Text(
                          p.text!,
                          textDirection: _directionOf(p.text!),
                        ),
                      ),
                    ],
                  ],
                ),
              );
            },
          ),
      ],
    );
  }
}

TextDirection _directionOf(String text) {
  final firstStrong = RegExp(r'[A-Za-z؀-ۿ]').firstMatch(text);
  if (firstStrong == null) return TextDirection.rtl;
  return RegExp(r'[؀-ۿ]').hasMatch(firstStrong.group(0)!)
      ? TextDirection.rtl
      : TextDirection.ltr;
}
