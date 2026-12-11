import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'api.dart';
import 'ui.dart';

class AuthPage extends ConsumerStatefulWidget {
  const AuthPage({super.key, this.register = false});
  final bool register;
  @override
  ConsumerState<AuthPage> createState() => _AuthPageState();
}

class _AuthPageState extends ConsumerState<AuthPage> {
  final form = GlobalKey<FormState>();
  final name = TextEditingController();
  final email = TextEditingController();
  final password = TextEditingController();
  bool busy = false;
  String? error;

  Future<void> submit() async {
    if (busy || !form.currentState!.validate()) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final api = ref.read(apiProvider);
      if (widget.register) {
        await api.post('/auth/register', {
          'name': name.text.trim(),
          'email': email.text.trim(),
          'password': password.text,
        });
      }
      await api.login(email.text.trim(), password.text);
    } catch (e) {
      if (mounted) setState(() => error = errorText(e));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  void dispose() {
    name.dispose();
    email.dispose();
    password.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: navy,
    body: Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 460),
          child: Form(
            key: form,
            child: AutofillGroup(
              child: Panel(
                title: widget.register ? 'Create your account' : 'Sign in',
                children: [
                  const Text('SME Financial Distress Platform'),
                  const SizedBox(height: 22),
                  if (widget.register)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 14),
                      child: TextFormField(
                        controller: name,
                        decoration: const InputDecoration(
                          labelText: 'Full name',
                        ),
                        autofillHints: const [AutofillHints.name],
                        validator: (v) =>
                            v!.trim().isEmpty ? 'Enter your name' : null,
                      ),
                    ),
                  TextFormField(
                    controller: email,
                    keyboardType: TextInputType.emailAddress,
                    autofillHints: const [AutofillHints.email],
                    decoration: const InputDecoration(labelText: 'Email'),
                    validator: (v) =>
                        !RegExp(
                          r'^[^\s@]+@[^\s@]+\.[^\s@]+$',
                        ).hasMatch(v!.trim())
                        ? 'Enter a valid email'
                        : null,
                  ),
                  const SizedBox(height: 14),
                  TextFormField(
                    controller: password,
                    obscureText: true,
                    autofillHints: [
                      widget.register
                          ? AutofillHints.newPassword
                          : AutofillHints.password,
                    ],
                    decoration: const InputDecoration(labelText: 'Password'),
                    validator: (v) =>
                        v!.length < 12 ? 'Use at least 12 characters' : null,
                    onFieldSubmitted: (_) => submit(),
                  ),
                  if (error != null) Notice(error!, error: true),
                  const SizedBox(height: 16),
                  FilledButton(
                    onPressed: busy ? null : submit,
                    child: Text(
                      busy
                          ? 'Please wait…'
                          : widget.register
                          ? 'Register'
                          : 'Sign in',
                    ),
                  ),
                  TextButton(
                    onPressed: busy
                        ? null
                        : () => context.go(
                            widget.register ? '/login' : '/register',
                          ),
                    child: Text(
                      widget.register
                          ? 'Already have an account? Sign in'
                          : 'Create an account',
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

class AccountPage extends ConsumerStatefulWidget {
  const AccountPage({super.key});
  @override
  ConsumerState<AccountPage> createState() => _AccountPageState();
}

class _AccountPageState extends ConsumerState<AccountPage> {
  late final Api api = ref.read(apiProvider);
  late final name = TextEditingController(text: api.user!['name'] as String);
  String? message;
  bool failed = false;
  bool busy = false;

  @override
  void dispose() {
    name.dispose();
    super.dispose();
  }

  Future<void> save() async {
    setState(() => busy = true);
    try {
      api.user = object(
        await api.patch('/auth/me', {'name': name.text.trim()}),
      );
      message = 'Account name saved.';
      failed = false;
    } catch (e) {
      message = errorText(e);
      failed = true;
    }
    if (mounted) setState(() => busy = false);
  }

  @override
  Widget build(BuildContext context) => PageFrame(
    title: 'Account settings',
    children: [
      Panel(
        title: 'Profile',
        children: [
          Text(api.user!['email'] as String),
          const SizedBox(height: 12),
          TextField(
            controller: name,
            decoration: const InputDecoration(labelText: 'Full name'),
          ),
          const SizedBox(height: 12),
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton(
              onPressed: busy ? null : save,
              child: const Text('Save profile'),
            ),
          ),
          if (message != null) Notice(message!, error: failed),
        ],
      ),
    ],
  );
}

class CompanyEditor extends ConsumerStatefulWidget {
  const CompanyEditor({super.key, this.company});
  final Json? company;
  @override
  ConsumerState<CompanyEditor> createState() => _CompanyEditorState();
}

class _CompanyEditorState extends ConsumerState<CompanyEditor> {
  final form = GlobalKey<FormState>();
  late final values = {
    'name': TextEditingController(text: widget.company?['name'] as String?),
    'industry': TextEditingController(
      text: widget.company?['industry'] as String?,
    ),
    'country': TextEditingController(
      text: widget.company?['country'] as String? ?? 'EG',
    ),
    'currency': TextEditingController(
      text: widget.company?['currency'] as String? ?? 'EGP',
    ),
  };
  late String size = widget.company?['size'] as String? ?? 'small';
  bool busy = false;
  String? error;

  @override
  void dispose() {
    for (final value in values.values) {
      value.dispose();
    }
    super.dispose();
  }

  Future<void> save() async {
    if (!form.currentState!.validate()) return;
    setState(() {
      busy = true;
      error = null;
    });
    final data = <String, dynamic>{
      for (final entry in values.entries) entry.key: entry.value.text.trim(),
      'size': size,
    };
    data['country'] = (data['country'] as String).toUpperCase();
    data['currency'] = (data['currency'] as String).toUpperCase();
    try {
      final api = ref.read(apiProvider);
      final result = widget.company == null
          ? await api.post('/companies', data)
          : await api.patch('/companies/${widget.company!['id']}', data);
      if (mounted) Navigator.pop(context, object(result));
    } catch (e) {
      if (mounted) {
        setState(() {
          error = errorText(e);
          busy = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: Text(widget.company == null ? 'Create company' : 'Edit company'),
    content: SingleChildScrollView(
      child: SizedBox(
        width: 380,
        child: Form(
          key: form,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (final field in values.keys)
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: TextFormField(
                    controller: values[field],
                    decoration: InputDecoration(
                      labelText: switch (field) {
                        'name' => 'Company name',
                        'industry' => 'Industry',
                        'country' => 'Country code',
                        _ => 'Currency code',
                      },
                    ),
                    validator: (value) {
                      final text = value!.trim();
                      if (field == 'country' &&
                          !RegExp(r'^[a-zA-Z]{2}$').hasMatch(text)) {
                        return 'Use a two-letter country code';
                      }
                      if (field == 'currency' &&
                          !RegExp(r'^[a-zA-Z]{3}$').hasMatch(text)) {
                        return 'Use a three-letter currency code';
                      }
                      return text.isEmpty ? 'Required' : null;
                    },
                  ),
                ),
              DropdownButtonFormField<String>(
                initialValue: size,
                decoration: const InputDecoration(labelText: 'Company size'),
                items: [
                  for (final item in ['micro', 'small', 'medium', 'other'])
                    DropdownMenuItem(value: item, child: Text(item)),
                ],
                onChanged: (value) => setState(() => size = value!),
              ),
              if (error != null) Notice(error!, error: true),
            ],
          ),
        ),
      ),
    ),
    actions: [
      TextButton(
        onPressed: busy ? null : () => Navigator.pop(context),
        child: const Text('Cancel'),
      ),
      FilledButton(
        onPressed: busy ? null : save,
        child: Text(busy ? 'Saving…' : 'Save'),
      ),
    ],
  );
}

class CompaniesPage extends ConsumerStatefulWidget {
  const CompaniesPage({super.key});
  @override
  ConsumerState<CompaniesPage> createState() => _CompaniesPageState();
}

class _CompaniesPageState extends ConsumerState<CompaniesPage> {
  int page = 0;
  late Future<dynamic> data = load();
  Future<dynamic> load() => ref.read(apiProvider).get('/companies', {
    'offset': page * 20,
    'size': 20,
  });

  @override
  Widget build(BuildContext context) => PageFrame(
    title: 'Companies',
    subtitle: 'Open a company to review financial statements and assess risk.',
    children: [
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          icon: const Icon(Icons.add),
          label: const Text('Create company'),
          onPressed: () async {
            final company = await showDialog<Json>(
              context: context,
              builder: (_) => const CompanyEditor(),
            );
            if (context.mounted && company != null) {
              context.go('/companies/${company['id']}');
            }
          },
        ),
      ),
      Panel(
        title: 'Company profiles',
        children: [
          Remote(
            future: data,
            retry: () => setState(() => data = load()),
            builder: (result) {
              final companies = objects(result);
              return Column(
                children: [
                  if (companies.isEmpty)
                    Text(
                      page == 0
                          ? 'Create a company to begin.'
                          : 'No profiles on this page.',
                    ),
                  for (final company in companies)
                    ListTile(
                      leading: const Icon(Icons.business),
                      title: Text(company['name'] as String),
                      subtitle: Text(
                        '${company['industry']} · ${company['country']} · ${company['currency']}',
                      ),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () => context.go('/companies/${company['id']}'),
                    ),
                  if (page > 0 || companies.length == 20)
                    Wrap(
                      children: [
                        TextButton(
                          onPressed: page == 0
                              ? null
                              : () => setState(() {
                                  page--;
                                  data = load();
                                }),
                          child: const Text('Previous'),
                        ),
                        TextButton(
                          onPressed: companies.length < 20
                              ? null
                              : () => setState(() {
                                  page++;
                                  data = load();
                                }),
                          child: const Text('Next'),
                        ),
                      ],
                    ),
                ],
              );
            },
          ),
        ],
      ),
    ],
  );
}

class CompanyPage extends ConsumerStatefulWidget {
  const CompanyPage({super.key, required this.id});
  final String id;
  @override
  ConsumerState<CompanyPage> createState() => _CompanyPageState();
}

class _CompanyPageState extends ConsumerState<CompanyPage> {
  late Future<dynamic> data = load();
  String financialMetric = 'total_assets';

  Future<dynamic> load() => Future.wait([
    for (final route in [
      'dashboard',
      'risk-history',
      'financial-trends',
      'financial-periods',
    ])
      ref.read(apiProvider).get('/companies/${widget.id}/$route'),
  ]);

  @override
  void didUpdateWidget(covariant CompanyPage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.id != widget.id) data = load();
  }

  List<Json> comparable(List<Json> rows, List<String> keys, {String? model}) {
    if (rows.isEmpty) return rows;
    final last = object(rows.last['period']);
    return rows.where((row) {
      final period = object(row['period']);
      return keys.every((key) => period[key] == last[key]) &&
          (model == null || row['model_id'] == model);
    }).toList();
  }

  Widget trend(
    List<Json> rows,
    num? Function(Json) value, {
    bool risk = false,
  }) {
    final points = <FlSpot>[];
    final dates = <String>[];
    for (final row in rows) {
      final amount = value(row);
      if (amount == null) continue;
      final date = object(row['period'])['period_end'] as String;
      points.add(
        FlSpot(
          DateTime.parse(date).millisecondsSinceEpoch / 86400000,
          amount.toDouble(),
        ),
      );
      dates.add(date);
    }
    return MetricChart(
      points: points,
      firstDate: dates.firstOrNull,
      lastDate: dates.lastOrNull,
      bounds: risk ? (0, 1) : null,
    );
  }

  @override
  Widget build(BuildContext context) => Remote(
    future: data,
    retry: () => setState(() => data = load()),
    builder: (result) {
      final all = result as List;
      final dashboard = object(all[0]);
      final company = object(dashboard['company']);
      final latest = dashboard['latest'] == null
          ? null
          : object(dashboard['latest']);
      final risk = objects(all[1]);
      final money = comparable(objects(all[2]), ['currency', 'basis']);
      final periods = objects(all[3]);
      return PageFrame(
        title: company['name'] as String,
        subtitle:
            '${company['industry']} · ${company['country']} · ${company['size']} company',
        children: [
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              FilledButton.icon(
                onPressed: () => context.go('/companies/${widget.id}/new'),
                icon: const Icon(Icons.add),
                label: const Text('New assessment'),
              ),
              OutlinedButton(
                onPressed: () => context.go('/companies/${widget.id}/history'),
                child: const Text('Assessment history'),
              ),
              TextButton(
                onPressed: () async {
                  final updated = await showDialog<Json>(
                    context: context,
                    builder: (_) => CompanyEditor(company: company),
                  );
                  if (mounted && updated != null) setState(() => data = load());
                },
                child: const Text('Edit company'),
              ),
            ],
          ),
          Panel(
            title: 'Latest assessment',
            children: [
              if (latest == null)
                const Text('No assessment has been generated for this company.')
              else ...[
                Align(
                  alignment: Alignment.centerLeft,
                  child: RiskBadge(latest['category'] as String),
                ),
                Text(
                  'Model risk score ${number(latest['score'])} · Period ending ${object(latest['period'])['period_end']}',
                ),
                ...((object(latest['snapshot'])['warnings'] as List).map(
                  (item) => Notice('$item'),
                )),
                Align(
                  alignment: Alignment.centerLeft,
                  child: TextButton(
                    onPressed: () => context.go('/assessments/${latest['id']}'),
                    child: const Text('Open assessment'),
                  ),
                ),
              ],
              Text(
                'Active model ${dashboard['active_model'] ?? 'unavailable'}',
              ),
            ],
          ),
          if (latest != null)
            Panel(
              title: 'Key financial indicators',
              children: [
                for (final key in [
                  'total_assets',
                  'total_liabilities',
                  'equity',
                  'sales',
                  'net_income',
                ])
                  if (object(object(latest['snapshot'])['normalized'])[key] !=
                      null)
                    Text(
                      '${human(key)} · ${number(object(object(latest['snapshot'])['normalized'])[key], 2)} ${object(latest['period'])['currency']}',
                    ),
              ],
            ),
          Panel(
            title: 'Risk over time',
            children: [
              trend(
                comparable(risk, [
                  'currency',
                  'basis',
                ], model: risk.lastOrNull?['model_id'] as String?),
                (row) => row['score'] as num?,
                risk: true,
              ),
            ],
          ),
          Panel(
            title: 'Financial trends',
            children: [
              DropdownButton<String>(
                value: financialMetric,
                isExpanded: true,
                items: [
                  for (final key in [
                    'total_assets',
                    'total_liabilities',
                    'equity',
                    'sales',
                    'net_income',
                    'current_ratio',
                    'roa',
                    'liabilities_assets',
                  ])
                    DropdownMenuItem(value: key, child: Text(human(key))),
                ],
                onChanged: (value) => setState(() => financialMetric = value!),
              ),
              trend(
                money,
                (row) =>
                    object(row['values'])[financialMetric] as num? ??
                    object(row['ratios'])[financialMetric] as num?,
              ),
            ],
          ),
          if (latest != null)
            Panel(
              title: 'Recent assessments',
              children: [
                for (final row in objects(dashboard['recent']))
                  ListTile(
                    title: Text(object(row['period'])['period_end'] as String),
                    subtitle: Text('Model risk score ${number(row['score'])}'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => context.go('/assessments/${row['id']}'),
                  ),
              ],
            ),
          Panel(
            title: 'Reporting periods',
            children: [
              if (periods.isEmpty) const Text('No reporting periods yet.'),
              for (final period in periods.take(12))
                ListTile(
                  title: Text(
                    '${period['period_start']} to ${period['period_end']}',
                  ),
                  subtitle: Text('${period['currency']} · ${period['basis']}'),
                  onTap: () async {
                    try {
                      final details = object(
                        await ref
                            .read(apiProvider)
                            .get('/financial-periods/${period['id']}'),
                      );
                      if (!context.mounted) return;
                      await showDialog<void>(
                        context: context,
                        builder: (_) => AlertDialog(
                          title: const Text('Stored statements'),
                          content: SingleChildScrollView(
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                if (objects(details['statements']).isEmpty)
                                  const Text('No statements saved.'),
                                for (final stmt in objects(
                                  details['statements'],
                                ))
                                  ExpansionTile(
                                    title: Text(
                                      '${stmt['created_at']}'.split('T').first,
                                    ),
                                    children: [
                                      for (final item in object(
                                        stmt['values'],
                                      ).entries)
                                        Text(
                                          '${human(item.key)} · ${item.value}',
                                        ),
                                    ],
                                  ),
                              ],
                            ),
                          ),
                        ),
                      );
                    } catch (e) {
                      if (context.mounted) {
                        ScaffoldMessenger.of(
                          context,
                        ).showSnackBar(SnackBar(content: Text(errorText(e))));
                      }
                    }
                  },
                ),
            ],
          ),
        ],
      );
    },
  );
}

