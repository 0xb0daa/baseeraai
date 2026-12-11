import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';

import 'api.dart';

const navy = Color(0xFF10273C);
const teal = Color(0xFF13796F);
const rust = Color(0xFFAB482E);
const tealAccent = Color(0xFF2BB5A5);
const navSelected = Color(0xFF1A3A55);
const navDark = Color(0xFF08141F);
const pageLight = Color(0xFFF5F8FA);
const pageDark = Color(0xFF0B1A28);
const muted = Color(0xFF8497A6);
const secondaryLight = Color(0xFF536779);
const borderLight = Color(0xFFD8E1E7);
const borderStrongLight = Color(0xFFB7C5CF);
const tealSubtleLight = Color(0xFFE6F2F0);
const rustSubtleLight = Color(0xFFF7E9E4);
const warningSubtleLight = Color(0xFFFFF3D6);
const warningTextLight = Color(0xFF8A5A00);
const infoSubtleLight = Color(0xFFE8F0F8);
const infoTextLight = Color(0xFF1F5A96);
const neutralSubtleLight = Color(0xFFEEF3F6);
const radiusSmall = 6.0;
const radiusControl = 10.0;
const radiusPanel = 14.0;
const space4 = 4.0;
const space8 = 8.0;
const space12 = 12.0;
const space16 = 16.0;
const space24 = 24.0;
const space32 = 32.0;
const space40 = 40.0;

ColorScheme appColorScheme(Brightness brightness) {
  final dark = brightness == Brightness.dark;
  final primary = dark ? tealAccent : teal;
  final secondary = dark ? tealAccent : teal;
  final tertiary = dark ? const Color(0xFFE27A5E) : rust;
  final surface = dark ? const Color(0xFF122B40) : Colors.white;
  final onSurface = dark ? const Color(0xFFF1F5F8) : navy;
  return ColorScheme(
    brightness: brightness,
    primary: primary,
    onPrimary: dark ? navy : Colors.white,
    primaryContainer: dark ? const Color(0xFF12403C) : tealSubtleLight,
    onPrimaryContainer: dark ? const Color(0xFFF1F5F8) : navy,
    secondary: secondary,
    onSecondary: Colors.white,
    secondaryContainer: dark ? const Color(0xFF12403C) : tealSubtleLight,
    onSecondaryContainer: dark ? const Color(0xFFF1F5F8) : navy,
    tertiary: tertiary,
    onTertiary: Colors.white,
    tertiaryContainer: dark ? const Color(0xFF4A2A22) : rustSubtleLight,
    onTertiaryContainer: onSurface,
    error: dark ? const Color(0xFFE27A5E) : rust,
    onError: Colors.white,
    errorContainer: dark ? const Color(0xFF4A2A22) : rustSubtleLight,
    onErrorContainer: onSurface,
    surface: surface,
    onSurface: onSurface,
    onSurfaceVariant: dark ? const Color(0xFFB4C5D2) : secondaryLight,
    outline: dark ? const Color(0xFF27455C) : borderStrongLight,
    outlineVariant: dark ? const Color(0xFF27455C) : borderLight,
    shadow: Colors.black,
    scrim: Colors.black,
    inverseSurface: dark ? Colors.white : const Color(0xFF1A3347),
    onInverseSurface: dark ? navy : Colors.white,
    inversePrimary: dark ? teal : tealAccent,
    surfaceTint: primary,
  );
}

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
                    style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                      color: Theme.of(context).colorScheme.onSurfaceVariant,
                    ),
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
    color: Theme.of(context).colorScheme.surface,
    shape: RoundedRectangleBorder(
      side: BorderSide(color: Theme.of(context).colorScheme.outlineVariant),
      borderRadius: BorderRadius.circular(radiusPanel),
    ),
    child: Padding(
      padding: const EdgeInsets.all(24),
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
  const Notice(this.message, {super.key, this.error = false, this.warning = false});
  final String message;
  final bool error;
  final bool warning;

  @override
  Widget build(BuildContext context) => Container(
    margin: const EdgeInsets.symmetric(vertical: 6),
    padding: const EdgeInsets.all(12),
    decoration: BoxDecoration(
      color: error
          ? Theme.of(context).colorScheme.errorContainer
          : warning
              ? (Theme.of(context).brightness == Brightness.dark ? const Color(0xFF4A3A12) : warningSubtleLight)
              : (Theme.of(context).brightness == Brightness.dark ? const Color(0xFF1B3A57) : infoSubtleLight),
      borderRadius: BorderRadius.circular(radiusControl),
    ),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(error ? Icons.error_outline : warning ? Icons.warning_amber_outlined : Icons.info_outline, size: 20, color: error ? Theme.of(context).colorScheme.error : warning ? (Theme.of(context).brightness == Brightness.dark ? const Color(0xFFF2C26B) : warningTextLight) : (Theme.of(context).brightness == Brightness.dark ? const Color(0xFF8DB9E8) : infoTextLight)),
        const SizedBox(width: 10),
        Expanded(child: SelectableText(message, style: TextStyle(color: error ? Theme.of(context).colorScheme.error : warning ? (Theme.of(context).brightness == Brightness.dark ? const Color(0xFFF2C26B) : warningTextLight) : (Theme.of(context).brightness == Brightness.dark ? const Color(0xFF8DB9E8) : infoTextLight)))),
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
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final riskColor = category == 'higher' ? colors.tertiary : colors.primary;
    return Chip(
      avatar: Icon(Icons.circle, color: riskColor, size: 12),
      label: Text(
        category == 'higher' ? 'Higher predicted risk' : 'Lower predicted risk',
      ),
    );
  }
}

