"""Sentry error tracking with personal content scrubbed before anything is sent.

The DSN comes only from the environment (DETECTOR_SENTRY_DSN). Without it, Sentry is off.
Scrubbing removes request bodies, query strings, headers, cookies, user data, breadcrumbs'
messages and local variables, so user text cannot leave the server through error reports.
"""

from __future__ import annotations

import re
from typing import Any

from app.core.config import get_settings

SAFE_KEYS = {"submission_id", "elapsed_ms", "count", "status", "code"}
_UUID = re.compile(r"^[0-9a-f-]{36}$")


def scrub_event(event: dict[str, Any], hint: dict[str, Any] | None = None) -> dict[str, Any]:
    req = event.get("request")
    if isinstance(req, dict):
        event["request"] = {k: req[k] for k in ("method", "url") if k in req}
        if "url" in event["request"]:
            event["request"]["url"] = event["request"]["url"].split("?")[0]
    event.pop("user", None)
    event.pop("extra", None)
    for key in ("logentry", "message"):
        if key in event:
            event[key] = "[scrubbed]" if isinstance(event[key], str) else {"message": "[scrubbed]"}
    for exc in (event.get("exception") or {}).get("values", []) or []:
        exc["value"] = "[scrubbed]"
        for frame in (exc.get("stacktrace") or {}).get("frames", []) or []:
            frame.pop("vars", None)
            frame.pop("context_line", None)
            frame.pop("pre_context", None)
            frame.pop("post_context", None)
    crumbs = event.get("breadcrumbs")
    if isinstance(crumbs, dict):
        crumbs = crumbs.get("values")
    for c in crumbs or []:
        c.pop("message", None)
        c["data"] = {k: v for k, v in (c.get("data") or {}).items() if k in SAFE_KEYS}
    contexts = event.get("contexts") or {}
    contexts.pop("state", None)
    return event


def scrub_breadcrumb(crumb: dict[str, Any], hint: dict[str, Any] | None = None) -> dict[str, Any]:
    crumb.pop("message", None)
    crumb["data"] = {k: v for k, v in (crumb.get("data") or {}).items() if k in SAFE_KEYS}
    return crumb


def init_sentry() -> bool:
    dsn = get_settings().sentry_dsn.get_secret_value()
    if not dsn:
        return False
    import sentry_sdk

    sentry_sdk.init(
        dsn=dsn,
        environment=get_settings().env,
        max_request_body_size="never",
        before_send=scrub_event,
        before_breadcrumb=scrub_breadcrumb,
        traces_sample_rate=0.0,
    )
    return True
