import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../l10n/app_localizations.dart';
import '../models.dart';
import '../state/app_state.dart';
import '../widgets/label_style.dart';
import 'common.dart';
import 'result_screen.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  late Future<List<HistoryItem>> _future = context
      .read<AppState>()
      .backend
      .history();

  Future<void> _reload() async {
    setState(() => _future = context.read<AppState>().backend.history());
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context).toLanguageTag();
    return Constrained(
      maxWidth: 900,
      child: FutureBuilder<List<HistoryItem>>(
        future: _future,
        builder: (context, snap) {
          if (snap.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snap.hasError) {
            return Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(errorText(context, snap.error!)),
                  TextButton(onPressed: _reload, child: Text(l10n.retry)),
                ],
              ),
            );
          }
          final items = snap.data!;
          return RefreshIndicator(
            onRefresh: _reload,
            child: ListView(
              padding: const EdgeInsets.all(12),
              children: [
                Padding(
                  padding: const EdgeInsets.all(8),
                  child: Text(
                    l10n.historyNote,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ),
                if (items.isEmpty)
                  Padding(
                    padding: const EdgeInsets.all(32),
                    child: Center(child: Text(l10n.historyEmpty)),
                  ),
                for (final item in items)
                  Card(
                    child: ListTile(
                      leading: CircleAvatar(
                        child: Text(
                          item.score == null
                              ? '…'
                              : '${(item.score! * 100).round()}',
                        ),
                      ),
                      title: item.label == null
                          ? Text(item.status)
                          : Align(
                              alignment: AlignmentDirectional.centerStart,
                              child: LabelChip(
                                label: item.label!,
                                overall: true,
                              ),
                            ),
                      subtitle: Text(
                        [
                          DateFormat.yMMMd(locale)
                              .add_jm()
                              .format(item.createdAt.toLocal()),
                          l10n.words(item.wordCount),
                          if (!item.textAvailable) l10n.historyTextGone,
                        ].join(' · '),
                      ),
                      onTap: item.score == null
                          ? null
                          : () async {
                              try {
                                final r = await context
                                    .read<AppState>()
                                    .backend
                                    .result(item.id);
                                if (context.mounted) {
                                  await Navigator.of(context).push(
                                    MaterialPageRoute<void>(
                                      builder: (_) => ResultScreen(result: r),
                                    ),
                                  );
                                }
                              } catch (e) {
                                if (context.mounted) showError(context, e);
                              }
                            },
                    ),
                  ),
              ],
            ),
          );
        },
      ),
    );
  }
}