class ThresholdGauge extends StatelessWidget {
  const ThresholdGauge({super.key, required this.score, required this.threshold});
  final num? score;
  final num? threshold;

  @override
  Widget build(BuildContext context) {
    if (score == null) return const Text('Unavailable');
    final maxScore = score! > .5 ? score!.toDouble() : .5;
    final colors = Theme.of(context).colorScheme;
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      SizedBox(height: 90, width: 300, child: CustomPaint(
        painter: _GaugePainter(score: score!.toDouble(), threshold: threshold?.toDouble() ?? .5, max: maxScore, teal: colors.primary, rust: colors.tertiary, border: colors.outlineVariant, marker: colors.onSurface),
      )),
      Text('Score ${number(score)}  ·  Decision threshold ${number(threshold)}'),
      if (score! > .5) const Text('The score exceeds the usual 0.5 scale; the gauge expands to include it.'),
    ]);
  }
}

class _GaugePainter extends CustomPainter {
  _GaugePainter({required this.score, required this.threshold, required this.max, required this.teal, required this.rust, required this.border, required this.marker});
  final double score, threshold, max;
  final Color teal, rust, border, marker;
  @override
  void paint(Canvas canvas, Size size) {
    final rect = Rect.fromLTWH(8, 8, size.width - 16, (size.height - 16) * 2);
    final start = 3.141592653589793;
    final sweep = 3.141592653589793;
    final base = Paint()..color = border..style = PaintingStyle.stroke..strokeWidth = 14..strokeCap = StrokeCap.round;
    final progress = Paint()
      ..color = (score >= threshold ? rust : teal)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 14
      ..strokeCap = StrokeCap.round;
    canvas.drawArc(rect, start, sweep, false, base);
    canvas.drawArc(rect, start, sweep * (score / max).clamp(0, 1).toDouble(), false, progress);
    final x = rect.left + rect.width * (threshold / max).clamp(0, 1).toDouble();
    canvas.drawLine(Offset(x, rect.top + rect.height / 2 - 7), Offset(x, rect.top + rect.height / 2 + 7), Paint()..color = marker..strokeWidth = 3);
  }
  @override
  bool shouldRepaint(covariant _GaugePainter old) =>
      score != old.score ||
      threshold != old.threshold ||
      max != old.max ||
      teal != old.teal ||
      rust != old.rust ||
      border != old.border ||
      marker != old.marker;
}

class DivergingBar extends StatelessWidget {
  const DivergingBar({super.key, required this.label, required this.value, required this.maximum});
  final String label;
  final num value;
  final double maximum;
  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final fraction = maximum == 0 ? 0.0 : value.abs() / maximum;
    return Padding(padding: const EdgeInsets.symmetric(vertical: 6), child: Row(children: [
      Expanded(flex: 3, child: Text(label, maxLines: 1, overflow: TextOverflow.ellipsis)),
      Expanded(flex: 5, child: SizedBox(height: 18, child: Row(children: [
        Expanded(child: Align(alignment: Alignment.centerRight, child: FractionallySizedBox(widthFactor: value < 0 ? fraction : 0, child: Container(height: 10, color: colors.primary)))),
        Container(width: 1, height: 18, color: Theme.of(context).colorScheme.outlineVariant),
        Expanded(child: Align(alignment: Alignment.centerLeft, child: FractionallySizedBox(widthFactor: value >= 0 ? fraction : 0, child: Container(height: 10, color: colors.tertiary)))),
      ]))),
      SizedBox(width: 74, child: Text(number(value), textAlign: TextAlign.right)),
    ]));
  }
}

class RatioTile extends StatelessWidget {
  const RatioTile({super.key, required this.label, required this.value});
  final String label;
  final dynamic value;
  @override
  Widget build(BuildContext context) => Container(
    constraints: const BoxConstraints(minWidth: 150),
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(color: Theme.of(context).colorScheme.surface, border: Border.all(color: Theme.of(context).colorScheme.outlineVariant), borderRadius: BorderRadius.circular(10)),
    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(label, style: Theme.of(context).textTheme.labelLarge), const SizedBox(height: 6), Text(value is num ? number(value) : value == null ? 'Unavailable' : '$value', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))]),
  );
}

class MetricChart extends StatelessWidget {
  const MetricChart({
    super.key,
    required this.points,
    this.firstDate,
    this.lastDate,
    this.bounds,
    this.threshold,
  });
  final List<FlSpot> points;
  final String? firstDate;
  final String? lastDate;
  final (double, double)? bounds;
  final double? threshold;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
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
                bottomTitles: AxisTitles(sideTitles: SideTitles(showTitles: true, reservedSize: 32, interval: points.length > 1 ? ((points.last.x - points.first.x) / (points.length - 1).clamp(1, 4)).toDouble() : 1.0, getTitlesWidget: (value, meta) {
                  final date = DateTime.fromMillisecondsSinceEpoch((value * 86400000).round());
                  final label = '${date.year}-${date.month.toString().padLeft(2, '0')}';
                  return Padding(padding: const EdgeInsets.only(top: 6), child: Text(label, style: Theme.of(context).textTheme.labelSmall));
                })),
              ),
              extraLinesData: threshold == null ? const ExtraLinesData() : ExtraLinesData(horizontalLines: [HorizontalLine(y: threshold!, color: colors.tertiary, strokeWidth: 1.5, dashArray: [5, 4])]),
              lineBarsData: [
                LineChartBarData(
                  spots: points,
                  color: colors.primary,
                  barWidth: 2.6,
                  dotData: FlDotData(show: true, getDotPainter: (spot, percent, bar, index) => FlDotCirclePainter(radius: 4, color: threshold != null && spot.y > threshold! ? colors.tertiary : colors.primary, strokeWidth: 1, strokeColor: colors.surface)),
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
