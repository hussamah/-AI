"""Storage layer.

`Repository` is the interface the API uses. `PostgresRepository` talks to the Supabase
Postgres database with a server-side connection (never exposed to clients).
`MemoryRepository` implements the same behavior for development and tests.

Raw text is stored only in `submission_texts`; every deletion is logged without content.
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

RETENTION = timedelta(days=15)


@dataclass
class Submission:
    id: uuid.UUID
    user_id: uuid.UUID
    source: str
    language: str | None
    word_count: int
    status: str
    created_at: datetime
    raw_text_deleted_at: datetime | None = None
    layer: str = "personal"


@dataclass
class Entitlement:
    user_id: uuid.UUID
    trials_used: int = 0
    trial_started_at: datetime | None = None
    trial_ends_at: datetime | None = None
    subscription_status: str = "none"
    subscription_store: str | None = None
    subscription_expires_at: datetime | None = None


@dataclass
class _Text:
    user_id: uuid.UUID
    raw_text: str
    created_at: datetime
    expires_at: datetime


class Repository(Protocol):
    def ensure_user(self, user_id: uuid.UUID) -> None: ...
    def create_submission(
        self,
        user_id: uuid.UUID,
        *,
        source: str,
        language: str | None,
        word_count: int,
        raw_text: str,
    ) -> Submission: ...
    def set_status(self, submission_id: uuid.UUID, status: str) -> None: ...
    def get_submission(self, user_id: uuid.UUID, submission_id: uuid.UUID) -> Submission | None: ...
    def get_raw_text(self, user_id: uuid.UUID, submission_id: uuid.UUID) -> str | None: ...
    def save_result(self, sub: Submission, result: dict[str, Any]) -> None: ...
    def get_result(self, user_id: uuid.UUID, submission_id: uuid.UUID) -> dict[str, Any] | None: ...
    def history(self, user_id: uuid.UUID, limit: int = 100) -> list[dict[str, Any]]: ...
    def delete_texts(
        self, user_id: uuid.UUID, submission_id: uuid.UUID | None, reason: str
    ) -> int: ...
    def get_profile(self, user_id: uuid.UUID) -> dict[str, Any]: ...
    def set_training_opt_out(self, user_id: uuid.UUID, opt_out: bool) -> None: ...
    def add_training_features(self, row: dict[str, Any]) -> None: ...
    def training_export(self) -> list[dict[str, Any]]: ...
    def purge_expired(self, now: datetime | None = None) -> int: ...
    def deletion_log(self) -> list[dict[str, Any]]: ...
    def delete_account(self, user_id: uuid.UUID) -> None: ...
    def get_entitlement(self, user_id: uuid.UUID) -> Entitlement: ...
    def save_entitlement(self, ent: Entitlement) -> None: ...
    def record_purchase(
        self,
        user_id: uuid.UUID,
        *,
        store: str,
        product_id: str,
        transaction_id: str,
        expires_at: datetime | None,
    ) -> bool: ...


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass
class MemoryRepository:
    profiles: dict[uuid.UUID, dict[str, Any]] = field(default_factory=dict)
    submissions: dict[uuid.UUID, Submission] = field(default_factory=dict)
    texts: dict[uuid.UUID, _Text] = field(default_factory=dict)
    results: dict[uuid.UUID, dict[str, Any]] = field(default_factory=dict)
    training: list[dict[str, Any]] = field(default_factory=list)
    log: list[dict[str, Any]] = field(default_factory=list)
    entitlements: dict[uuid.UUID, Entitlement] = field(default_factory=dict)
    purchases: dict[tuple[str, str], uuid.UUID] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def ensure_user(self, user_id):
        self.profiles.setdefault(user_id, {"locale": "ar", "training_opt_out": False})
        self.entitlements.setdefault(user_id, Entitlement(user_id=user_id))

    def create_submission(self, user_id, *, source, language, word_count, raw_text):
        now = _now()
        sub = Submission(uuid.uuid4(), user_id, source, language, word_count, "queued", now)
        self.submissions[sub.id] = sub
        self.texts[sub.id] = _Text(user_id, raw_text, now, now + RETENTION)
        return sub

    def set_status(self, submission_id, status):
        self.submissions[submission_id].status = status

    def get_submission(self, user_id, submission_id):
        sub = self.submissions.get(submission_id)
        return sub if sub and sub.user_id == user_id else None

    def get_raw_text(self, user_id, submission_id):
        t = self.texts.get(submission_id)
        return t.raw_text if t and t.user_id == user_id else None

    def save_result(self, sub, result):
        self.results[sub.id] = result
        sub.status = "done"

    def get_result(self, user_id, submission_id):
        return (
            self.results.get(submission_id) if self.get_submission(user_id, submission_id) else None
        )

    def history(self, user_id, limit=100):
        subs = sorted(
            (s for s in self.submissions.values() if s.user_id == user_id),
            key=lambda s: s.created_at,
            reverse=True,
        )[:limit]
        out = []
        for s in subs:
            r = self.results.get(s.id)
            out.append(_history_row(s, r, s.id in self.texts))
        return out

    def _delete(self, ids, reason):
        now = _now()
        for sid in ids:
            del self.texts[sid]
            self.log.append(
                {"submission_id": str(sid), "reason": reason, "deleted_at": now.isoformat()}
            )
            if sid in self.submissions:
                self.submissions[sid].raw_text_deleted_at = now
        return len(ids)

    def delete_texts(self, user_id, submission_id, reason):
        with self.lock:
            ids = [
                sid
                for sid, t in self.texts.items()
                if t.user_id == user_id and (submission_id is None or sid == submission_id)
            ]
            return self._delete(ids, reason)

    def get_profile(self, user_id):
        self.ensure_user(user_id)
        return dict(self.profiles[user_id])

    def set_training_opt_out(self, user_id, opt_out):
        self.ensure_user(user_id)
        self.profiles[user_id]["training_opt_out"] = opt_out

    def add_training_features(self, row):
        self.training.append(dict(row, id=str(uuid.uuid4()), created_at=_now().isoformat()))

    def training_export(self):
        return [dict(r) for r in self.training]

    def purge_expired(self, now=None):
        now = now or _now()
        with self.lock:
            return self._delete(
                [sid for sid, t in self.texts.items() if t.expires_at <= now], "retention"
            )

    def deletion_log(self):
        return list(self.log)

    def delete_account(self, user_id):
        self.delete_texts(user_id, None, "account_deleted")
        for sid in [s.id for s in self.submissions.values() if s.user_id == user_id]:
            self.submissions.pop(sid, None)
            self.results.pop(sid, None)
        self.profiles.pop(user_id, None)
        self.entitlements.pop(user_id, None)
        for k in [k for k, v in self.purchases.items() if v == user_id]:
            self.purchases.pop(k)

    def get_entitlement(self, user_id):
        self.ensure_user(user_id)
        return self.entitlements[user_id]

    def save_entitlement(self, ent):
        self.entitlements[ent.user_id] = ent

    def record_purchase(self, user_id, *, store, product_id, transaction_id, expires_at):
        key = (store, transaction_id)
        owner = self.purchases.get(key)
        if owner is not None and owner != user_id:
            return False  # a receipt can back only one account
        self.purchases[key] = user_id
        return True


def _history_row(s: Submission, r: dict[str, Any] | None, text_available: bool) -> dict[str, Any]:
    return {
        "id": str(s.id),
        "created_at": s.created_at.isoformat(),
        "status": s.status,
        "source": s.source,
        "language": s.language,
        "word_count": s.word_count,
        "score": r["score"] if r else None,
        "label": r["label"] if r else None,
        "text_available": text_available,
    }


class PostgresRepository:
    """Server-side Postgres access (Supabase). Requires psycopg."""

    def __init__(self, dsn: str, max_size: int = 10):
        from psycopg_pool import ConnectionPool

        # prepare_threshold=None: no server-side prepared statements, which connection
        # poolers such as Supabase's Supavisor do not support in transaction mode.
        self.pool = ConnectionPool(
            dsn,
            min_size=1,
            max_size=max_size,
            open=True,
            kwargs={"autocommit": True, "prepare_threshold": None},
        )

    def _q(self, sql: str, params: tuple = (), fetch: str | None = None):
        from psycopg.rows import dict_row

        with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, params)
            if fetch == "one":
                return cur.fetchone()
            if fetch == "all":
                return cur.fetchall()
            return cur.rowcount

    def ensure_user(self, user_id):
        # Rows are created by the auth trigger; this backfills users created before it.
        self._q("insert into public.profiles (id) values (%s) on conflict do nothing", (user_id,))
        self._q(
            "insert into public.entitlements (user_id) values (%s) on conflict do nothing",
            (user_id,),
        )

    def create_submission(self, user_id, *, source, language, word_count, raw_text):
        from psycopg.rows import dict_row

        with (
            self.pool.connection() as conn,
            conn.transaction(),
            conn.cursor(row_factory=dict_row) as cur,
        ):
            cur.execute(
                "insert into public.submissions (user_id, source, language, word_count) "
                "values (%s, %s, %s, %s) returning *",
                (user_id, source, language, word_count),
            )
            row = cur.fetchone()
            cur.execute(
                "insert into public.submission_texts (submission_id, user_id, raw_text) "
                "values (%s, %s, %s)",
                (row["id"], user_id, raw_text),
            )
        return _sub(row)

    def set_status(self, submission_id, status):
        self._q("update public.submissions set status = %s where id = %s", (status, submission_id))

    def get_submission(self, user_id, submission_id):
        row = self._q(
            "select * from public.submissions where id = %s and user_id = %s",
            (submission_id, user_id),
            "one",
        )
        return _sub(row) if row else None

    def get_raw_text(self, user_id, submission_id):
        row = self._q(
            "select raw_text from public.submission_texts where submission_id = %s "
            "and user_id = %s and expires_at > now()",
            (submission_id, user_id),
            "one",
        )
        return row["raw_text"] if row else None

    def save_result(self, sub, result):
        from psycopg.types.json import Jsonb

        with self.pool.connection() as conn, conn.transaction(), conn.cursor() as cur:
            e = result["engines"]
            cur.execute(
                "insert into public.results (submission_id, user_id, score, label, classifier_score, "
                "statistics_score, structure_score, weights, explanation, engine_version) "
                "values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict (submission_id) do nothing",
                (
                    sub.id,
                    sub.user_id,
                    result["score"],
                    result["label"],
                    e["classifier"],
                    e["statistics"],
                    e["structure"],
                    Jsonb(result["weights"]),
                    Jsonb(
                        {
                            "explanation": result["explanation"],
                            "signals": result["signals"],
                            "notes": result["notes"],
                            "language": result["language"],
                        }
                    ),
                    result["engine_version"],
                ),
            )
            for p in result["paragraphs"]:
                cur.execute(
                    "insert into public.paragraph_scores (submission_id, user_id, paragraph_index, score, label) "
                    "values (%s,%s,%s,%s,%s) on conflict do nothing",
                    (sub.id, sub.user_id, p["index"], p["score"], p["label"]),
                )
            cur.execute("update public.submissions set status = 'done' where id = %s", (sub.id,))

    def get_result(self, user_id, submission_id):
        r = self._q(
            "select * from public.results where submission_id = %s and user_id = %s",
            (submission_id, user_id),
            "one",
        )
        if not r:
            return None
        sub = self.get_submission(user_id, submission_id)
        paras = self._q(
            "select paragraph_index, score, label from public.paragraph_scores "
            "where submission_id = %s order by paragraph_index",
            (submission_id,),
            "all",
        )
        extra = r["explanation"]
        return {
            "score": float(r["score"]),
            "label": r["label"],
            "language": extra.get("language"),
            "word_count": sub.word_count if sub else None,
            "engines": {
                "classifier": _f(r["classifier_score"]),
                "statistics": _f(r["statistics_score"]),
                "structure": _f(r["structure_score"]),
            },
            "weights": r["weights"],
            "paragraphs": [
                {
                    "index": p["paragraph_index"],
                    "score": float(p["score"]),
                    "label": p["label"],
                    "word_count": None,
                }
                for p in paras
            ],
            "explanation": extra["explanation"],
            "signals": extra.get("signals", {}),
            "notes": extra.get("notes", []),
            "engine_version": r["engine_version"],
        }

    def history(self, user_id, limit=100):
        rows = self._q(
            "select s.*, r.score, r.label, (t.submission_id is not null) as text_available "
            "from public.submissions s left join public.results r on r.submission_id = s.id "
            "left join public.submission_texts t on t.submission_id = s.id "
            "where s.user_id = %s order by s.created_at desc limit %s",
            (user_id, limit),
            "all",
        )
        out = []
        for row in rows:
            r = (
                {"score": float(row["score"]), "label": row["label"]}
                if row["score"] is not None
                else None
            )
            out.append(_history_row(_sub(row), r, row["text_available"]))
        return out

    def delete_texts(self, user_id, submission_id, reason):
        row = self._q(
            "select public.delete_submission_texts(%s, %s, %s) as n",
            (user_id, submission_id, reason),
            "one",
        )
        return row["n"]

    def get_profile(self, user_id):
        self.ensure_user(user_id)
        return dict(
            self._q(
                "select locale, training_opt_out from public.profiles where id = %s",
                (user_id,),
                "one",
            )
        )

    def set_training_opt_out(self, user_id, opt_out):
        self._q(
            "update public.profiles set training_opt_out = %s, updated_at = now() where id = %s",
            (opt_out, user_id),
        )

    def add_training_features(self, row):
        from psycopg.types.json import Jsonb

        self._q(
            "insert into public.training_features (language, dialect, features, label, engine_version) "
            "values (%s, %s, %s, %s, %s)",
            (
                row["language"],
                row.get("dialect"),
                Jsonb(row["features"]),
                row.get("label"),
                row["engine_version"],
            ),
        )

    def training_export(self):
        rows = self._q(
            "select id, language, dialect, features, label, engine_version, created_at "
            "from public.training_features order by created_at",
            (),
            "all",
        )
        return [dict(r, id=str(r["id"]), created_at=r["created_at"].isoformat()) for r in rows]

    def purge_expired(self, now=None):
        return self._q("select public.purge_expired_texts() as n", (), "one")["n"]

    def deletion_log(self):
        rows = self._q(
            "select submission_id, reason, deleted_at from public.deletion_log order by id",
            (),
            "all",
        )
        return [
            {
                "submission_id": str(r["submission_id"]),
                "reason": r["reason"],
                "deleted_at": r["deleted_at"].isoformat(),
            }
            for r in rows
        ]

    def delete_account(self, user_id):
        self.delete_texts(user_id, None, "account_deleted")
        # Cascades to profiles, entitlements, purchases, submissions, results.
        self._q("delete from auth.users where id = %s", (user_id,))

    def get_entitlement(self, user_id):
        self.ensure_user(user_id)
        row = self._q("select * from public.entitlements where user_id = %s", (user_id,), "one")
        return Entitlement(**{k: row[k] for k in Entitlement.__dataclass_fields__})

    def save_entitlement(self, ent):
        self._q(
            "update public.entitlements set trials_used=%s, trial_started_at=%s, trial_ends_at=%s, "
            "subscription_status=%s, subscription_store=%s, subscription_expires_at=%s, updated_at=now() "
            "where user_id=%s",
            (
                ent.trials_used,
                ent.trial_started_at,
                ent.trial_ends_at,
                ent.subscription_status,
                ent.subscription_store,
                ent.subscription_expires_at,
                ent.user_id,
            ),
        )

    def record_purchase(self, user_id, *, store, product_id, transaction_id, expires_at):
        row = self._q(
            "insert into public.store_purchases (user_id, store, product_id, transaction_id, verified_at, expires_at) "
            "values (%s,%s,%s,%s,now(),%s) on conflict (store, transaction_id) do update "
            "set verified_at = now(), expires_at = excluded.expires_at "
            "where public.store_purchases.user_id = excluded.user_id returning user_id",
            (user_id, store, product_id, transaction_id, expires_at),
            "one",
        )
        return row is not None


def _f(v):
    return None if v is None else float(v)


def _sub(row: dict) -> Submission:
    return Submission(
        row["id"],
        row["user_id"],
        row["source"],
        row["language"],
        row["word_count"],
        row["status"],
        row["created_at"],
        row.get("raw_text_deleted_at"),
        row.get("layer", "personal"),
    )


_repo: Repository | None = None


# Supavisor pooler of the project's region (eu-central-1); public, not a secret.
DEFAULT_POOLER_HOST = "aws-0-eu-central-1.pooler.supabase.com"


def _split_dsn(dsn: str) -> tuple[str, str, str, str, str]:
    """Split a postgres URL into (scheme, credentials, host, port, rest) by hand.

    urllib cannot be used: a password with characters such as ``[`` makes it reject
    the URL. The credentials are returned untouched.
    """
    scheme, _, tail = dsn.partition("://")
    creds, _, after = tail.rpartition("@")
    hostport, slash, rest = after.partition("/")
    host, _, port = hostport.partition(":")
    return scheme, creds, host, port, slash + rest


def integration_dsn(environ: dict[str, str] | None = None) -> str:
    """Connection string set by the Supabase integration for Vercel, if present.

    The integration's POSTGRES_URL can point at the direct database host
    (``db.<ref>.supabase.co``), which only has an IPv6 address; Vercel functions have no
    IPv6, so the connection is moved to the Supavisor pooler (transaction mode, user
    ``postgres.<ref>``). Parameters libpq does not know (such as ``supa=``) are dropped.
    The value is never logged.
    """

    env = os.environ if environ is None else environ
    return normalize_dsn(env.get("POSTGRES_URL", ""), env)


def normalize_dsn(raw: str, environ: dict[str, str] | None = None) -> str:
    """Make a Supabase connection string usable from an IPv4-only host (see above)."""
    from urllib.parse import parse_qsl, quote, unquote, urlencode

    env = os.environ if environ is None else environ
    if not raw or "://" not in raw:
        return raw
    scheme, creds, host, port, rest = _split_dsn(raw)
    path, _, query_str = rest.partition("?")
    keep = {"sslmode", "connect_timeout", "application_name", "options", "target_session_attrs"}
    query = [(k, v) for k, v in parse_qsl(query_str) if k in keep]
    if host.startswith("db.") and host.endswith(".supabase.co"):
        ref = host.removeprefix("db.").removesuffix(".supabase.co")
        pooler = (
            env.get("POSTGRES_POOLER_HOST", "").split("://")[-1].split("/")[0].split(":")[0]
            or env.get("DETECTOR_DB_POOLER_HOST", "")
            or DEFAULT_POOLER_HOST
        )
        user, sep, password = creds.partition(":")
        if user == "postgres":
            user = f"postgres.{ref}"
        creds, host, port = f"{user}{sep}{password}", pooler, "6543"
    if not any(k == "sslmode" for k, _ in query):
        query.append(("sslmode", "require"))
    # Percent-encode user and password so libpq parses the URL whatever they contain.
    user, sep, password = creds.partition(":")
    creds = quote(unquote(user), safe="") + sep + quote(unquote(password), safe="")
    hostport = f"{host}:{port}" if port else host
    at = f"{creds}@" if creds else ""
    return f"{scheme}://{at}{hostport}{path}?{urlencode(query)}"


def get_repo() -> Repository:
    global _repo
    if _repo is None:
        from app.core.config import get_settings

        settings = get_settings()
        dsn = normalize_dsn(settings.database_url.get_secret_value()) or integration_dsn()
        _repo = PostgresRepository(dsn, settings.db_pool_max) if dsn else MemoryRepository()
    return _repo


def set_repo(repo: Repository | None) -> None:
    global _repo
    _repo = repo


__all__ = [
    "Entitlement",
    "MemoryRepository",
    "PostgresRepository",
    "Repository",
    "Submission",
    "get_repo",
    "json",
    "set_repo",
]
