"""Structure and invisible-character module, plus watermark / provenance checks.

Watermark and C2PA checks report only when their signals are present.
"""

from __future__ import annotations

import math
import re
import statistics as st
from dataclasses import dataclass, field

from app.engine import text as T

MARKDOWN = re.compile(r"(\*\*[^*]+\*\*|^#{1,6}\s|^\s*[-*•]\s|^\s*\d+[.)]\s)", re.MULTILINE)
EM_DASH = re.compile(r"—")
# Latin-looking letters from other scripts (homoglyph watermarking / evasion).
HOMOGLYPHS = re.compile(r"[аеорсхуіοα]")


@dataclass
class StructureResult:
    score: float
    features: dict[str, float]
    signals: dict[str, bool] = field(default_factory=dict)


def analyze(
    raw_text: str, normalized: T.NormalizedText, metadata: dict[str, bool]
) -> StructureResult:
    text = normalized.text
    n_words = max(T.count_words(text), 1)
    paras = T.paragraphs(text)
    para_lens = [T.count_words(p) for p in paras]

    suspicious_invisible = sum(
        c for name, c in normalized.invisible_counts.items() if name not in {"LRM", "RLM", "ALM"}
    )
    markdown = len(MARKDOWN.findall(text))
    em_dashes = len(EM_DASH.findall(text))
    latin_words = [w for w in re.findall(r"\b\w+\b", raw_text) if T.LATIN_LETTER.search(w)]
    homoglyph_words = sum(1 for w in latin_words if HOMOGLYPHS.search(w))

    para_cv = st.pstdev(para_lens) / st.fmean(para_lens) if len(para_lens) >= 3 else 0.5

    feats = {
        "invisible_per_1k": 1000.0 * suspicious_invisible / n_words,
        "odd_space_per_1k": 1000.0 * normalized.odd_space_count / n_words,
        "markdown_per_100": 100.0 * markdown / n_words,
        "em_dash_per_100": 100.0 * em_dashes / n_words,
        "paragraph_len_cv": para_cv,
        "homoglyph_words": float(homoglyph_words),
    }

    signals = {
        "invisible_characters": suspicious_invisible > 0,
        "possible_text_watermark": homoglyph_words >= 2 or suspicious_invisible >= 5,
        "c2pa_manifest": bool(metadata.get("c2pa_manifest")),
    }

    # Rule-based score; each term is bounded. Weights are initial and evaluated in /eval.
    z = -1.0
    z += min(feats["invisible_per_1k"], 5.0) * 0.6
    z += min(feats["odd_space_per_1k"], 5.0) * 0.2
    z += min(feats["markdown_per_100"], 5.0) * 0.4
    z += min(feats["em_dash_per_100"], 3.0) * 0.5
    z += (0.35 - min(para_cv, 0.35)) * 3.0  # very uniform paragraphs
    z += 1.5 if signals["possible_text_watermark"] else 0.0
    score = 1.0 / (1.0 + math.exp(-z))
    return StructureResult(score=score, features=feats, signals=signals)
