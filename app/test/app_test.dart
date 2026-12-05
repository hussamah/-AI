import 'package:detector/src/app.dart';
import 'package:detector/src/shell/home_shell.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  testWidgets('Arabic locale lays out right-to-left', (tester) async {
    await tester.pumpWidget(const DetectorApp(locale: Locale('ar')));
    await tester.pumpAndSettle();
    final ctx = tester.element(find.byType(HomeShell));
    expect(Directionality.of(ctx), TextDirection.rtl);
    expect(find.text('كشّاف النصوص'), findsOneWidget);
  });

  testWidgets('English locale lays out left-to-right', (tester) async {
    await tester.pumpWidget(const DetectorApp(locale: Locale('en')));
    await tester.pumpAndSettle();
    final ctx = tester.element(find.byType(HomeShell));
    expect(Directionality.of(ctx), TextDirection.ltr);
    expect(find.text('Detector'), findsOneWidget);
  });

  testWidgets('Phone width uses bottom navigation, desktop uses a rail', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);

    tester.view.physicalSize = const Size(390, 844);
    await tester.pumpWidget(const DetectorApp(locale: Locale('ar')));
    await tester.pumpAndSettle();
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.byType(NavigationRail), findsNothing);

    tester.view.physicalSize = const Size(1280, 800);
    await tester.pumpAndSettle();
    expect(find.byType(NavigationRail), findsOneWidget);
  });
}
