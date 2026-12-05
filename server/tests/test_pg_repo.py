"""PostgresRepository against a real Postgres with the Supabase migrations applied.

Runs in CI's database job (DETECTOR_TEST_DATABASE_URL set). Skipped elsewhere.
Proves: raw text is deleted on schedule and logged without content, and the training
export holds no raw text or identifiers.
"""

import json
import os
import uuid

import pytest

DSN = os.environ.get("DETECTOR_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DSN, reason="needs DETECTOR_TEST_DATABASE_URL")

TEXT = "ذهبت إلى السوق صباحاً واشتريت الخبز. unique-marker-91c2 " * 5


@pytest.fixture
def pg():
    import psycopg

    from app.db.repo import PostgresRepository

    repo = PostgresRepository(DSN)
    uid = uuid.uuid4()
    with psycopg.connect(DSN, autocommit=True) as conn:
        conn.execute("insert into auth.users (id) values (%s)", (uid,))
    yield repo, uid


def _result(score=0.7):
    return {
        "score": score,
        "label": "likely_ai",
        "language": "ar",
        "word_count": 40,
        "engines": {"classifier": 0.8, "statistics": 0.6, "structure": 0.3},
        "weights": {"classifier": 0.6, "statistics": 0.3, "structure": 0.1},
        "paragraphs": [{"index": 0, "score": 0.7, "label": "likely_ai", "word_count": 40}],
        "explanation": {"ar": ["a", "b", "c"], "en": ["a", "b", "c"]},
        "signals": {},
        "notes": [],
        "engine_version": "test",
        "elapsed_ms": 1,
    }


def test_lifecycle(pg):
    import psycopg

    from app.services.scans import training_row

    repo, uid = pg
    sub = repo.create_submission(uid, source="paste", language="ar", word_count=40, raw_text=TEXT)
    assert repo.get_raw_text(uid, sub.id) == TEXT
    repo.save_result(sub, _result())
    repo.add_training_features(training_row(_result()))
    assert repo.get_result(uid, sub.id)["score"] == pytest.approx(0.7)
    assert repo.history(uid)[0]["text_available"] is True

    # Not yet expired: purge leaves it.
    repo.purge_expired()
    assert repo.get_raw_text(uid, sub.id) == TEXT

    # Age the row past 15 days, then purge.
    with psycopg.connect(DSN, autocommit=True) as conn:
        conn.execute(
            "update public.submission_texts set created_at = now() - interval '16 days', "
            "expires_at = now() - interval '1 day' where submission_id = %s",
            (sub.id,),
        )
    assert repo.purge_expired() >= 1
    assert repo.get_raw_text(uid, sub.id) is None
    assert repo.history(uid)[0]["text_available"] is False
    assert repo.get_result(uid, sub.id) is not None  # scores survive
    log = repo.deletion_log()
    assert any(e["submission_id"] == str(sub.id) and e["reason"] == "retention" for e in log)
    assert "unique-marker-91c2" not in json.dumps(log)

    export = json.dumps(repo.training_export(), ensure_ascii=False)
    assert "unique-marker-91c2" not in export and "السوق" not in export
    assert str(uid) not in export and str(sub.id) not in export


def test_user_delete_and_account_delete(pg):
    repo, uid = pg
    sub = repo.create_submission(uid, source="paste", language="ar", word_count=40, raw_text=TEXT)
    assert repo.delete_texts(uid, sub.id, "user_request") == 1
    assert repo.get_raw_text(uid, sub.id) is None
    sub2 = repo.create_submission(uid, source="paste", language="ar", word_count=40, raw_text=TEXT)
    repo.delete_account(uid)
    assert repo.get_submission(uid, sub2.id) is None
    assert any(
        e["submission_id"] == str(sub2.id) and e["reason"] == "account_deleted"
        for e in repo.deletion_log()
    )


def test_entitlement_and_purchase(pg):
    repo, uid = pg
    ent = repo.get_entitlement(uid)
    assert ent.trials_used == 0
    ent.trials_used = 1
    repo.save_entitlement(ent)
    assert repo.get_entitlement(uid).trials_used == 1
    tx = f"tx-{uuid.uuid4()}"
    assert repo.record_purchase(
        uid, store="google_play", product_id="p", transaction_id=tx, expires_at=None
    )
    other = uuid.uuid4()
    import psycopg

    with psycopg.connect(DSN, autocommit=True) as conn:
        conn.execute("insert into auth.users (id) values (%s)", (other,))
    # The same receipt cannot unlock a second account.
    assert not repo.record_purchase(
        other, store="google_play", product_id="p", transaction_id=tx, expires_at=None
    )
