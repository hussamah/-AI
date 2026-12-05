@Tags(['screenshots'])
library;

import 'package:detector/src/app.dart';
import 'package:detector/src/backend/demo_backend.dart';
import 'package:detector/src/models.dart';
import 'package:detector/src/screens/result_screen.dart';
import 'package:detector/src/state/app_state.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'helpers.dart';

ScanResult sample() => ScanResult(
  id: 's',
  score: 0.72,
  label: ResultLabel.likelyAi,
  engines: {'classifier': 0.81, 'statistics': 0.62, 'structure': 0.35},
  weights: {'classifier': 0.6, 'statistics': 0.3, 'structure': 0.1},
  paragraphs: [
    ParagraphScore(
      index: 0,
      score: 0.21,
      label: ResultLabel.likelyHuman,
      text: 'ذهبتُ إلى السوق صباحاً مع صديقي Ahmed، واشترينا القهوة من محل Starbucks القريب.',
    ),
    ParagraphScore(
      index: 1,
      score: 0.52,
      label: ResultLabel.inconclusive,
      text: 'The meeting was moved to Tuesday, ثم عدنا إلى البيت قبل المطر.',
    ),
    ParagraphScore(
      index: 2,
      score: 0.88,
      label: ResultLabel.likelyAi,
      text: 'يلعب الذكاء الاصطناعي دورًا محوريًا في عالمنا اليوم. علاوة على ذلك، يساهم في تحسين الكفاءة بشكل كبير.',
    ),
  ],
  explanationAr: const [
    'تشير المؤشرات إلى احتمال مرتفع (72%) أن يكون النص مولَّداً بالذكاء الاصطناعي. هذا تقدير وليس دليلاً.',
    'نموذج التصنيف وجد أنماطاً لغوية تشبه النصوص المولَّدة.',
    'يتكرر استخدام عبارات ربط نمطية (مثل «علاوة على ذلك»).',
    '1 من 3 فقرات حصلت على درجة مرتفعة.',
  ],
  explanationEn: const [
    'Signals suggest a high likelihood (72%) that the text is AI-generated. This is an estimate, not proof.',
    'The classifier found language patterns similar to generated text.',
    'Stock transition phrases (such as "moreover") appear often.',
    '1 of 3 paragraphs scored high.',
  ],
);

void main() {
  setUpAll(() async {
    SharedPreferences.setMockInitialValues({});
    await loadFonts();
  });

  for (final lang in ['ar', 'en']) {
    for (final mode in [ThemeMode.light, ThemeMode.dark]) {
      for (final (device, size) in [
        ('phone', const Size(390, 1100)),
        ('desktop', const Size(1280, 860)),
      ]) {
        testWidgets('result $lang ${mode.name} $device', (tester) async {
          tester.view.devicePixelRatio = 1;
          tester.view.physicalSize = size;
          addTearDown(tester.view.reset);
          final backend = DemoBackend(sampleResults: true);
          await backend.signInWithEmail('a@b.c', 'password1');
          final state = AppState(backend);
          await state.setThemeMode(mode);
          await tester.pumpWidget(
            DetectorApp(locale: Locale(lang), state: state),
          );
          await tester.pumpAndSettle();
          final nav = tester.state<NavigatorState>(
            find.byType(Navigator).first,
          );
          nav.push(
            MaterialPageRoute<void>(
              builder: (_) => ResultScreen(result: sample()),
            ),
          );
          await tester.pumpAndSettle();
          await expectLater(
            find.byType(MaterialApp),
            matchesGoldenFile(
              'goldens/result_${lang}_${mode.name}_$device.png',
            ),
          );
        });
      }
    }
  }

  for (final lang in ['ar', 'en']) {
    testWidgets('sign-in $lang', (tester) async {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = const Size(390, 844);
      addTearDown(tester.view.reset);
      await tester.pumpWidget(DetectorApp(locale: Locale(lang)));
      await tester.pumpAndSettle();
      // Decode the logo before the screenshot (asset images load asynchronously).
      await tester.runAsync(() async {
        for (final e in find.byType(Image).evaluate()) {
          await precacheImage((e.widget as Image).image, e);
        }
      });
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(MaterialApp),
        matchesGoldenFile('goldens/signin_$lang.png'),
      );
    });
  }
}
