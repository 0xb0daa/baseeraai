/// Pure presentation checks shared by the assessment and history screens.
int? periodLengthDays(String start, String end) {
  final first = DateTime.tryParse(start.trim());
  final last = DateTime.tryParse(end.trim());
  if (first == null || last == null || last.isBefore(first)) return null;
  return last.difference(first).inDays;
}

bool periodLengthIsTypical(int days) => days >= 350 && days <= 380;

bool accountingIdentityMatches(
  Map<String, num> values, {
  required int unitMultiplier,
}) {
  final assets = values['total_assets'];
  final liabilities = values['total_liabilities'];
  final equity = values['equity'] ?? values['total_equity'];
  if (assets == null || liabilities == null || equity == null) return false;
  final normalizedAssets = assets * unitMultiplier;
  final normalizedDifference = (assets - liabilities - equity).abs() * unitMultiplier;
  final tolerance = (2 * unitMultiplier).toDouble();
  final relativeTolerance = normalizedAssets.abs() * 0.005;
  return normalizedDifference <=
      (tolerance > relativeTolerance ? tolerance : relativeTolerance);
}

bool requiredAccountsPresent(Map<String, num> values, Iterable<String> required) =>
    required.every((id) => values.containsKey(id));

bool historyAssessmentsCompatible(Map<String, dynamic> a, Map<String, dynamic> b) {
  final periodA = a['period'] is Map ? a['period'] as Map : const {};
  final periodB = b['period'] is Map ? b['period'] as Map : const {};
  final version = a['model_id'];
  final currency = periodA['currency'];
  final basis = periodA['basis'];
  return version is String && currency is String && basis is String &&
      version == b['model_id'] && currency == periodB['currency'] &&
      basis == periodB['basis'];
}
