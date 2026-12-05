"""Error reports must never carry user text (Phase 6 acceptance)."""

import json

import sentry_sdk
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.observability import scrub_breadcrumb, scrub_event

PERSONAL = "سري جداً: رقم هاتفي 07701234567 and my diary entry"


def test_scrub_event_removes_personal_text():
    event = {
        "message": PERSONAL,
        "logentry": {"message": PERSONAL, "params": [PERSONAL]},
        "request": {
            "method": "POST",
            "url": "https://api/x?q=" + PERSONAL,
            "data": {"text": PERSONAL},
            "headers": {"Authorization": "Bearer abc"},
            "cookies": {"s": "1"},
            "query_string": PERSONAL,
        },
        "user": {"email": "a@b.c"},
        "extra": {"text": PERSONAL},
        "exception": {
            "values": [
                {
                    "type": "ValueError",
                    "value": PERSONAL,
                    "stacktrace": {
                        "frames": [
                            {"function": "f", "vars": {"text": PERSONAL}, "context_line": PERSONAL}
                        ]
                    },
                }
            ]
        },
        "breadcrumbs": {
            "values": [{"message": PERSONAL, "data": {"text": PERSONAL, "status": 200}}]
        },
    }
    out = json.dumps(scrub_event(event), ensure_ascii=False)
    assert PERSONAL not in out and "07701234567" not in out and "Bearer" not in out
    assert '"status": 200' in out


def test_scrub_breadcrumb():
    c = scrub_breadcrumb({"message": PERSONAL, "data": {"body": PERSONAL, "elapsed_ms": 3}})
    assert PERSONAL not in json.dumps(c, ensure_ascii=False)


def test_end_to_end_sentry_capture_has_no_personal_text():
    """Send a real error through the Sentry SDK with our hooks and inspect the envelope."""
    captured = []

    class Transport(sentry_sdk.transport.Transport):
        def capture_envelope(self, envelope):
            captured.append(envelope.serialize().decode("utf-8", "replace"))

    sentry_sdk.init(
        dsn="https://public@example.invalid/1",
        transport=Transport,
        before_send=scrub_event,
        before_breadcrumb=scrub_breadcrumb,
        max_request_body_size="never",
        traces_sample_rate=0.0,
    )
    app = FastAPI()

    @app.post("/boom")
    def boom(payload: dict):
        text = payload["text"]
        sentry_sdk.add_breadcrumb(message=f"got {text}")
        raise ValueError(f"failed on {text}")

    client = TestClient(app, raise_server_exceptions=False)
    client.post("/boom?x=" + PERSONAL, json={"text": PERSONAL})
    sentry_sdk.flush()
    sentry_sdk.init(dsn=None)
    assert captured, "no event captured"
    blob = "\n".join(captured)
    assert PERSONAL not in blob
    assert "07701234567" not in blob
    assert json.dumps(PERSONAL)[1:-1] not in blob  # escaped form
