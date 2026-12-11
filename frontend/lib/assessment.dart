import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'api.dart';
import 'ui.dart';

class AssessmentWizard extends ConsumerStatefulWidget {
  const AssessmentWizard({super.key, required this.companyId});
  final String companyId;
  @override
  ConsumerState<AssessmentWizard> createState() => _AssessmentWizardState();
}

class _AssessmentWizardState extends ConsumerState<AssessmentWizard> {
  late final Api api = ref.read(apiProvider);
  late final String root = '/companies/${widget.companyId}';
  late Future<dynamic> setup = load();
  Future<dynamic> load() => Future.wait([
    api.get('/financial-input-schema'),
    api.get(root),
    api.get('$root/financial-periods'),
  ]);
  final inputs = <String, TextEditingController>{};
  final dates = {
    'period_start': TextEditingController(),
    'period_end': TextEditingController(),
    'reporting_date': TextEditingController(),
    'currency': TextEditingController(),
  };
  String basis = 'standalone';
  int units = 1;
  String method = 'manual';
  int step = 0;
  bool busy = false;
  bool confirmed = false;
  String? error;
  String? documentId;
  String? statementId;
  String? sourceFilename;
  Json? review;
  Json? validation;

  @override
  void dispose() {
    for (final controller in [...inputs.values, ...dates.values]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> action(Future<void> Function() work) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await work();
    } catch (e) {
      if (mounted) setState(() => error = errorText(e));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  void setPeriod(Json period) {
    for (final field in dates.keys) {
      if (period[field] != null) {
        dates[field]!.text = '${period[field]}'.split(' ').first;
      }
    }
    if (period['basis'] == 'standalone' || period['basis'] == 'consolidated') {
      basis = period['basis'] as String;
    }
    final value = int.tryParse('${period['unit_multiplier']}');
    if ([1, 1000, 1000000].contains(value)) units = value!;
  }

  Future<void> upload() => action(() async {
    final files = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: method == 'excel' ? ['xlsx'] : ['pdf', 'xlsx', 'csv'],
      withData: true,
    );
    if (files == null || !mounted) return;
    final file = files.files.single;
    if (file.size > 8 * 1024 * 1024 || file.bytes == null) {
      throw const FormatException('Choose a file smaller than 8 MiB.');
    }
    final response = object(
      await api.post(
        '$root/documents',
        FormData.fromMap({
          'file': MultipartFile.fromBytes(file.bytes!, filename: file.name),
        }),
      ),
    );
    if (!mounted) return;
    setState(() {
      documentId = response['id'] as String;
      sourceFilename = response['filename'] as String;
      review = object(response['extraction']);
      for (final control in inputs.values) {
        control.clear();
      }
      for (final item in object(review!['values']).entries) {
        if (inputs.containsKey(item.key)) {
          inputs[item.key]!.text = '${item.value}';
        }
      }
      if (method == 'excel') setPeriod(object(review!['metadata']));
      step = 2;
      confirmed = false;
    });
  });

  Future<void> validateStatement(List<Json> fields) => action(() async {
    if (!confirmed) {
      throw const FormatException(
        'Confirm that the financial values and reporting period are correct.',
      );
    }
    final values = <String, num>{};
    for (final field in fields) {
      final id = field['id'] as String;
      final text = inputs[id]!.text.trim();
      if (text.isEmpty) {
        if (field['required'] == true) {
          throw FormatException('${field['label']} is required.');
        }
        continue;
      }
      final amount = num.tryParse(text);
      if (amount == null || !amount.isFinite) {
        throw FormatException('${field['label']} must be a finite number.');
      }
      values[id] = amount;
    }
    if (documentId != null) await api.post('/documents/$documentId/confirm');
    final period = object(
      await api.post('$root/financial-periods', {
        for (final field in dates.keys)
          field: dates[field]!.text.trim().toUpperCase(),
        'basis': basis,
        'unit_multiplier': units,
      }),
    );
    final payload = {
      'values': values,
      'confirmed': true,
      'currency': period['currency'],
      'document_id': documentId,
    };
    final row = object(
      await api.post('/financial-periods/${period['id']}/statements', payload),
    );
    statementId = row['id'] as String;
    final checked = object(await api.post('/statements/$statementId/validate'));
    if (mounted) {
      setState(() {
        validation = checked;
        if (checked['valid'] == true) step = 3;
      });
    }
  });

  Future<void> generate() => action(() async {
    final result = object(
      await api.post('$root/assessments', {
        'statement_id': statementId,
        'model_version': validation!['model_version'],
      }),
    );
    if (mounted) context.go('/assessments/${result['id']}');
  });

  List<Widget> periodFields(List<Json> periods) => [
    if (periods.isNotEmpty)
      PopupMenuButton<Json>(
        tooltip: 'Use a saved reporting period',
        onSelected: (period) => setState(() => setPeriod(period)),
        itemBuilder: (_) => [
          for (final period in periods)
            PopupMenuItem(
              value: period,
              child: Text(
                '${period['period_end']} · ${period['currency']} · ${period['basis']}',
              ),
            ),
        ],
        child: const ListTile(
          leading: Icon(Icons.date_range),
          title: Text('Use a saved reporting period'),
        ),
      ),
    for (final entry in dates.entries)
      Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: TextField(
          controller: entry.value,
          enabled: !busy,
          decoration: InputDecoration(
            labelText: switch (entry.key) {
              'period_start' => 'Period start (YYYY-MM-DD)',
              'period_end' => 'Period end (YYYY-MM-DD)',
              'reporting_date' => 'Reporting date (YYYY-MM-DD)',
              _ => 'Currency code',
            },
          ),
        ),
      ),
    DropdownButtonFormField<int>(
      key: ValueKey('units-$units'),
      initialValue: units,
      decoration: const InputDecoration(labelText: 'Unit multiplier'),
      items: const [
        DropdownMenuItem(value: 1, child: Text('Units')),
        DropdownMenuItem(value: 1000, child: Text('Thousands')),
        DropdownMenuItem(value: 1000000, child: Text('Millions')),
      ],
      onChanged: busy ? null : (value) => setState(() => units = value!),
    ),
    const SizedBox(height: 10),
    DropdownButtonFormField<String>(
      key: ValueKey('basis-$basis'),
      initialValue: basis,
      decoration: const InputDecoration(labelText: 'Reporting basis'),
      items: const [
        DropdownMenuItem(value: 'standalone', child: Text('Standalone')),
        DropdownMenuItem(value: 'consolidated', child: Text('Consolidated')),
      ],
      onChanged: busy ? null : (value) => setState(() => basis = value!),
    ),
  ];

