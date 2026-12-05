enum ResultLabel { likelyHuman, inconclusive, likelyAi }

ResultLabel parseLabel(String? v) => switch (v) {
  'likely_ai' => ResultLabel.likelyAi,
  'inconclusive' => ResultLabel.inconclusive,
  _ => ResultLabel.likelyHuman,
};

class ParagraphScore {
  ParagraphScore({
    required this.index,
    required this.score,
    required this.label,
    this.text,
  });
  final int index;
  final double score;
  final ResultLabel label;
  final String? text;

  factory ParagraphScore.fromJson(Map<String, dynamic> j, {String? text}) =>
      ParagraphScore(
        index: j['index'] as int,
        score: (j['score'] as num).toDouble(),
        label: parseLabel(j['label'] as String?),
        text: text,
      );
}

class ScanResult {
  ScanResult({
    required this.id,
    required this.score,
    required this.label,
    required this.engines,
    required this.weights,
    required this.paragraphs,
    required this.explanationAr,
    required this.explanationEn,
  });

  final String id;
  final double score;
  final ResultLabel label;
  final Map<String, double?> engines;
  final Map<String, double> weights;
  final List<ParagraphScore> paragraphs;
  final List<String> explanationAr;
  final List<String> explanationEn;

  List<String> explanation(String languageCode) =>
      languageCode == 'ar' ? explanationAr : explanationEn;

  factory ScanResult.fromJson(
    String id,
    Map<String, dynamic> j, {
    String? sourceText,
  }) {
    final paraTexts = sourceText == null
        ? const <String>[]
        : splitParagraphs(sourceText);
    final paras = (j['paragraphs'] as List).cast<Map<String, dynamic>>();
    final exp = (j['explanation'] as Map).cast<String, dynamic>();
    return ScanResult(
      id: id,
      score: (j['score'] as num).toDouble(),
      label: parseLabel(j['label'] as String?),
      engines: (j['engines'] as Map).map(
        (k, v) =>
            MapEntry(k as String, v == null ? null : (v as num).toDouble()),
      ),
      weights: (j['weights'] as Map).map(
        (k, v) => MapEntry(k as String, (v as num).toDouble()),
      ),
      paragraphs: [
        for (final p in paras)
          ParagraphScore.fromJson(
            p,
            text: (p['index'] as int) < paraTexts.length
                ? paraTexts[p['index'] as int]
                : null,
          ),
      ],
      explanationAr: (exp['ar'] as List).cast<String>(),
      explanationEn: (exp['en'] as List).cast<String>(),
    );
  }
}

/// Mirrors the server's paragraph split so paragraph colors line up with the text.
List<String> splitParagraphs(String text) {
  final normalized = text.replaceAll('\r\n', '\n').trim();
  final parts = normalized
      .split(RegExp(r'\n\s*\n+'))
      .map((p) => p.trim())
      .where((p) => p.isNotEmpty)
      .toList();
  if (parts.length == 1 && parts.first.contains('\n')) {
    final lines = parts.first
        .split('\n')
        .map((l) => l.trim())
        .where((l) => l.isNotEmpty)
        .toList();
    if (lines.length > 1) return lines;
  }
  return parts;
}

class HistoryItem {
  HistoryItem({
    required this.id,
    required this.createdAt,
    required this.status,
    required this.wordCount,
    this.score,
    this.label,
    required this.textAvailable,
  });
  final String id;
  final DateTime createdAt;
  final String status;
  final int wordCount;
  final double? score;
  final ResultLabel? label;
  final bool textAvailable;

  factory HistoryItem.fromJson(Map<String, dynamic> j) => HistoryItem(
    id: j['id'] as String,
    createdAt: DateTime.parse(j['created_at'] as String),
    status: j['status'] as String,
    wordCount: j['word_count'] as int,
    score: (j['score'] as num?)?.toDouble(),
    label: j['label'] == null ? null : parseLabel(j['label'] as String),
    textAvailable: j['text_available'] as bool? ?? false,
  );
}

class Entitlement {
  Entitlement({
    required this.trialNumber,
    required this.trialsTotal,
    required this.trialActive,
    this.trialDaysRemaining,
    required this.subscriptionActive,
    this.subscriptionExpiresAt,
    required this.canScan,
  });
  final int trialNumber;
  final int trialsTotal;
  final bool trialActive;
  final double? trialDaysRemaining;
  final bool subscriptionActive;
  final DateTime? subscriptionExpiresAt;
  final bool canScan;

  bool get trialsLeft => trialNumber < trialsTotal;

  factory Entitlement.fromJson(Map<String, dynamic> j) => Entitlement(
    trialNumber: j['trial_number'] as int,
    trialsTotal: j['trials_total'] as int,
    trialActive: j['trial_active'] as bool,
    trialDaysRemaining: (j['trial_days_remaining'] as num?)?.toDouble(),
    subscriptionActive: j['subscription_active'] as bool,
    subscriptionExpiresAt: j['subscription_expires_at'] == null
        ? null
        : DateTime.parse(j['subscription_expires_at'] as String),
    canScan: j['can_scan'] as bool,
  );
}

class Profile {
  Profile({required this.trainingOptOut});
  final bool trainingOptOut;
}

class ApiException implements Exception {
  ApiException(this.status, this.code, [this.message]);
  final int status;
  final String code;
  final String? message;
  @override
  String toString() => 'ApiException($status, $code)';
}
