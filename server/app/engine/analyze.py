"""Engine entry point: normalize, run modules, fuse, explain.

The result is a probability with an explanation, never a verdict.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from app.core.config import Settings
from app.core.scoring import EngineScores, Label, fuse, label_for
from app.engine import classifier as C
from app.engine import statistics as S
from app.engine import structure as R
from app.engine import text as T
from app.engine.explain import explain

ENGINE_VERSION = "1.0.0"
MIN_PARAGRAPH_WORDS = 25


@dataclass
class ParagraphScore:
    index: int
    score: float
    label: str
    word_count: int


@dataclass
class AnalysisResult:
    score: float
    label: str
    language: str
    word_count: int
    engines: dict[str, float | None]
    weights: dict[str, float]
    paragraphs: list[ParagraphScore]
    explanation: dict[str, list[str]]
    signals: dict[str, bool]
    engine_version: str = ENGINE_VERSION
    elapsed_ms: int = 0
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _effective_weights(settings: Settings, has_classifier: bool) -> dict[str, float]:
    w = {
        "classifier": settings.weight_classifier if has_classifier else 0.0,
        "statistics": settings.weight_statistics,
        "structure": settings.weight_structure,
    }
    total = sum(w.values())
    return {k: v / total for k, v in w.items()}


def analyze(
    raw_text: str,
    settings: Settings,
    *,
    metadata: dict[str, bool] | None = None,
    classifier: C.Classifier | None = None,
    use_default_classifier: bool = True,
) -> AnalysisResult:
    start = time.perf_counter()
    norm = T.normalize(raw_text)
    text = norm.text
    lang = T.detect_language(text)
    clf = (
        classifier
        if classifier is not None
        else (C.default_classifier() if use_default_classifier else None)
    )
    notes: list[str] = []
    if clf is None:
        notes.append("classifier_unavailable")

    stat_score, stat_feats = S.score(text, lang)
    struct = R.analyze(raw_text, norm, metadata or {})

    paras = T.paragraphs(text) or [text]
    to_classify = [text] + paras if clf else []
    clf_scores = clf.predict(to_classify) if clf else []
    clf_doc = clf_scores[0] if clf_scores else None

    weights = _effective_weights(settings, clf is not None)
    w_settings = settings.model_copy(
        update={
            "weight_classifier": weights["classifier"],
            "weight_statistics": weights["statistics"],
            "weight_structure": weights["structure"],
        }
    )
    combined = fuse(EngineScores(clf_doc or 0.0, stat_score, struct.score), w_settings)
    label = label_for(combined, settings)

    para_results: list[ParagraphScore] = []
    for i, p in enumerate(paras):
        wc = T.count_words(p)
        if wc >= MIN_PARAGRAPH_WORDS:
            p_stat, _ = S.score(p, lang)
            p_clf = clf_scores[i + 1] if clf else 0.0
            p_score = fuse(EngineScores(p_clf, p_stat, struct.score), w_settings)
        else:
            # Too short to judge alone: inherit the document score.
            p_score = combined
        para_results.append(
            ParagraphScore(i, round(p_score, 4), label_for(p_score, settings).value, wc)
        )

    explanation = explain(
        label=label,
        score=combined,
        lang=lang,
        stat_features=stat_feats,
        struct=struct,
        clf_score=clf_doc,
        paragraphs=para_results,
        notes=notes,
    )
    return AnalysisResult(
        score=round(combined, 4),
        label=label.value,
        language=lang,
        word_count=T.count_words(text),
        engines={
            "classifier": None if clf_doc is None else round(clf_doc, 4),
            "statistics": round(stat_score, 4),
            "structure": round(struct.score, 4),
        },
        weights={k: round(v, 4) for k, v in weights.items()},
        paragraphs=para_results,
        explanation=explanation,
        signals=struct.signals,
        elapsed_ms=int((time.perf_counter() - start) * 1000),
        notes=notes,
    )


__all__ = ["AnalysisResult", "Label", "analyze"]
