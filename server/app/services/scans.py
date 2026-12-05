"""Scan workflow: create submission, run the engine, store results and training features."""

from __future__ import annotations

import logging

from app.core.config import Settings
from app.db.repo import Repository, Submission
from app.engine.analyze import analyze
from app.engine.extract import Extracted

log = logging.getLogger("detector.scans")


def create(repo: Repository, user_id, extracted: Extracted) -> Submission:
    from app.engine.text import detect_language

    return repo.create_submission(
        user_id,
        source=extracted.source,
        language=detect_language(extracted.text),
        word_count=extracted.word_count,
        raw_text=extracted.text,
    )


def run(
    repo: Repository, sub: Submission, settings: Settings, metadata: dict | None = None
) -> dict | None:
    """Run the engine for a stored submission. Logs ids and timings only, never text."""
    text = repo.get_raw_text(sub.user_id, sub.id)
    if text is None:
        repo.set_status(sub.id, "failed")
        return None
    repo.set_status(sub.id, "running")
    try:
        result = analyze(text, settings, metadata=metadata).to_dict()
    except Exception:
        log.exception("analysis failed", extra={"submission_id": str(sub.id)})
        repo.set_status(sub.id, "failed")
        return None
    repo.save_result(sub, result)
    if not repo.get_profile(sub.user_id).get("training_opt_out"):
        repo.add_training_features(training_row(result))
    log.info(
        "analysis done", extra={"submission_id": str(sub.id), "elapsed_ms": result["elapsed_ms"]}
    )
    return result


def training_row(result: dict) -> dict:
    """Anonymized derived features only: no text, no user id, no submission id."""
    return {
        "language": result["language"],
        "dialect": None,
        "features": {
            "engines": result["engines"],
            "word_count_bucket": _bucket(result["word_count"]),
            "paragraph_count": len(result["paragraphs"]),
            "signals": result["signals"],
        },
        "label": result["label"],
        "engine_version": result["engine_version"],
    }


def _bucket(n: int) -> str:
    for edge in (100, 300, 1000, 5000):
        if n <= edge:
            return f"<={edge}"
    return ">5000"
