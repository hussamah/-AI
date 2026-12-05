import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../l10n/app_localizations.dart';
import '../screens/history_screen.dart';
import '../screens/scan_screen.dart';
import '../screens/settings_screen.dart';
import '../screens/subscription_screen.dart';
import '../state/app_state.dart';

/// Responsive shell: bottom navigation on phones (single column),
/// navigation rail on desktop widths.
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
    final demo = context.read<AppState>().backend.isDemo;
    // Free the screen for the text being edited while the keyboard is open.
    final keyboardOpen = View.of(context).viewInsets.bottom > 0;
    final destinations = [
      (Icons.document_scanner_outlined, l10n.navScan),
      (Icons.history, l10n.navHistory),
      (Icons.workspace_premium_outlined, l10n.navSubscription),
      (Icons.settings_outlined, l10n.navSettings),
    ];
    final pages = [
      const ScanScreen(),
      HistoryScreen(key: ValueKey('history-$_index')),
      const SubscriptionScreen(),
      const SettingsScreen(),
    ];
    final body = Column(
      children: [
        if (demo && !keyboardOpen)
          Container(
            width: double.infinity,
            color: Theme.of(context).colorScheme.tertiaryContainer,
            padding: const EdgeInsets.all(8),
            child: Text(l10n.demoBanner, textAlign: TextAlign.center),
          ),
        Expanded(
          child: IndexedStack(index: _index, children: pages),
        ),
      ],
    );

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
