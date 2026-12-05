import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';

/// Responsive shell: bottom navigation on phones (single column),
/// navigation rail on desktop widths (two-column layout).
class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  static const desktopBreakpoint = 840.0;

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final destinations = [
      (Icons.document_scanner_outlined, l10n.navScan),
      (Icons.history, l10n.navHistory),
      (Icons.workspace_premium_outlined, l10n.navSubscription),
      (Icons.settings_outlined, l10n.navSettings),
    ];
    final body = _Placeholder(title: destinations[_index].$2);

    return LayoutBuilder(
      builder: (context, constraints) {
        final wide = constraints.maxWidth >= HomeShell.desktopBreakpoint;
        if (wide) {
          return Scaffold(
            appBar: AppBar(title: Text(l10n.appTitle)),
            body: Row(
              children: [
                NavigationRail(
                  selectedIndex: _index,
                  onDestinationSelected: (i) => setState(() => _index = i),
                  labelType: NavigationRailLabelType.all,
                  destinations: [
                    for (final d in destinations)
                      NavigationRailDestination(
                        icon: Icon(d.$1),
                        label: Text(d.$2),
                      ),
                  ],
                ),
                const VerticalDivider(width: 1),
                Expanded(child: body),
              ],
            ),
          );
        }
        return Scaffold(
          appBar: AppBar(title: Text(l10n.appTitle)),
          body: body,
          bottomNavigationBar: NavigationBar(
            selectedIndex: _index,
            onDestinationSelected: (i) => setState(() => _index = i),
            destinations: [
              for (final d in destinations)
                NavigationDestination(icon: Icon(d.$1), label: d.$2),
            ],
          ),
        );
      },
    );
  }
}

class _Placeholder extends StatelessWidget {
  const _Placeholder({required this.title});
  final String title;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final textTheme = Theme.of(context).textTheme;
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(title, style: textTheme.headlineMedium),
            const SizedBox(height: 12),
            Text(l10n.tagline, textAlign: TextAlign.center),
            const SizedBox(height: 12),
            Text(l10n.comingSoon, style: textTheme.labelLarge),
          ],
        ),
      ),
    );
  }
}
