"""Server-side entitlements. The client reads them; only the server changes them.

Rules: two free trials of `trial_length_days` each, started on request and tied to the
account; afterwards a store-verified subscription is required to scan.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime, timedelta

from app.core.config import Settings
from app.db.repo import Entitlement, Repository


class EntitlementError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _now() -> datetime:
    return datetime.now(UTC)


def trial_active(ent: Entitlement, now: datetime) -> bool:
    return (
        ent.trial_ends_at is not None
        and ent.trial_started_at is not None
        and ent.trial_ends_at > now
    )


def subscription_active(ent: Entitlement, now: datetime) -> bool:
    return ent.subscription_status == "active" and (
        ent.subscription_expires_at is None or ent.subscription_expires_at > now
    )


def can_scan(ent: Entitlement, now: datetime | None = None) -> bool:
    now = now or _now()
    return subscription_active(ent, now) or trial_active(ent, now)


def start_trial(
    repo: Repository, user_id, settings: Settings, now: datetime | None = None
) -> Entitlement:
    now = now or _now()
    ent = repo.get_entitlement(user_id)
    if subscription_active(ent, now):
        raise EntitlementError("already_subscribed", "An active subscription already covers scans.")
    if trial_active(ent, now):
        raise EntitlementError("trial_active", "A trial is already running.")
    if ent.trials_used >= settings.trial_count:
        raise EntitlementError("no_trials_left", "Both free trials have been used.")
    ent.trials_used += 1
    ent.trial_started_at = now
    ent.trial_ends_at = now + timedelta(days=settings.trial_length_days)
    ent.subscription_status = "trial"
    repo.save_entitlement(ent)
    return ent


def view(ent: Entitlement, settings: Settings, now: datetime | None = None) -> dict:
    now = now or _now()
    remaining = None
    if trial_active(ent, now):
        remaining = max(0.0, (ent.trial_ends_at - now).total_seconds() / 86400)
    d = asdict(ent)
    d["user_id"] = str(ent.user_id)
    for k in ("trial_started_at", "trial_ends_at", "subscription_expires_at"):
        d[k] = d[k].isoformat() if d[k] else None
    d.update(
        trial_number=ent.trials_used,
        trials_total=settings.trial_count,
        trial_active=trial_active(ent, now),
        trial_days_remaining=None if remaining is None else round(remaining, 2),
        subscription_active=subscription_active(ent, now),
        can_scan=can_scan(ent, now),
    )
    return d
