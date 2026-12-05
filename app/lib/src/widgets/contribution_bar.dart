import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';
import '../models.dart';

/// Shows each engine's weighted contribution to the combined score.
class ContributionBar extends StatelessWidget {
  const ContributionBar({super.key, required this.result});
  final ScanResult result;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final engines = [
      ('classifier', l10n.engineClassifier, scheme.primary),
      ('statistics', l10n.engineStatistics, scheme.tertiary),
      ('structure', l10n.engineStructure, scheme.secondary),
    ];
    final parts = [
      for (final e in engines)
        (e, (result.engines[e.$1] ?? 0) * (result.weights[e.$1] ?? 0)),
    ];
    final total = parts.fold<double>(0, (a, p) => a + p.$2);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          l10n.contributions,
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: 8),
        ClipRRect(
          borderRadius: BorderRadius.circular(6),
          child: SizedBox(
            height: 14,
            child: Row(
              children: [
                for (final p in parts)
                  if (p.$2 > 0)
                    Expanded(
                      flex: (p.$2 * 1000).round(),
                      child: ColoredBox(
                        color: p.$1.$3,
                        child: const SizedBox.expand(),
                      ),
                    ),
                if (total < 1)
                  Expanded(
                    flex: ((1 - total) * 1000).round(),
                    child: ColoredBox(
                      color: scheme.surfaceContainerHighest,
                      child: const SizedBox.expand(),
                    ),
                  ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 8),
        for (final p in parts)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 2),
            child: Row(
              children: [
                Container(width: 10, height: 10, color: p.$1.$3),
                const SizedBox(width: 8),
                Expanded(child: Text(p.$1.$2)),
                Text(
                  result.engines[p.$1.$1] == null
                      ? l10n.notAvailable
                      : '${((result.engines[p.$1.$1]!) * 100).round()}% × ${(result.weights[p.$1.$1] ?? 0).toStringAsFixed(2)}',
                ),
              ],
            ),
          ),
      ],
    );
  }
}
