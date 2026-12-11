import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:sme_distress/main.dart' as app;

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets(
    'register, create a company and assess a fictional financial statement',
    (tester) async {
      app.main();
      Future<void> waitFor(Finder target) async {
        for (var i = 0; i < 100 && target.evaluate().isEmpty; i++) {
          await tester.pump(const Duration(milliseconds: 150));
          await Future<void>.delayed(const Duration(milliseconds: 100));
        }
        expect(target, findsWidgets);
      }

      await waitFor(find.text('Create an account'));
      await tester.tap(find.text('Create an account'));
      await tester.pumpAndSettle();
      final seed = DateTime.now().millisecondsSinceEpoch;
      await tester.enterText(
        find.byType(TextFormField).at(0),
        'Fictional browser analyst',
      );
      await tester.enterText(
        find.byType(TextFormField).at(1),
        'browser-$seed@example.com',
      );
      await tester.enterText(
        find.byType(TextFormField).at(2),
        'FictionalBrowserTestPassword123',
      );
      await tester.tap(find.widgetWithText(FilledButton, 'Register'));
      await waitFor(find.text('Create company'));
      await tester.tap(find.text('Create company'));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byType(TextFormField).at(0),
        'Fictional browser company',
      );
      await tester.enterText(find.byType(TextFormField).at(1), 'Manufacturing');
      await tester.tap(find.widgetWithText(FilledButton, 'Save'));
      await waitFor(find.text('New assessment'));
      await tester.tap(find.text('New assessment'));
      await waitFor(find.text('Continue'));
      await tester.enterText(find.byType(TextField).at(0), '2025-01-01');
      await tester.enterText(find.byType(TextField).at(1), '2025-12-31');
      await tester.enterText(find.byType(TextField).at(2), '2026-01-12');
      await tester.ensureVisible(find.text('Continue'));
      await tester.tap(find.text('Continue'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Enter financial values'));
      await tester.pumpAndSettle();
      const values = {
        'Total assets': '1000',
        'Current assets': '480',
        'Inventory': '75',
        'Total liabilities': '450',
        'Current liabilities': '250',
        'Total book equity': '550',
        'Net income': '70',
        'Net sales': '1200',
        'Earnings before interest and taxes': '105',
      };
      for (final entry in values.entries) {
        final field = find.byWidgetPredicate(
          (w) =>
              w is TextField &&
              w.decoration?.labelText?.replaceFirst(RegExp(r' \*$'), '') ==
                  entry.key,
        );
        await tester.ensureVisible(field);
        await tester.enterText(field, entry.value);
      }
      final confirmation = find.text(
        'I verified the amounts, period, units and currency.',
      );
      await tester.ensureVisible(confirmation);
      await tester.tap(confirmation);
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Validate financial statement'));
      await tester.tap(find.text('Validate financial statement'));
      await waitFor(find.text('Confirm and generate assessment'));
      await tester.ensureVisible(find.text('Confirm and generate assessment'));
      await tester.tap(find.text('Confirm and generate assessment'));
      await waitFor(find.text('Financial assessment'));
      expect(find.text('Factors influencing the model score'), findsOneWidget);
      expect(find.text('Download PDF report'), findsOneWidget);
      await tester.tap(find.text('Download PDF report'));
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(seconds: 1)),
      );
      await tester.tap(find.text('Assessment history'));
      await waitFor(find.text('Saved assessments'));
      await tester.tap(find.text('Research'));
      await waitFor(find.text('Dataset inventory'));
      expect(find.text('Held-out model comparison'), findsOneWidget);
    },
  );
}
