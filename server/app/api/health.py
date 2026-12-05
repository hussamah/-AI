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
            {"status": "error", "database": "unreachable", "error": type(exc).__name__},
            status_code=503,
        )
