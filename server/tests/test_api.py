import json
from datetime import UTC, datetime, timedelta

from app.jobs.training_export import validate
from tests.conftest import make_token

AR = (
    "ذهبتُ إلى السوق صباحاً، وكان الجو بارداً. اشتريت الخبز والتمر ثم عدت إلى البيت مسرعاً.\n\n"
    "في الطريق قابلت جاري أبا علي، وتحدثنا طويلاً عن المطر الذي لم ينزل هذا العام، "
    "وعن أسعار الطماطم التي ارتفعت كثيراً في الأسابيع الماضية حتى صار الناس يشترونها بالحبة."
)
SECRET_PHRASE = "my-private-phrase-7f3a"


def start_trial(client, auth):
    r = client.post("/v1/me/trials", headers=auth)
    assert r.status_code == 200, r.text
    return r.json()


def scan(client, auth, text=AR):
    return client.post("/v1/scans", json={"text": text}, headers=auth)


def test_requires_sign_in(client):
    assert client.post("/v1/scans", json={"text": "x"}).status_code == 401
    bad = {
        "Authorization": "Bearer "
        + make_token(__import__("uuid").uuid4(), secret="wrong-secret-0123456789abcdef")
    }
    assert client.get("/v1/scans", headers=bad).status_code == 401
    expired = {"Authorization": "Bearer " + make_token(__import__("uuid").uuid4(), exp_offset=-10)}
    assert client.get("/v1/scans", headers=expired).status_code == 401


def test_scan_requires_entitlement(client, auth):
    r = scan(client, auth)
    assert r.status_code == 402
    assert r.json()["detail"]["code"] == "no_entitlement"


def test_sync_scan_and_result(client, auth):
    start_trial(client, auth)
    r = scan(client, auth)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "done"
    res = body["result"]
    assert 3 <= len(res["explanation"]["ar"]) <= 5
    assert (
        client.get(f"/v1/scans/{body['id']}/result", headers=auth).json()["score"] == res["score"]
    )


def test_long_input_runs_as_background_job(client, auth):
    start_trial(client, auth)
    long_text = "\n\n".join([AR] * 10)  # > sync_max_words (200 in tests)
    r = scan(client, auth, long_text)
    assert r.status_code == 202
    sid = r.json()["id"]
    # TestClient runs background tasks before returning.
    assert client.get(f"/v1/scans/{sid}", headers=auth).json()["status"] == "done"
    assert client.get(f"/v1/scans/{sid}/result", headers=auth).status_code == 200


def test_word_limit(client, auth):
    start_trial(client, auth)
    r = scan(client, auth, "كلمة " * 25001)
    assert r.status_code == 413
    assert r.json()["detail"]["code"] == "too_many_words"


def test_file_upload(client, auth):
    start_trial(client, auth)
    r = client.post(
        "/v1/scans/file", headers=auth, files={"file": ("a.txt", AR.encode(), "text/plain")}
    )
    assert r.status_code == 201
    r = client.post(
        "/v1/scans/file", headers=auth, files={"file": ("a.exe", b"MZ", "application/octet-stream")}
    )
    assert r.status_code == 422


def test_users_cannot_see_each_others_scans(client, auth):
    start_trial(client, auth)
    sid = scan(client, auth).json()["id"]
    other = {"Authorization": f"Bearer {make_token(__import__('uuid').uuid4())}"}
    assert client.get(f"/v1/scans/{sid}", headers=other).status_code == 404
    assert client.get(f"/v1/scans/{sid}/result", headers=other).status_code == 404
    assert client.delete(f"/v1/scans/{sid}/text", headers=other).status_code == 404
    assert client.get("/v1/scans", headers=other).json()["items"] == []


def test_history_has_no_text(client, auth):
    start_trial(client, auth)
    scan(client, auth, AR + "\n\n" + SECRET_PHRASE)
    items = client.get("/v1/scans", headers=auth).json()["items"]
    assert len(items) == 1
    assert SECRET_PHRASE not in json.dumps(items)
    assert set(items[0]) == {
        "id",
        "created_at",
        "status",
        "source",
        "language",
        "word_count",
        "score",
        "label",
        "text_available",
    }


def test_reports_pdf_and_docx(client, auth):
    start_trial(client, auth)
    sid = scan(client, auth).json()["id"]
    for fmt, magic in (("pdf", b"%PDF"), ("docx", b"PK")):
        for lang in ("ar", "en"):
            r = client.get(f"/v1/scans/{sid}/report?format={fmt}&lang={lang}", headers=auth)
            assert r.status_code == 200
            assert r.content.startswith(magic)


def test_delete_text_logs_without_content(client, auth, repo):
    start_trial(client, auth)
    sid = scan(client, auth, AR + " " + SECRET_PHRASE).json()["id"]
    assert client.delete(f"/v1/scans/{sid}/text", headers=auth).json() == {"deleted": 1}
    assert client.get(f"/v1/scans/{sid}", headers=auth).json()["text_available"] is False
    # Score survives; text does not.
    assert client.get(f"/v1/scans/{sid}/result", headers=auth).status_code == 200
    log = repo.deletion_log()
    assert log[-1]["reason"] == "user_request"
    assert SECRET_PHRASE not in json.dumps(log)
    # Report still works, with scores only.
    assert client.get(f"/v1/scans/{sid}/report", headers=auth).status_code == 200


