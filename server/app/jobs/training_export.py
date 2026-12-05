"""Export anonymized training data: derived features and labels only.

Refuses to write a row that contains anything that looks like raw text or identifiers.
Usage: python -m app.jobs.training_export out.jsonl
"""

from __future__ import annotations

import json
import sys

from app.db.repo import get_repo

ALLOWED_KEYS = {"id", "language", "dialect", "features", "label", "engine_version", "created_at"}
FORBIDDEN_KEYS = {
    "user_id",
    "submission_id",
    "text",
    "raw_text",
    "email",
    "paragraphs",
    "explanation",
}


def _walk_keys(obj) -> set[str]:
    keys: set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.add(k)
            keys |= _walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            keys |= _walk_keys(v)
    return keys


def validate(row: dict) -> dict:
    extra = set(row) - ALLOWED_KEYS
    bad = _walk_keys(row) & FORBIDDEN_KEYS
    if extra or bad:
        raise ValueError(f"training row has forbidden fields: {sorted(extra | bad)}")
    return row


def export(path: str) -> int:
    rows = [validate(r) for r in get_repo().training_export()]
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    return len(rows)


if __name__ == "__main__":
    print(f"exported {export(sys.argv[1] if len(sys.argv) > 1 else 'training_export.jsonl')} rows")
