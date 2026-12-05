from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready() -> JSONResponse:
    """Reports whether the database answers. Gives no connection details or error text."""
    from app.db.repo import PostgresRepository, get_repo

    try:
        repo = get_repo()
        if not isinstance(repo, PostgresRepository):
            return JSONResponse({"status": "ok", "database": "memory"})
        repo._q("select 1", fetch="one")
        return JSONResponse({"status": "ok", "database": "postgres"})
    except Exception as exc:  # only the error class is reported, never its message
        return JSONResponse(
            {
                "status": "error",
                "database": "unreachable",
                "error": type(exc).__name__,
                "cause": _connect_error(),
                "target": _target(),
            },
            status_code=503,
        )


def _connect_error() -> str:
    """Why a direct connection fails: the error class and SQLSTATE only, no message text."""
    from app.core.config import get_settings
    from app.db.repo import integration_dsn, normalize_dsn

    dsn = integration_dsn() or normalize_dsn(get_settings().database_url.get_secret_value())
    try:
        import psycopg

        with psycopg.connect(dsn, connect_timeout=10, prepare_threshold=None):
            return "direct connection works"
    except Exception as exc:
        state = getattr(exc, "sqlstate", None) or ""
        kind = type(exc).__name__
        # libpq reports a few well-known causes in fixed words; name them without echoing text.
        text = str(exc).lower()
        hints = [
            h
            for h in (
                "password authentication failed",
                "tenant or user not found",
                "timeout",
                "could not translate host name",
                "ssl",
                "connection refused",
                "network is unreachable",
                "too many",
            )
            if h in text
        ]
        return " ".join(filter(None, [kind, state, ",".join(hints)]))


def _target() -> str:
    """Host and port the server connects to (no user name or password)."""
    from app.core.config import get_settings
    from app.db.repo import _split_dsn, integration_dsn, normalize_dsn

    integration = integration_dsn()
    explicit = normalize_dsn(get_settings().database_url.get_secret_value())
    _, _, host, port, _ = _split_dsn(integration or explicit)
    source = "POSTGRES_URL" if integration else "DETECTOR_DATABASE_URL"
    return f"{source} {host}:{port}"
