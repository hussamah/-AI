"""Statistical module: perplexity-style and stylometric measures.

No language model is used. The "perplexity-style" measure is the mean and spread
of word surprisal under a unigram frequency table built from human reference text
(see eval/build_frequency_tables.py). Burstiness is the variation of sentence
length and of surprisal across sentences.

Feature values are mapped to a probability with a small logistic model whose
coefficients are fitted by the evaluation harness (models/stats_v1.json).
"""

from __future__ import annotations

import gzip
import json
import math
import statistics as st
from collections import Counter
from functools import lru_cache
from pathlib import Path

from app.engine import text as T
from app.engine.lexicon import FUNCTION_WORDS, MARKERS

MODELS = Path(__file__).parent / "models"

FEATURES = [
    "sent_len_mean",
    "sent_len_cv",
    "mattr",
    "hapax_ratio",
    "word_len_mean",
    "repeat_trigram_ratio",
    "punct_per_word",
    "function_word_ratio",
    "marker_density",
    "surprisal_mean",
    "surprisal_std",
    "surprisal_sentence_cv",
]


@lru_cache(maxsize=4)
def frequency_table(lang: str) -> dict[str, float] | None:
    path = MODELS / f"freq_{lang}.json.gz"
    if not path.exists():
        return None
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)  # word -> log10 probability


def _mattr(tokens: list[str], window: int = 50) -> float:
    if not tokens:
        return 0.0
    if len(tokens) <= window:
        return len(set(tokens)) / len(tokens)
    counts = Counter(tokens[:window])
    total = len(counts)
    acc = total
    for i in range(window, len(tokens)):
        out, inc = tokens[i - window], tokens[i]
        counts[out] -= 1
        if counts[out] == 0:
            del counts[out]
            total -= 1
        if counts[inc] == 0:
            total += 1
        counts[inc] += 1
        acc += total
    return acc / ((len(tokens) - window + 1) * window)


def _cv(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = st.fmean(values)
    return st.pstdev(values) / mean if mean else 0.0


def features(text: str, lang: str) -> dict[str, float]:
    lang = "ar" if lang == "ar" else "en" if lang == "en" else _dominant(text)
    clean = T.strip_for_analysis(text)
    lower = clean.lower()
    tokens = [w.lower() for w in T.words(clean)]
    n = max(len(tokens), 1)
    sents = T.sentences(clean) or [clean]
    sent_lens = [len(T.words(s)) for s in sents]

    counts = Counter(tokens)
    trigrams = Counter(zip(tokens, tokens[1:], tokens[2:], strict=False))
    repeated = sum(c for c in trigrams.values() if c > 1)
    punct = sum(1 for ch in clean if ch in ".,;:!?،؛؟-—()\"'«»")

    markers = sum(lower.count(m) for m in MARKERS[lang])
    fw = FUNCTION_WORDS[lang]

    table = frequency_table(lang)
    surp_mean = surp_std = surp_cv = 0.0
    if table:
        floor = min(table.values()) - 1.0
        per_word = [-table.get(t, floor) for t in tokens]
        surp_mean = st.fmean(per_word) if per_word else 0.0
        surp_std = st.pstdev(per_word) if len(per_word) > 1 else 0.0
        per_sent = []
        for s in sents:
            ws = [-table.get(w.lower(), floor) for w in T.words(s)]
            if ws:
                per_sent.append(st.fmean(ws))
        surp_cv = _cv(per_sent)

    return {
        "sent_len_mean": st.fmean(sent_lens) if sent_lens else 0.0,
        "sent_len_cv": _cv([float(x) for x in sent_lens]),
        "mattr": _mattr(tokens),
        "hapax_ratio": sum(1 for c in counts.values() if c == 1) / n,
        "word_len_mean": st.fmean(len(t) for t in tokens) if tokens else 0.0,
        "repeat_trigram_ratio": repeated / max(len(tokens) - 2, 1),
        "punct_per_word": punct / n,
        "function_word_ratio": sum(1 for t in tokens if t in fw) / n,
        "marker_density": 100.0 * markers / n,
        "surprisal_mean": surp_mean,
        "surprisal_std": surp_std,
        "surprisal_sentence_cv": surp_cv,
    }


def _dominant(text: str) -> str:
    ar = len(T.ARABIC_LETTER.findall(text))
    la = len(T.LATIN_LETTER.findall(text))
    return "ar" if ar >= la else "en"


# Uncalibrated fallback: low sentence-length variation and dense discourse markers
# lean toward machine text. Replaced by fitted coefficients when available.
_DEFAULT = {
    "version": "default-uncalibrated",
    "languages": {
        lang: {
            "mean": {f: 0.0 for f in FEATURES} | {"sent_len_cv": 0.45, "marker_density": 0.3},
            "scale": {f: 1.0 for f in FEATURES} | {"sent_len_cv": 0.2, "marker_density": 0.4},
            "coef": {f: 0.0 for f in FEATURES} | {"sent_len_cv": -1.0, "marker_density": 1.0},
            "intercept": 0.0,
        }
        for lang in ("ar", "en")
    },
}


@lru_cache(maxsize=1)
def model() -> dict:
    path = MODELS / "stats_v1.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return _DEFAULT


def score_features(feats: dict[str, float], lang: str) -> float:
    lang = lang if lang in ("ar", "en") else "en"
    params = model()["languages"][lang]
    z = params["intercept"]
    for f in FEATURES:
        scale = params["scale"][f] or 1.0
        z += params["coef"][f] * (feats[f] - params["mean"][f]) / scale
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def score(text: str, lang: str) -> tuple[float, dict[str, float]]:
    feats = features(text, lang)
    eff_lang = lang if lang in ("ar", "en") else _dominant(text)
    return score_features(feats, eff_lang), feats
