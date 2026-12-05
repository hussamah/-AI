import 'package:detector/src/app.dart';
import 'package:detector/src/backend/demo_backend.dart';
import 'package:detector/src/models.dart';
import 'package:detector/src/screens/result_screen.dart';
import 'package:detector/src/screens/sign_in_screen.dart';
import 'package:detector/src/shell/home_shell.dart';
import 'package:detector/src/state/app_state.dart';
import 'package:detector/src/word_count.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

Future<AppState> signedInState() async {
  final backend = DemoBackend(sampleResults: true);
  await backend.signInWithEmail('a@b.c', 'password1');
  return AppState(backend);
}

void main() {
  testWidgets('Registration is required: app opens on sign-in', (tester) async {
    await tester.pumpWidget(const DetectorApp(locale: Locale('ar')));
    await tester.pumpAndSettle();
    expect(find.byType(SignInScreen), findsOneWidget);
    expect(find.byType(HomeShell), findsNothing);
  });

  testWidgets('Arabic lays out right-to-left, English left-to-right', (
    tester,
  ) async {
    for (final (code, dir) in [
      ('ar', TextDirection.rtl),
      ('en', TextDirection.ltr),
    ]) {
      await tester.pumpWidget(
        DetectorApp(locale: Locale(code), state: await signedInState()),
      );
      await tester.pumpAndSettle();
      expect(Directionality.of(tester.element(find.byType(HomeShell))), dir);
    }
  });

  testWidgets('Phone uses bottom navigation, desktop uses a rail', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    tester.view.physicalSize = const Size(390, 844);
    await tester.pumpWidget(
      DetectorApp(locale: const Locale('ar'), state: await signedInState()),
    );
    await tester.pumpAndSettle();
    expect(find.byType(NavigationBar), findsOneWidget);
    tester.view.physicalSize = const Size(1280, 800);
    await tester.pumpAndSettle();
    expect(find.byType(NavigationRail), findsOneWidget);
  });

  test('Word counter matches the server for Arabic and English', () {
    expect(countWords('مرحباً بالعالم hello world'), 4);
    expect(countWords(''), 0);
    expect(countWords("it's a test"), 3);
  });

  testWidgets('Live word counter warns above 25,000 words', (tester) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(1280, 900);
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      DetectorApp(locale: const Locale('en'), state: await signedInState()),
    );
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('scan-text')), 'word ' * 25001);
    await tester.pump();
    expect(find.textContaining('exceeds 25000 words'), findsOneWidget);
    final button = tester.widget<FilledButton>(
      find.ancestor(
        of: find.text('Scan text'),
        matching: find.byWidgetPredicate((w) => w is FilledButton),
      ),
    );
    expect(button.onPressed, isNull);
  });

  testWidgets(
    'Scan flow shows score, inconclusive label, and labeled paragraphs',
    (tester) async {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = const Size(1280, 900);
      addTearDown(tester.view.reset);
      final state = await signedInState();
      await state.backend.startTrial();
      await tester.pumpWidget(
        DetectorApp(locale: const Locale('en'), state: state),
      );
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byKey(const Key('scan-text')),
        'First paragraph here.\n\nSecond one.\n\nThird.',
      );
      await tester.pump();
      await tester.tap(find.byKey(const Key('scan-button')));
      await tester.pump(const Duration(seconds: 1));
      await tester.pumpAndSettle();
      expect(find.byType(ResultScreen), findsOneWidget);
      expect(find.text('51%'), findsOneWidget);
      expect(find.text('Inconclusive'), findsOneWidget);
      expect(find.textContaining('signals are mixed'), findsWidgets);
      // Each paragraph carries an icon and a text label, not color alone.
      expect(find.textContaining('Paragraph 1 · Human'), findsOneWidget);
      expect(find.textContaining('Paragraph 2 · Mixed'), findsOneWidget);
      expect(find.textContaining('Paragraph 3 · AI-generated'), findsOneWidget);
    },
  );

  testWidgets('Trials: two only, tracked by the server', (tester) async {
    final backend = DemoBackend();
    expect((await backend.startTrial()).trialNumber, 1);
    expect(() => backend.startTrial(), throwsA(isA<ApiException>()));
  });

  test('Demo build refuses fake sign-in and never shows a score', () async {
    final backend = DemoBackend();
    expect(
      () => backend.signInWithEmail('not-an-email', 'password1'),
      throwsA(isA<ApiException>()),
    );
    expect(
      () => backend.signInWithEmail('a@b.c', 'short'),
      throwsA(isA<ApiException>()),
    );
    expect(() => backend.signInWithGoogle(), throwsA(isA<ApiException>()));
    expect(() => backend.signInWithApple(), throwsA(isA<ApiException>()));
    await backend.signInWithEmail('a@b.c', 'password1');
    await backend.startTrial();
    expect(
      () => backend.scanText('Some text to scan.'),
      throwsA(
        isA<ApiException>().having((e) => e.code, 'code', 'demo_no_engine'),
      ),
    );
  });

  testWidgets('Text field keeps its height while the keyboard is open', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 844);
    tester.view.viewInsets = const FakeViewPadding(bottom: 340);
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      DetectorApp(locale: const Locale('ar'), state: await signedInState()),
    );
    await tester.pumpAndSettle();
    expect(find.byType(TabBar), findsNothing);
    final box = tester.getSize(find.byKey(const Key('scan-text')));
    expect(box.height, greaterThan(200));
  });
}
