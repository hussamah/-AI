"""Score fusion contract shared by every product layer.

Phase 0 defines the contract only. The engine modules (statistics,
classifier, structure, watermark/C2PA) are implemented in Phase 1.
No LLM is used anywhere in the engine.
"""

from dataclasses import dataclass
from enum import StrEnum

from app.core.config import Settings


class Label(StrEnum):
    LIKELY_HUMAN = "likely_human"
    INCONCLUSIVE = "inconclusive"
    LIKELY_AI = "likely_ai"


@dataclass(frozen=True)
class EngineScores:
    classifier: float
    statistics: float
    structure: float


def fuse(scores: EngineScores, settings: Settings) -> float:
    """Fixed weighted average. Returns a probability in [0, 1]."""
    total = settings.weight_classifier + settings.weight_statistics + settings.weight_structure
    value = (
        scores.classifier * settings.weight_classifier
        + scores.statistics * settings.weight_statistics
        + scores.structure * settings.weight_structure
    ) / total
    return min(1.0, max(0.0, value))


def label_for(score: float, settings: Settings) -> Label:
    """Inclusive band: a score on either boundary is inconclusive."""
    if settings.inconclusive_low <= score <= settings.inconclusive_high:
        return Label.INCONCLUSIVE
    return Label.LIKELY_AI if score > settings.inconclusive_high else Label.LIKELY_HUMAN
