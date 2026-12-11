import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sme_distress/api.dart';
import 'package:sme_distress/main.dart';
import 'package:sme_distress/ui.dart';

class MockApi extends Api {
  MockApi() : super(baseUrl: 'http://localhost/api/v1');
  @override
  Future<void> restore() async {
    restoring = false;
    notifyListeners();
  }

  @override
  Future<void> login(String email, String password) async {
    user = {'name': 'Test analyst', 'email': email};
    notifyListeners();
  }

  @override
  Future<dynamic> get(String path, [Json? query]) async {
    if (path == '/companies') {
      return [
        {
          'id': 'one',
          'name': 'Fictional Components',
          'industry': 'Manufacturing',
          'country': 'EG',
          'currency': 'EGP',
        },
      ];
    }
    if (path == '/companies/one/dashboard') {
      return {
        'company': {
          'id': 'one',
          'name': 'Fictional Components',
          'industry': 'Manufacturing',
          'country': 'EG',
          'currency': 'EGP',
          'size': 'small',
        },
        'latest': null,
      };
    }
    if (path == '/companies/one/assessments') {
      return {'items': <Json>[], 'total': 0};
    }
    return <Json>[];
  }
}

void main() {
  test('financial display helpers preserve unavailable values', () {
    expect(number(null), 'Unavailable');
    expect(number(-.21), '-0.210');
    expect(human('total_assets'), 'total assets');
  });

  testWidgets('sign-in validation, company navigation and empty history', (
    tester,
  ) async {
    final api = MockApi();
    addTearDown(api.dispose);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [apiProvider.overrideWithValue(api)],
        child: const SmeApp(),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();
    expect(find.text('Enter a valid email'), findsOneWidget);
    await tester.enterText(
      find.byType(TextFormField).at(0),
      'analyst@example.com',
    );
    await tester.enterText(
      find.byType(TextFormField).at(1),
      'fictional-test-password',
    );
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();
    expect(find.text('Fictional Components'), findsOneWidget);
    await tester.tap(find.text('Fictional Components'));
    await tester.pumpAndSettle();
    expect(
      find.text('No assessment has been generated for this company.'),
      findsOneWidget,
    );
    await tester.tap(find.text('Assessment history'));
    await tester.pumpAndSettle();
    expect(find.text('No assessments match this selection.'), findsOneWidget);
  });

  testWidgets('risk categories and short-series state are legible', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: Column(
            children: [
              RiskBadge('higher'),
              MetricChart(points: []),
            ],
          ),
        ),
      ),
    );
    expect(find.text('Higher predicted risk'), findsOneWidget);
    expect(
      find.text('At least two comparable reporting periods are needed.'),
      findsOneWidget,
    );
  });
}
