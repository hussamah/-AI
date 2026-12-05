"""Short explanation (3 to 5 points) in Arabic and English.

Wording describes likelihood and signals. It never claims proof of authorship.
"""

from __future__ import annotations

from app.core.scoring import Label

LABEL_POINT = {
    Label.LIKELY_AI: (
        "تشير المؤشرات إلى احتمال مرتفع ({p}%) أن يكون النص مولَّداً بالذكاء الاصطناعي. هذا تقدير وليس دليلاً.",
        "Signals suggest a high likelihood ({p}%) that the text is AI-generated. This is an estimate, not proof.",
    ),
    Label.LIKELY_HUMAN: (
        "تشير المؤشرات إلى احتمال منخفض ({p}%) أن يكون النص مولَّداً بالذكاء الاصطناعي. هذا تقدير وليس دليلاً.",
        "Signals suggest a low likelihood ({p}%) that the text is AI-generated. This is an estimate, not proof.",
    ),
    Label.INCONCLUSIVE: (
        "النتيجة غير حاسمة ({p}%): المؤشرات متضاربة ولا تسمح بترجيح أي اتجاه.",
        "The result is inconclusive ({p}%): the signals are mixed and do not point either way.",
    ),
}


def explain(
    *, label, score, lang, stat_features, struct, clf_score, paragraphs, notes
) -> dict[str, list[str]]:
    pct = round(score * 100)
    ar = [LABEL_POINT[label][0].format(p=pct)]
    en = [LABEL_POINT[label][1].format(p=pct)]

    def add(a: str, e: str) -> None:
        if len(ar) < 5:
            ar.append(a)
            en.append(e)

    if clf_score is not None:
        if clf_score >= 0.65:
            add(
                "نموذج التصنيف وجد أنماطاً لغوية تشبه النصوص المولَّدة.",
                "The classifier found language patterns similar to generated text.",
            )
        elif clf_score <= 0.35:
            add(
                "نموذج التصنيف وجد أنماطاً أقرب إلى الكتابة البشرية.",
                "The classifier found patterns closer to human writing.",
            )
    if "classifier_unavailable" in notes:
        add(
            "لم يتوفر نموذج التصنيف لهذا الفحص، فاعتمدت النتيجة على الإحصاء والبنية فقط.",
            "The classifier was unavailable for this scan; the result relies on statistics and structure only.",
        )

    cv = stat_features.get("sent_len_cv", 0.5)
    if cv < 0.3:
        add(
            "أطوال الجمل متقاربة جداً، وهذا شائع في النصوص المولَّدة.",
            "Sentence lengths are very uniform, which is common in generated text.",
        )
    elif cv > 0.6:
        add(
            "أطوال الجمل متنوعة، وهذا شائع في الكتابة البشرية.",
            "Sentence lengths vary a lot, which is common in human writing.",
        )
    if stat_features.get("marker_density", 0) > 0.8:
        add(
            "يتكرر استخدام عبارات ربط نمطية (مثل «علاوة على ذلك»).",
            'Stock transition phrases (such as "moreover") appear often.',
        )

    s = struct.signals
    if s.get("invisible_characters"):
        add("وُجدت محارف غير مرئية داخل النص.", "Invisible characters were found in the text.")
    if s.get("possible_text_watermark"):
        add(
            "وُجد نمط قد يكون علامة مائية نصية.", "A pattern that may be a text watermark was found."
        )
    if s.get("c2pa_manifest"):
        add(
            "يحتوي الملف على بيانات مصدر (C2PA) يجب فحصها.",
            "The file contains provenance data (C2PA) worth checking.",
        )

    flagged = [p for p in paragraphs if p.label == Label.LIKELY_AI.value]
    if flagged and len(paragraphs) > 1:
        add(
            f"{len(flagged)} من {len(paragraphs)} فقرات حصلت على درجة مرتفعة.",
            f"{len(flagged)} of {len(paragraphs)} paragraphs scored high.",
        )

    if len(ar) < 3:
        add(
            "الدرجة احتمالية وقد تخطئ، خصوصاً مع النصوص القصيرة أو المحرَّرة.",
            "The score is probabilistic and can be wrong, especially for short or edited text.",
        )
    if len(ar) < 3:
        add(
            "لا تُستخدم هذه النتيجة وحدها لاتخاذ قرار بحق كاتب النص.",
            "Do not use this result alone to make decisions about the author.",
        )
    return {"ar": ar, "en": en}