  List<Widget> entry(List<Json> fields) => [
    if (sourceFilename != null)
      Text('Review $sourceFilename against the original statement.'),
    if (review != null) ...[
      for (final warning in review!['warnings'] as List) Notice('$warning'),
    ],
    for (final section in fields.map((f) => f['section']).toSet()) ...[
      const SizedBox(height: 14),
      Text('$section', style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: 8),
      for (final field in fields.where((f) => f['section'] == section)) ...[
        Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: TextField(
            controller: inputs[field['id']]!,
            enabled: !busy,
            keyboardType: const TextInputType.numberWithOptions(
              signed: true,
              decimal: true,
            ),
            decoration: InputDecoration(
              labelText:
                  '${field['label']}${field['required'] == true ? ' *' : ''}',
              helperText: field['description'] as String,
              helperMaxLines: 2,
            ),
            onChanged: (_) {
              if (confirmed) setState(() => confirmed = false);
            },
          ),
        ),
        if (review != null &&
            object(review!['candidates'])[field['id']] != null)
          Wrap(
            spacing: 8,
            children: [
              for (final candidate in objects(
                object(review!['candidates'])[field['id']],
              ))
                ActionChip(
                  label: Text(
                    '${candidate['reference']} · ${candidate['value']}',
                  ),
                  onPressed: busy
                      ? null
                      : () {
                          inputs[field['id']]!.text = '${candidate['value']}';
                          setState(() => confirmed = false);
                        },
                ),
            ],
          ),
      ],
    ],
  ];

  @override
  Widget build(BuildContext context) => Remote(
    future: setup,
    retry: () => setState(() => setup = load()),
    builder: (result) {
      final setupItems = result as List;
      final form = object(setupItems[0]);
      final company = object(setupItems[1]);
      final periods = objects(setupItems[2]);
      final fields = objects(form['fields']);
      for (final field in fields) {
        inputs.putIfAbsent(field['id'] as String, TextEditingController.new);
      }
      if (dates['currency']!.text.isEmpty && step == 0) {
        dates['currency']!.text = company['currency'] as String;
      }
      const titles = [
        'Reporting period',
        'Input method',
        'Review and validate',
        'Generate assessment',
      ];
      return PageFrame(
        title: 'New assessment',
        subtitle: company['name'] as String,
        children: [
          if (busy) const LinearProgressIndicator(),
          Panel(
            title: '${step + 1} of ${titles.length} · ${titles[step]}',
            children: [
              if (step == 0) ...[
                ...periodFields(periods),
                const SizedBox(height: 10),
                FilledButton(
                  onPressed: busy
                      ? null
                      : () => setState(() {
                          step = 1;
                          error = null;
                        }),
                  child: const Text('Continue'),
                ),
              ],
              if (step == 1) ...[
                Wrap(
                  spacing: 10,
                  runSpacing: 8,
                  children: [
                    for (final item in {
                      'manual': 'Manual entry',
                      'excel': 'Excel template',
                      'statement': 'Existing statement',
                    }.entries)
                      ChoiceChip(
                        label: Text(item.value),
                        selected: method == item.key,
                        onSelected: busy
                            ? null
                            : (_) {
                                setState(() {
                                  if (method != item.key) {
                                    documentId = null;
                                    sourceFilename = null;
                                    review = null;
                                    for (final control in inputs.values) {
                                      control.clear();
                                    }
                                  }
                                  method = item.key;
                                  error = null;
                                  confirmed = false;
                                  validation = null;
                                });
                              },
                      ),
                  ],
                ),
                const SizedBox(height: 12),
                if (method == 'manual')
                  FilledButton(
                    onPressed: busy ? null : () => setState(() => step = 2),
                    child: const Text('Enter financial values'),
                  )
                else ...[
                  if (method == 'excel')
                    OutlinedButton(
                      onPressed: busy
                          ? null
                          : () => action(
                              () => api.download(
                                '/financial-template',
                                'financial-template.xlsx',
                                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                              ),
                            ),
                      child: const Text('Download Excel template'),
                    ),
                  FilledButton(
                    onPressed: busy ? null : upload,
                    child: Text(
                      method == 'excel'
                          ? 'Upload completed template'
                          : 'Upload PDF, XLSX or CSV',
                    ),
                  ),
                  const Text(
                    'Review all extracted values and correct errors before generating an assessment.',
                  ),
                ],
              ],
              if (step == 2) ...[
                if (review != null)
                  ExpansionTile(
                    title: const Text('Review reporting metadata'),
                    children: periodFields(periods),
                  ),
                ...entry(fields),
                ...?validation?['errors']?.map<Widget>(
                      (e) => Notice('$e', error: true),
                    )
                    as Iterable<Widget>?,
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text(
                    'I verified the amounts, period, units and currency.',
                  ),
                  value: confirmed,
                  onChanged: busy
                      ? null
                      : (value) => setState(() => confirmed = value!),
                ),
                FilledButton(
                  onPressed: busy || !confirmed
                      ? null
                      : () => validateStatement(fields),
                  child: const Text('Validate financial statement'),
                ),
              ],
              if (step == 3) ...[
                Panel(
                  title: 'Validation and model details',
                  children: [
                    const Notice('Financial inputs passed the active model validation checks.'),
                    Text('Validated model version · ${validation!['model_version'] ?? 'Unavailable'}'),
                    for (final warning in (validation!['warnings'] as List? ?? const []))
                      Notice('$warning'),
                    Text('Required ratios · ${object(validation!['ratios']).keys.map(human).join(', ')}'),
                  ],
                ),
                for (final item in object(validation!['ratios']).entries)
                  if (item.value != null)
                    ListTile(
                      title: Text(human(item.key)),
                      trailing: Text(number(item.value)),
                    ),
                for (final item in validation!['warnings'] as List)
                  Notice('$item'),
                FilledButton(
                  onPressed: busy ? null : generate,
                  child: const Text('Confirm and generate assessment'),
                ),
              ],
              if (error != null) Notice(error!, error: true),
              if (step > 0)
                Align(
                  alignment: Alignment.centerLeft,
                  child: TextButton(
                    onPressed: busy
                        ? null
                        : () => setState(() {
                            step--;
                            error = null;
                            confirmed = false;
                          }),
                    child: const Text('Back'),
                  ),
                ),
            ],
          ),
        ],
      );
    },
  );
}