def test_raw_text_deleted_after_15_days(client, auth, repo, user):
    start_trial(client, auth)
    sid = scan(client, auth).json()["id"]
    import uuid

    sub_id = uuid.UUID(sid)
    created = repo.texts[sub_id].created_at
    assert repo.texts[sub_id].expires_at == created + timedelta(days=15)
    assert repo.purge_expired(now=created + timedelta(days=14, hours=23)) == 0
    assert repo.purge_expired(now=created + timedelta(days=15)) == 1
    assert sub_id not in repo.texts
    assert repo.deletion_log()[-1] == {
        **repo.deletion_log()[-1],
        "submission_id": sid,
        "reason": "retention",
    }
    item = client.get("/v1/scans", headers=auth).json()["items"][0]
    assert item["text_available"] is False and item["score"] is not None


def test_training_export_has_no_text_or_ids(client, auth, repo, user):
    start_trial(client, auth)
    sid = scan(client, auth, AR + " " + SECRET_PHRASE).json()["id"]
    rows = repo.training_export()
    assert len(rows) == 1
    dumped = json.dumps(rows, ensure_ascii=False)
    assert SECRET_PHRASE not in dumped and "السوق" not in dumped
    assert str(user) not in dumped and sid not in dumped
    for r in rows:
        validate(r)


def test_training_opt_out(client, auth, repo):
    start_trial(client, auth)
    assert client.put("/v1/me/training-opt-out", json={"opt_out": True}, headers=auth).json()[
        "training_opt_out"
    ]
    scan(client, auth)
    assert repo.training_export() == []


def test_validate_rejects_identifiers():
    import pytest

    with pytest.raises(ValueError):
        validate(
            {
                "language": "ar",
                "features": {"user_id": "x"},
                "label": "likely_ai",
                "engine_version": "1",
            }
        )


def test_delete_account(client, auth, repo, user):
    start_trial(client, auth)
    scan(client, auth)
    assert client.delete("/v1/me", headers=auth).json() == {"deleted": True}
    assert repo.history(user) == []
    assert repo.deletion_log()[-1]["reason"] == "account_deleted"


def test_two_trials_only(client, auth, repo, user):
    first = start_trial(client, auth)
    assert first["trial_number"] == 1 and first["trial_active"] and first["can_scan"]
    assert client.post("/v1/me/trials", headers=auth).json()["detail"]["code"] == "trial_active"
    ent = repo.get_entitlement(user)
    ent.trial_ends_at = datetime.now(UTC) - timedelta(seconds=1)
    assert client.get("/v1/me/entitlement", headers=auth).json()["can_scan"] is False
    assert start_trial(client, auth)["trial_number"] == 2
    repo.get_entitlement(user).trial_ends_at = datetime.now(UTC) - timedelta(seconds=1)
    r = client.post("/v1/me/trials", headers=auth)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "no_trials_left"
    assert scan(client, auth).status_code == 402


def test_trial_is_three_days(client, auth):
    e = start_trial(client, auth)
    start = datetime.fromisoformat(e["trial_started_at"])
    end = datetime.fromisoformat(e["trial_ends_at"])
    assert end - start == timedelta(days=3)


def test_client_cannot_write_entitlement(client, auth):
    # There is no endpoint that accepts entitlement fields from the client.
    for method in ("put", "patch", "post"):
        r = getattr(client, method)("/v1/me/entitlement", json={"trials_used": 0}, headers=auth)
        assert r.status_code == 405


# --- Store purchases -----------------------------------------------------------------


class FakeVerifier:
    def __init__(self, active=True, tx="tx-1", fail=None):
        self.active, self.tx, self.fail = active, tx, fail

    def verify(self, *, product_id, token, extra):
        from app.services.stores import VerificationError, VerifiedPurchase

        if self.fail:
            raise VerificationError(self.fail, "nope")
        return VerifiedPurchase(
            "google_play", product_id, self.tx, datetime.now(UTC) + timedelta(days=30), self.active
        )


def _with_verifier(client, verifier):
    from app.api.purchases import get_verifier_factory

    client.app.dependency_overrides[get_verifier_factory] = lambda: lambda store, settings: verifier


def test_verified_purchase_grants_subscription(client, auth):
    _with_verifier(client, FakeVerifier())
    r = client.post(
        "/v1/purchases/verify",
        headers=auth,
        json={"store": "google_play", "product_id": "detector_monthly", "token": "tok"},
    )
    assert r.status_code == 200 and r.json()["subscription_active"] and r.json()["can_scan"]
    assert scan(client, auth).status_code == 201


def test_rejected_purchase_grants_nothing(client, auth):
    _with_verifier(client, FakeVerifier(fail="invalid_purchase"))
    r = client.post(
        "/v1/purchases/verify",
        headers=auth,
        json={"store": "google_play", "product_id": "detector_monthly", "token": "forged"},
    )
    assert r.status_code == 402
    assert client.get("/v1/me/entitlement", headers=auth).json()["can_scan"] is False


def test_unknown_product_rejected(client, auth):
    _with_verifier(client, FakeVerifier())
    r = client.post(
        "/v1/purchases/verify",
        headers=auth,
        json={"store": "google_play", "product_id": "free_forever", "token": "t"},
    )
    assert r.status_code == 422


def test_receipt_cannot_unlock_two_accounts(client, auth):
    import uuid

    _with_verifier(client, FakeVerifier(tx="shared"))
    body = {"store": "google_play", "product_id": "detector_monthly", "token": "t"}
    assert client.post("/v1/purchases/verify", headers=auth, json=body).status_code == 200
    other = {"Authorization": f"Bearer {make_token(uuid.uuid4())}"}
    assert client.post("/v1/purchases/verify", headers=other, json=body).status_code == 409


def test_store_not_configured_is_503(client, auth):
    r = client.post(
        "/v1/purchases/verify",
        headers=auth,
        json={"store": "app_store", "product_id": "detector_monthly", "token": "t"},
    )
    assert r.status_code == 503