class ResearchPage extends ConsumerStatefulWidget {
  const ResearchPage({super.key});
  @override
  ConsumerState<ResearchPage> createState() => _ResearchPageState();
}

class _ResearchPageState extends ConsumerState<ResearchPage> {
  late Future<dynamic> data = ref.read(apiProvider).get('/model/metrics');
  String plot = 'pr';
  int? comparisonIndex;

  @override
  Widget build(BuildContext context) => PageFrame(
    title: 'Research and model transparency',
    subtitle:
        'Held-out results from independently evaluated Polish and Taiwanese cohorts.',
    children: [
      Remote(
        future: data,
        retry: () =>
            setState(() => data = ref.read(apiProvider).get('/model/metrics')),
        builder: (result) {
          final research = object(result);
          final candidates = objects(research['candidates']);
          final winners = candidates.where((r) => r['selected'] == true).toList();
          final compared = candidates.where((row) => row['curves'] is Map).toList();
          if (candidates.isEmpty || winners.isEmpty) {
            return const Notice(
              'Research results are not available. No selected model or comparison data was returned.',
              error: true,
            );
          }
          final winner = winners.first;
          if (compared.isEmpty) {
            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Notice(research['limitations'] as String? ?? 'Model limitations are unavailable.'),
                const Notice('No compatible comparison curves are available for the selected research results.'),
                Panel(
                  title: 'Selected model',
                  children: [
                    Text('${winner['algorithm'] ?? 'Unknown model'} · ${winner['configuration'] ?? 'Configuration unavailable'}'),
                    const Text('No held-out comparison chart is available.'),
                  ],
                ),
              ],
            );
          }
          final preferred = compared.indexWhere((row) => row['selected'] == true);
          final requested = comparisonIndex ?? (preferred >= 0 ? preferred : 0);
          final selected = requested >= 0 && requested < compared.length ? requested : 0;
          final candidate = compared[selected];
          final metrics = object(candidate['test']);
          final curves = object(candidate['curves']);
          if (curves[plot] is! List || (curves[plot] as List).isEmpty) {
            return const Notice('The selected research chart has no available points.', error: true);
          }
          final points = (curves[plot] as List)
              .map(
                (p) => FlSpot(
                  ((p as List).first as num).toDouble(),
                  (p.last as num).toDouble(),
                ),
              )
              .toList();
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Notice(research['limitations'] as String),
              Panel(
                title: 'Dataset inventory',
                children: [
                  for (final row in objects(research['datasets']))
                    ListTile(
                      title: Text(row['path'] as String),
                      subtitle: Text(
                        '${row['rows']} rows · ${row['positive']} bankruptcy outcomes · ${row['predictors']} predictors',
                      ),
                    ),
                ],
              ),
              Panel(
                title: 'Held-out model comparison',
                children: [
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: DataTable(
                      columns: [
                        for (final label in [
                          'Country',
                          'Configuration',
                          'Model',
                          'Average precision',
                          'ROC AUC',
                          'Recall',
                          'Brier',
                        ])
                          DataColumn(label: Text(label)),
                      ],
                      rows: [
                        for (final row in candidates)
                          DataRow(
                            cells: [
                              for (final key in [
                                'country',
                                'configuration',
                                'algorithm',
                              ])
                                DataCell(Text('${row[key]}')),
                              for (final key in [
                                'average_precision',
                                'roc_auc',
                                'recall',
                                'brier',
                              ])
                                DataCell(
                                  Text(number(object(row['test'])[key])),
                                ),
                            ],
                          ),
                      ],
                    ),
                  ),
                ],
              ),
              Panel(
                title: 'Selected model and explanation',
                children: [
                  Text(
                    '${winner['algorithm']} · ${winner['configuration']} · ${winner['calibration']} calibration',
                  ),
                  DropdownButton<int>(
                    value: selected,
                    isExpanded: true,
                    items: [
                      for (var i = 0; i < compared.length; i++)
                        DropdownMenuItem(
                          value: i,
                          child: Text(
                            "${compared[i]['country']} · ${compared[i]['algorithm']} · ${compared[i]['configuration']}",
                          ),
                        ),
                    ],
                    onChanged: (value) =>
                        setState(() => comparisonIndex = value),
                  ),
                  Text(
                    'Confusion matrix [TN, FP], [FN, TP] · ${metrics['confusion_matrix']}',
                  ),
                  Text(
                    'Average precision 95% interval · ${(winner['average_precision_ci95_stratified'] as List).map(number).join(' to ')}',
                  ),
                  DropdownButton<String>(
                    value: plot,
                    items: const [
                      DropdownMenuItem(
                        value: 'pr',
                        child: Text('Precision vs recall'),
                      ),
                      DropdownMenuItem(
                        value: 'roc',
                        child: Text('True vs false positive rate'),
                      ),
                      DropdownMenuItem(
                        value: 'calibration',
                        child: Text('Observed fraction vs score'),
                      ),
                    ],
                    onChanged: (value) => setState(() => plot = value!),
                  ),
                  MetricChart(points: points, bounds: (0, 1)),
                  for (final item in object(winner['global_shap']).entries)
                    ListTile(
                      title: Text(human(item.key)),
                      trailing: Text(number(item.value)),
                    ),
                ],
              ),
              Panel(
                title: 'Feature selection',
                children: [
                  for (final row in objects(
                    research['tuning'],
                  ).where((r) => r['stage'] == 'selection'))
                    ExpansionTile(
                      title: Text(
                        '${row['country']} · ${row['algorithm']} · ${row['selector']}${row['C'] == null ? '' : ' · C ${row['C']}'}',
                      ),
                      subtitle: Text(
                        'Fold average precision · ${(row['fold_ap'] as List).map(number).join(' · ')}',
                      ),
                      children: [
                        for (final selected in row['selected_by_fold'] as List)
                          ListTile(
                            title: Text(
                              (selected as List)
                                  .map((feature) => human('$feature'))
                                  .join(', '),
                            ),
                          ),
                      ],
                    ),
                ],
              ),
              Panel(
                title: 'Dataset combination and transfer',
                children: [
                  for (final item in object(research['experiments']).entries)
                    ListTile(
                      title: Text(item.key),
                      subtitle: Text('${item.value}'),
                    ),
                ],
              ),
            ],
          );
        },
      ),
    ],
  );
}