Future<void> reportDownload(BuildContext context, Api api, String id) async {
  try {
    await api.download(
      '/assessments/$id/report',
      'financial-assessment.pdf',
      'application/pdf',
    );
  } catch (error) {
    if (context.mounted) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(errorText(error))));
    }
  }
}

class ResultPage extends ConsumerStatefulWidget {
  const ResultPage({super.key, required this.id});
  final String id;
  @override
  ConsumerState<ResultPage> createState() => _ResultPageState();
}

class _ResultPageState extends ConsumerState<ResultPage> {
  late final Api api = ref.read(apiProvider);
  late Future<dynamic> data = api.get('/assessments/${widget.id}');

  @override
  void didUpdateWidget(covariant ResultPage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.id != oldWidget.id) data = api.get('/assessments/${widget.id}');
  }

  @override
  Widget build(BuildContext context) => Remote(
    future: data,
    retry: () => setState(() => data = api.get('/assessments/${widget.id}')),
    builder: (value) {
      final result = object(value);
      final snapshot = object(result['snapshot']);
      final company = object(snapshot['company']);
      final validationDetails = snapshot['validation'] is Map
          ? object(snapshot['validation'])
          : <String, dynamic>{};
      final modelDetails = snapshot['model'] is Map
          ? object(snapshot['model'])
          : <String, dynamic>{};
      final explanation = object(result['explanation']);
      final contributions = objects(explanation['contributions']);
      final benchmark = object(snapshot['benchmark']);
      double max = contributions.fold<double>(0, (best, row) {
        final magnitude = (row['contribution'] as num).abs().toDouble();
        return magnitude > best ? magnitude : best;
      });
      if (max == 0) max = 1;
      return PageFrame(
        title: 'Financial assessment',
        subtitle:
            '${company['name']} · ${object(snapshot['period'])['period_end']}',
        children: [
          Wrap(
            spacing: 10,
            runSpacing: 8,
            children: [
              FilledButton.icon(
                onPressed: () => reportDownload(context, api, widget.id),
                icon: const Icon(Icons.file_download_outlined),
                label: const Text('Download PDF report'),
              ),
              OutlinedButton(
                onPressed: () =>
                    context.go('/companies/${company['id']}/history'),
                child: const Text('Assessment history'),
              ),
            ],
          ),
          Panel(
            title: 'Risk assessment',
            children: [
              Align(
                alignment: Alignment.centerLeft,
                child: RiskBadge(result['category'] as String),
              ),
              Text(
                number(result['score']),
                style: Theme.of(context).textTheme.headlineLarge,
              ),
              Text(
                'Model risk score · Decision threshold ${number(snapshot['threshold'])}',
              ),
              Text(
                '${snapshot['target']} · Assessed ${'${result['created_at']}'.split('T').first}',
              ),
              Text('Model ${result['model_id']}'),
              Notice(snapshot['limitations'] as String),
              for (final warning in snapshot['warnings'] as List)
                Notice('$warning'),
            ],
          ),
          Panel(
            title: 'Validation and model provenance',
            children: [
              Text('Validation status · ${validationDetails['valid'] == true ? 'Passed' : 'Not recorded for this historical assessment'}'),
              Text('Model version · ${modelDetails['version'] ?? result['model_id']}'),
              Text('Algorithm · ${modelDetails['algorithm'] ?? 'Unavailable'}'),
              Text('Research dataset · ${modelDetails['dataset'] ?? 'Unavailable'}'),
              Text('Prediction horizon · ${modelDetails['horizon_years'] ?? snapshot['horizon_years'] ?? 'Unavailable'} year(s)'),
              Text('Calibration · ${modelDetails['calibration'] ?? 'Unavailable'}'),
              Text('Features · ${(modelDetails['features'] as List? ?? const []).join(', ')}'),
            ],
          ),
          Panel(
            title: 'Factors influencing the model score',
            children: [
              Text(
                'SHAP baseline ${number(explanation['baseline'])} · ${explanation['output_space']}',
              ),
              Text(explanation['interpretation'] as String),
              const SizedBox(height: 10),
              for (final row in contributions) ...[
                Text(
                  '${row['label']} · Ratio ${number(row['value'])} · ${row['direction']} risk contribution ${number(row['contribution'])}',
                ),
                Padding(
                  padding: const EdgeInsets.only(top: 4, bottom: 10),
                  child: LinearProgressIndicator(
                    value: (row['contribution'] as num).abs() / max,
                    color: row['direction'] == 'higher' ? rust : teal,
                    minHeight: 8,
                    semanticsLabel: '${row['label']} contribution',
                  ),
                ),
              ],
            ],
          ),
          Panel(
            title: 'Financial ratios',
            children: [
              for (final item in object(snapshot['ratios']).entries)
                if (item.value != null)
                  ListTile(
                    title: Text(human(item.key)),
                    trailing: Text(number(item.value)),
                  ),
            ],
          ),
          Panel(
            title: benchmark['name'] as String,
            children: [
              if (benchmark['status'] == 'available') ...[
                Text('${number(benchmark['score'])} · ${benchmark['zone']}'),
                Text(benchmark['interpretation'] as String),
              ] else
                Text('Unavailable. ${benchmark['reason']}'),
            ],
          ),
        ],
      );
    },
  );
}

