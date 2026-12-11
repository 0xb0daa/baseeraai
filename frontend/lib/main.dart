import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'api.dart';
import 'assessment.dart';
import 'pages.dart';
import 'ui.dart';

void main() => runApp(const ProviderScope(child: SmeApp()));

class SmeApp extends ConsumerStatefulWidget {
  const SmeApp({super.key});
  @override
  ConsumerState<SmeApp> createState() => _SmeAppState();
}

class _SmeAppState extends ConsumerState<SmeApp> {
  late final Api api;
  late final GoRouter router;

  @override
  void initState() {
    super.initState();
    api = ref.read(apiProvider);
    router = GoRouter(
      refreshListenable: api,
      redirect: (context, state) {
        final path = state.uri.path;
        if (api.restoring) return path == '/loading' ? null : '/loading';
        if (!api.signedIn) {
          return path == '/login' || path == '/register' ? null : '/login';
        }
        return path == '/login' || path == '/register' || path == '/loading'
            ? '/'
            : null;
      },
      routes: [
        GoRoute(
          path: '/loading',
          builder: (_, _) => const Scaffold(body: Loading()),
        ),
        GoRoute(path: '/login', builder: (_, _) => const AuthPage()),
        GoRoute(
          path: '/register',
          builder: (_, _) => const AuthPage(register: true),
        ),
        ShellRoute(
          builder: (context, state, child) =>
              Shell(path: state.uri.path, child: child),
          routes: [
            GoRoute(path: '/', builder: (_, _) => const CompaniesPage()),
            GoRoute(
              path: '/companies/:id',
              builder: (_, state) =>
                  CompanyPage(id: state.pathParameters['id']!),
            ),
            GoRoute(
              path: '/companies/:id/new',
              builder: (_, state) =>
                  AssessmentWizard(companyId: state.pathParameters['id']!),
            ),
            GoRoute(
              path: '/companies/:id/history',
              builder: (_, state) =>
                  HistoryPage(companyId: state.pathParameters['id']!),
            ),
            GoRoute(
              path: '/assessments/:id',
              builder: (_, state) =>
                  ResultPage(id: state.pathParameters['id']!),
            ),
            GoRoute(path: '/research', builder: (_, _) => const ResearchPage()),
            GoRoute(path: '/account', builder: (_, _) => const AccountPage()),
          ],
        ),
      ],
    );
    unawaited(api.restore());
  }

  @override
  void dispose() {
    router.dispose();
    super.dispose();
  }

  ThemeData theme(Brightness brightness) => ThemeData(
    useMaterial3: true,
    brightness: brightness,
    fontFamily: 'Inter',
    colorScheme: appColorScheme(brightness),
    scaffoldBackgroundColor: brightness == Brightness.light ? pageLight : pageDark,
    inputDecorationTheme: const InputDecorationTheme(
      border: OutlineInputBorder(
        borderRadius: BorderRadius.all(Radius.circular(radiusControl)),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(0, 46),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radiusControl)),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => MaterialApp.router(
    title: 'SME Financial Distress Platform',
    theme: theme(Brightness.light),
    darkTheme: theme(Brightness.dark),
    routerConfig: router,
  );
}

class Shell extends ConsumerWidget {
  const Shell({super.key, required this.path, required this.child});
  final String path;
  final Widget child;
  static const labels = ['Companies', 'Research', 'Account'];
  static const icons = [
    Icons.business_outlined,
    Icons.insights_outlined,
    Icons.account_circle_outlined,
  ];
  static const routes = ['/', '/research', '/account'];

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final index = path == '/research'
        ? 1
        : path == '/account'
        ? 2
        : 0;
    final wide = MediaQuery.sizeOf(context).width >= 880;
    final user = ref.watch(apiProvider).user ?? const <String, dynamic>{};
    return Scaffold(
      appBar: wide ? null : AppBar(
        backgroundColor: Theme.of(context).brightness == Brightness.dark ? navDark : navy,
        foregroundColor: Colors.white,
        title: const Text(
          'SME Financial Distress',
          style: TextStyle(fontWeight: FontWeight.w700, fontSize: 19),
        ),
        actions: [
          IconButton(
            tooltip: 'Sign out',
            icon: const Icon(Icons.logout),
            onPressed: () async {
              try {
                await ref.read(apiProvider).logout();
              } catch (error) {
                if (context.mounted) {
                  ScaffoldMessenger.of(
                    context,
                  ).showSnackBar(SnackBar(content: Text(errorText(error))));
                }
              }
            },
          ),
          const SizedBox(width: 10),
        ],
      ),
      bottomNavigationBar: wide
          ? null
          : NavigationBar(
              selectedIndex: index,
              onDestinationSelected: (i) => context.go(routes[i]),
              destinations: [
                for (int i = 0; i < labels.length; i++)
                  NavigationDestination(icon: Icon(icons[i]), label: labels[i]),
              ],
            ),
      body: Row(
        children: [
          if (wide)
            SizedBox(
              width: 248,
              child: ColoredBox(
                color: Theme.of(context).brightness == Brightness.dark ? navDark : navy,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Padding(
                      padding: EdgeInsets.fromLTRB(24, 30, 20, 36),
                      child: Row(children: [
                        Icon(Icons.insights_rounded, color: tealAccent, size: 27),
                        SizedBox(width: 12),
                        Text('BaseeraAI', style: TextStyle(color: Colors.white, fontSize: 21, fontWeight: FontWeight.w700)),
                      ]),
                    ),
                    for (int i = 0; i < labels.length; i++)
                      Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 3),
                        child: ListTile(
                          selected: index == i,
                          selectedTileColor: navSelected,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radiusControl)),
                          leading: Icon(icons[i], color: Colors.white),
                          title: Text(labels[i], style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600)),
                          onTap: () => context.go(routes[i]),
                        ),
                      ),
                    const Spacer(),
                    const Divider(color: Color(0xFF27455C), height: 1),
                    Padding(
                      padding: const EdgeInsets.fromLTRB(20, 18, 14, 22),
                      child: Row(children: [
                        const CircleAvatar(backgroundColor: navSelected, child: Icon(Icons.person_outline, color: Colors.white)),
                        const SizedBox(width: 12),
                        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Text('${user['name'] ?? user['email'] ?? 'Account'}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600)),
                          const Text('Signed in', style: TextStyle(color: Color(0xFFB4C5D2), fontSize: 12)),
                        ])),
                        IconButton(tooltip: 'Sign out', color: Colors.white, icon: const Icon(Icons.logout), onPressed: () async {
                          try { await ref.read(apiProvider).logout(); } catch (error) {
                            if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(errorText(error))));
                          }
                        }),
                      ]),
                    ),
                  ],
                ),
              ),
            ),
          Expanded(child: child),
        ],
      ),
    );
  }
}
