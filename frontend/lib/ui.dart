import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';

import 'api.dart';

const navy = Color(0xFF10273C);
const teal = Color(0xFF13796F);
const rust = Color(0xFFAB482E);

class PageFrame extends StatelessWidget {
  const PageFrame({
    super.key,
    required this.title,
    this.subtitle,
    required this.children,
  });
  final String title;
  final String? subtitle;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.fromLTRB(24, 30, 24, 50),
    children: [
      Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1120),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                title,
                style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
              ),
              if (subtitle != null)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(
                    subtitle!,
                    style: Theme.of(context).textTheme.bodyLarge,
                  ),
                ),
              const SizedBox(height: 22),
              ...children.map(
                (child) => Padding(
                  padding: const EdgeInsets.only(bottom: 15),
                  child: child,
                ),
              ),
            ],
          ),
        ),
      ),
    ],
  );
}

class Panel extends StatelessWidget {
  const Panel({super.key, required this.title, required this.children});
  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Card(
    elevation: 0,
    shape: RoundedRectangleBorder(
      side: BorderSide(color: Theme.of(context).colorScheme.outlineVariant),
      borderRadius: BorderRadius.circular(12),
    ),
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(title, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 12),
          ...children,
        ],
      ),
    ),
  );
}

class Notice extends StatelessWidget {
  const Notice(this.message, {super.key, this.error = false});
  final String message;
  final bool error;

  @override
  Widget build(BuildContext context) => Container(
    margin: const EdgeInsets.symmetric(vertical: 6),
    padding: const EdgeInsets.all(12),
    decoration: BoxDecoration(
      color: error
          ? Theme.of(context).colorScheme.errorContainer
          : Theme.of(context).colorScheme.secondaryContainer,
      borderRadius: BorderRadius.circular(8),
    ),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(error ? Icons.error_outline : Icons.info_outline, size: 20),
        const SizedBox(width: 10),
        Expanded(child: SelectableText(message)),
      ],
    ),
  );
}

class Loading extends StatelessWidget {
  const Loading({super.key});
  @override
  Widget build(BuildContext context) => const Center(
    child: Padding(
      padding: EdgeInsets.all(26),
      child: CircularProgressIndicator(),
    ),
  );
}

class Remote extends StatelessWidget {
  const Remote({
    super.key,
    required this.future,
    required this.builder,
    this.retry,
  });
  final Future<dynamic> future;
  final Widget Function(dynamic) builder;
  final VoidCallback? retry;

  @override
  Widget build(BuildContext context) => FutureBuilder<dynamic>(
    future: future,
    builder: (context, snapshot) {
      if (snapshot.connectionState != ConnectionState.done) {
        return const Loading();
      }
      if (snapshot.hasError) {
        return Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Notice(errorText(snapshot.error!), error: true),
            if (retry != null)
              TextButton(onPressed: retry, child: const Text('Retry')),
          ],
        );
      }
      return builder(snapshot.data);
    },
  );
}

class RiskBadge extends StatelessWidget {
  const RiskBadge(this.category, {super.key});
  final String category;
  @override
  Widget build(BuildContext context) => Chip(
    avatar: Icon(
      Icons.circle,
      color: category == 'higher' ? rust : teal,
      size: 12,
    ),
    label: Text(
      category == 'higher' ? 'Higher predicted risk' : 'Lower predicted risk',
    ),
  );
}

class MetricChart extends StatelessWidget {
  const MetricChart({
    super.key,
    required this.points,
    this.firstDate,
    this.lastDate,
    this.bounds,
  });
  final List<FlSpot> points;
  final String? firstDate;
  final String? lastDate;
  final (double, double)? bounds;

  @override
  Widget build(BuildContext context) {
    if (points.length < 2) {
      return const Text(
        'At least two comparable reporting periods are needed.',
      );
    }
    return Column(
      children: [
        SizedBox(
          height: 205,
          child: LineChart(
            LineChartData(
              minY: bounds?.$1,
              maxY: bounds?.$2,
              borderData: FlBorderData(show: false),
              gridData: const FlGridData(drawVerticalLine: false),
              titlesData: FlTitlesData(
                leftTitles: AxisTitles(
                  sideTitles: SideTitles(
                    showTitles: true,
                    reservedSize: 57,
                    getTitlesWidget: (value, meta) => Text(
                      number(value, value.abs() < 2 ? 2 : 0),
                      style: Theme.of(context).textTheme.labelSmall,
                    ),
                  ),
                ),
                rightTitles: const AxisTitles(),
                topTitles: const AxisTitles(),
                bottomTitles: const AxisTitles(),
              ),
              lineBarsData: [
                LineChartBarData(
                  spots: points,
                  color: teal,
                  barWidth: 2.6,
                  dotData: const FlDotData(show: true),
                ),
              ],
            ),
          ),
        ),
        if (firstDate != null && lastDate != null)
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [Text(firstDate!), Text(lastDate!)],
          ),
      ],
    );
  }
}