class HistoryPage extends ConsumerStatefulWidget {
  const HistoryPage({super.key, required this.companyId});
  final String companyId;
  @override
  ConsumerState<HistoryPage> createState() => _HistoryPageState();
}

class _HistoryPageState extends ConsumerState<HistoryPage> {
  final start = TextEditingController();
  final end = TextEditingController();
  String risk = '';
  int offset = 0;
  final comparison = <String, Json>{};
  late final Api api = ref.read(apiProvider);
  late Future<dynamic> data = load();

  Future<dynamic> load() =>
      api.get('/companies/${widget.companyId}/assessments', {
        'offset': offset,
        'size': 10,
        if (risk.isNotEmpty) 'category': risk,
        if (start.text.trim().isNotEmpty) 'from_date': start.text.trim(),
        if (end.text.trim().isNotEmpty) 'to_date': end.text.trim(),
      });

  @override
  void dispose() {
    start.dispose();
    end.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => PageFrame(
    title: 'Assessment history',
    subtitle: 'Filter by the end date of the financial reporting period.',
    children: [
      Panel(
        title: 'Filters',
        children: [
          Wrap(
            spacing: 12,
            runSpacing: 10,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              SizedBox(
                width: 210,
                child: TextField(
                  controller: start,
                  decoration: const InputDecoration(
                    labelText: 'From (YYYY-MM-DD)',
                  ),
                ),
              ),
              SizedBox(
                width: 210,
                child: TextField(
                  controller: end,
                  decoration: const InputDecoration(
                    labelText: 'To (YYYY-MM-DD)',
                  ),
                ),
              ),
              DropdownButton<String>(
                value: risk,
                items: const [
                  DropdownMenuItem(value: '', child: Text('Any risk category')),
                  DropdownMenuItem(value: 'higher', child: Text('Higher risk')),
                  DropdownMenuItem(value: 'lower', child: Text('Lower risk')),
                ],
                onChanged: (value) => setState(() => risk = value!),
              ),
              FilledButton(
                onPressed: () => setState(() {
                  offset = 0;
                  data = load();
                }),
                child: const Text('Apply filters'),
              ),
            ],
          ),
        ],
      ),
      Panel(
        title: 'Saved assessments',
        children: [
          Remote(
            future: data,
            retry: () => setState(() => data = load()),
            builder: (result) {
              final page = object(result);
              final rows = objects(page['items']);
              return Column(
                children: [
                  if (rows.isEmpty)
                    const Text('No assessments match this selection.'),
                  for (final row in rows)
                    ListTile(
                      leading: Checkbox(
                        value: comparison.containsKey(row['id']),
                        onChanged: (selected) {
                          setState(() {
                            if (selected == true && comparison.length < 2) {
                              comparison[row['id'] as String] = row;
                            } else {
                              comparison.remove(row['id']);
                            }
                          });
                        },
                      ),
                      title: Text(
                        '${object(row['period'])['period_end']} · ${number(row['score'])}',
                      ),
                      subtitle: Text(
                        '${row['category']} predicted risk · ${row['model_id']}',
                      ),
                      trailing: IconButton(
                        tooltip: 'Download report',
                        icon: const Icon(Icons.download),
                        onPressed: () =>
                            reportDownload(context, api, row['id'] as String),
                      ),
                      onTap: () => context.go('/assessments/${row['id']}'),
                    ),
                  Wrap(
                    spacing: 8,
                    children: [
                      TextButton(
                        onPressed: offset == 0
                            ? null
                            : () => setState(() {
                                offset -= 10;
                                data = load();
                              }),
                        child: const Text('Previous'),
                      ),
                      TextButton(
                        onPressed: offset + 10 >= (page['total'] as int)
                            ? null
                            : () => setState(() {
                                offset += 10;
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
      if (comparison.isNotEmpty)
        Panel(
          title: 'Compare selected assessments',
          children: [
            for (final row in comparison.values)
              ListTile(
                title: Text(
                  '${object(row['period'])['period_end']} · ${number(row['score'])}',
                ),
                subtitle: Text(
                  '${row['model_id']} · ${object(row['period'])['basis']} · ${object(row['period'])['currency']}',
                ),
              ),
            if (comparison.length == 2)
              Builder(builder: (context) {
                final pair = comparison.values.toList()
                  ..sort((a, b) => DateTime.parse(
                    object(a['period'])['period_end'] as String,
                  ).compareTo(DateTime.parse(
                    object(b['period'])['period_end'] as String,
                  )));
                final older = pair.first;
                final newer = pair.last;
                final oldPeriod = object(older['period']);
                final newPeriod = object(newer['period']);
                final oldSnapshot = object(older['snapshot']);
                final newSnapshot = object(newer['snapshot']);
                final oldExplanation = object(older['explanation']);
                final newExplanation = object(newer['explanation']);
                final compatible = older['model_id'] == newer['model_id'] &&
                    oldPeriod['currency'] == newPeriod['currency'] &&
                    oldPeriod['basis'] == newPeriod['basis'];
                final scoreDelta = older['score'] is num && newer['score'] is num
                    ? (newer['score'] as num) - (older['score'] as num)
                    : null;
                final oldRatios = object(oldSnapshot['ratios']);
                final newRatios = object(newSnapshot['ratios']);
                final oldContributions = {
                  for (final item in objects(oldExplanation['contributions']))
                    item['id']: item['contribution'],
                };
                final newContributions = {
                  for (final item in objects(newExplanation['contributions']))
                    item['id']: item['contribution'],
                };
                return Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Divider(),
                    if (!compatible)
                      const Notice(
                        'Compatibility warning: model version, currency, or reporting basis differs. Numeric score and explanation changes are not directly comparable.',
                        error: true,
                      )
                    else ...[
                      Text('Score change · ${scoreDelta == null ? 'Unavailable' : number(scoreDelta)}'),
                      Text('Risk category · ${older['category']} → ${newer['category']}'),
                    ],
                    const SizedBox(height: 8),
                    if (compatible) ...[
                      Text('Financial ratio changes', style: Theme.of(context).textTheme.titleSmall),
                      for (final key in newRatios.keys.toSet().intersection(oldRatios.keys.toSet()))
                        if (oldRatios[key] is num && newRatios[key] is num)
                          ListTile(
                            dense: true,
                            title: Text(human('$key')),
                            subtitle: Text('${number(oldRatios[key])} → ${number(newRatios[key])}'),
                            trailing: Text(number((newRatios[key] as num) - (oldRatios[key] as num))),
                          ),
                      Text('SHAP contribution changes', style: Theme.of(context).textTheme.titleSmall),
                      for (final key in newContributions.keys.toSet().intersection(oldContributions.keys.toSet()))
                        if (oldContributions[key] is num && newContributions[key] is num)
                          ListTile(
                            dense: true,
                            title: Text(human('$key')),
                            subtitle: Text('${number(oldContributions[key])} → ${number(newContributions[key])}'),
                            trailing: Text(number((newContributions[key] as num) - (oldContributions[key] as num))),
                          ),
                    ],
                  ],
                );
              }),
          ],
        ),
    ],
  );
}
