import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';
import '../models.dart';
import '../theme/app_theme.dart';

/// Color, icon and text for each label. Color is never the only cue.
class LabelStyle {
  const LabelStyle(this.background, this.icon, this.text);
  final Color background;
  final IconData icon;
  final String text;

  static LabelStyle paragraph(BuildContext context, ResultLabel label) {
    final l10n = AppLocalizations.of(context);
    final dark = Theme.of(context).brightness == Brightness.dark;
    return switch (label) {
      ResultLabel.likelyHuman => LabelStyle(
        dark ? AppColors.humanDark : AppColors.humanLight,
        Icons.person_outline,
        l10n.paraHuman,
      ),
      ResultLabel.inconclusive => LabelStyle(
        dark ? AppColors.mixedDark : AppColors.mixedLight,
        Icons.help_outline,
        l10n.paraMixed,
      ),
      ResultLabel.likelyAi => LabelStyle(
        dark ? AppColors.aiDark : AppColors.aiLight,
        Icons.smart_toy_outlined,
        l10n.paraAi,
      ),
    };
  }

  static String overall(BuildContext context, ResultLabel label) {
    final l10n = AppLocalizations.of(context);
    return switch (label) {
      ResultLabel.likelyHuman => l10n.labelLikelyHuman,
      ResultLabel.inconclusive => l10n.labelInconclusive,
      ResultLabel.likelyAi => l10n.labelLikelyAi,
    };
  }
}

class LabelChip extends StatelessWidget {
  const LabelChip({super.key, required this.label, this.overall = false});
  final ResultLabel label;
  final bool overall;

  @override
  Widget build(BuildContext context) {
    final s = LabelStyle.paragraph(context, label);
    final text = overall ? LabelStyle.overall(context, label) : s.text;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: s.background,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(s.icon, size: 16),
          const SizedBox(width: 6),
          Text(text, style: Theme.of(context).textTheme.labelLarge),
        ],
      ),
    );
  }
}
