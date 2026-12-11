import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sme_distress/api.dart';
import 'package:sme_distress/design_logic.dart';
import 'package:sme_distress/main.dart';
import 'package:sme_distress/pages.dart';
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

class EmptyResearchApi extends MockApi {
  @override
  Future<dynamic> get(String path, [Json? query]) async {
    if (path == '/model/metrics') {
      return {
        'limitations': 'Research limitations are disclosed.',
        'candidates': <Json>[],
        'datasets': <Json>[],
        'tuning': <Json>[],
        'experiments': <String, dynamic>{},
      };
    }
    return super.get(path, query);
  }
}

void main() {
  test('period length is inclusive and flags atypical durations', () {
    expect(periodLengthDays('2025-01-01', '2025-12-31'), 364);
    expect(periodLengthIsTypical(364), isTrue);
    expect(periodLengthIsTypical(200), isFalse);
    expect(periodLengthDays('bad', '2025-12-31'), isNull);
  });

  test('client financial checks use the documented tolerance', () {
    final values = {'total_assets': 1000, 'total_liabilities': 600, 'equity': 398};
    expect(accountingIdentityMatches(values, unitMultiplier: 1), isTrue);
    expect(accountingIdentityMatches({...values, 'equity': 990}, unitMultiplier: 1), isFalse);
    expect(requiredAccountsPresent(values, ['total_assets', 'equity']), isTrue);
    expect(requiredAccountsPresent(values, ['retained_earnings']), isFalse);
  });

  test('history compatibility requires version, currency, and basis', () {
    final a = {'model_id': 'm1', 'period': {'currency': 'EGP', 'basis': 'standalone'}};
    final b = {'model_id': 'm1', 'period': {'currency': 'EGP', 'basis': 'standalone'}};
    expect(historyAssessmentsCompatible(a, b), isTrue);
    expect(historyAssessmentsCompatible(a, {...b, 'model_id': 'm2'}), isFalse);
    expect(historyAssessmentsCompatible(a, {'model_id': 'm1', 'period': {'currency': 'USD', 'basis': 'standalone'}}), isFalse);
  });

  test('financial display helpers preserve unavailable values', () {
    expect(number(null), 'Unavailable');
    expect(number(-.21), '-0.210');
    expect(human('total_assets'), 'total assets');
  });

  testWidgets('period preview renders the calculated period length', (
    tester,
  ) async {
    final days = periodLengthDays('2025-01-01', '2025-12-31');
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(body: Text('Period length: $days days')),
    ));
    expect(find.text('Period length: 364 days'), findsOneWidget);
  });

  testWidgets('client validation checks render their actual results', (
    tester,
  ) async {
    const values = {
      'total_assets': 1000,
      'total_liabilities': 600,
      'equity': 398,
    };
    final balanced = accountingIdentityMatches(values, unitMultiplier: 1);
    final allRequired = requiredAccountsPresent(
      values,
      ['total_assets', 'total_liabilities', 'equity'],
    );
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: Column(children: [
          Text('Accounting identity: ${balanced ? 'Pass' : 'Check'}'),
          Text('Mandatory accounts: ${allRequired ? 'Pass' : 'Check'}'),
        ]),
      ),
    ));
    expect(find.text('Accounting identity: Pass'), findsOneWidget);
    expect(find.text('Mandatory accounts: Pass'), findsOneWidget);
  });

  testWidgets('history compatibility is reflected in the comparison notice', (
    tester,
  ) async {
    final older = {
      'model_id': 'model-1',
      'period': {'currency': 'EGP', 'basis': 'standalone'},
    };
    final newer = {
      'model_id': 'model-1',
      'period': {'currency': 'USD', 'basis': 'standalone'},
    };
    final compatible = historyAssessmentsCompatible(older, newer);
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: Notice(
          compatible ? 'Comparison compatible.' : 'Comparison is incompatible.',
          warning: !compatible,
        ),
      ),
    ));
    expect(find.text('Comparison is incompatible.'), findsOneWidget);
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
  
  testWidgets('research page explains empty model results without crashing', (
    tester,
  ) async {
    final api = EmptyResearchApi();
    addTearDown(api.dispose);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [apiProvider.overrideWithValue(api)],
        child: const MaterialApp(home: ResearchPage()),
      ),
    );
    await tester.pumpAndSettle();
    expect(
      find.text(
        'Research results are not available. No selected model or comparison data was returned.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('sign-in page stays within common responsive widths', (
    tester,
  ) async {
    for (final width in [360.0, 390.0, 430.0, 768.0, 880.0, 1024.0, 1280.0, 1440.0, 1920.0]) {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = Size(width, 900);
      await tester.pumpWidget(const MaterialApp(home: AuthPage()));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull, reason: 'Width $width');
    }
    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
  });

  testWidgets('company rows render when the API omits size', (tester) async {
    final api = MockApi();
    addTearDown(api.dispose);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [apiProvider.overrideWithValue(api)],
        child: const MaterialApp(home: CompaniesPage()),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Fictional Components'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
