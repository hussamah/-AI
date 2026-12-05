"""Scan endpoints: submit text or file, job status, result, report export, text deletion."""

from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from pydantic import BaseModel, Field

from app.core.auth import CurrentUser, current_user
from app.core.config import Settings, get_settings
from app.db.repo import Repository, get_repo
from app.engine.extract import InputRejected, check_text, extract
from app.report import render
from app.services import entitlements, scans

router = APIRouter(prefix="/v1", tags=["scans"])


class TextIn(BaseModel):
    text: str = Field(min_length=1, max_length=400_000)


def _reject(exc: InputRejected) -> HTTPException:
    code = (
        status.HTTP_413_CONTENT_TOO_LARGE
        if exc.code in {"file_too_large", "too_many_words"}
        else status.HTTP_422_UNPROCESSABLE_CONTENT
    )
    return HTTPException(code, {"code": exc.code, "message": str(exc)})


def _require_entitlement(repo: Repository, user: CurrentUser) -> None:
    repo.ensure_user(user.id)
    if not entitlements.can_scan(repo.get_entitlement(user.id)):
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            {"code": "no_entitlement", "message": "Start a trial or subscribe to scan."},
        )


def _submit(extracted, user, repo, settings, background: BackgroundTasks, response: Response):
    sub = scans.create(repo, user.id, extracted)
    if extracted.word_count <= settings.sync_max_words:
        result = scans.run(repo, sub, settings, extracted.metadata_signals)
        if result is None:
            raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, {"code": "analysis_failed"})
        response.status_code = status.HTTP_201_CREATED
        return {"id": str(sub.id), "status": "done", "result": result}
    background.add_task(scans.run, repo, sub, settings, extracted.metadata_signals)
    response.status_code = status.HTTP_202_ACCEPTED
    return {"id": str(sub.id), "status": "queued", "result": None}


@router.post("/scans")
def submit_text(
    body: TextIn,
    background: BackgroundTasks,
    response: Response,
    user: CurrentUser = Depends(current_user),
    repo: Repository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
):
    _require_entitlement(repo, user)
    try:
        extracted = check_text(body.text, source="paste", max_words=settings.max_words)
    except InputRejected as exc:
        raise _reject(exc) from None
    return _submit(extracted, user, repo, settings, background, response)


@router.post("/scans/file")
async def submit_file(
    file: Annotated[UploadFile, File()],
    background: BackgroundTasks,
    response: Response,
    user: CurrentUser = Depends(current_user),
    repo: Repository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
):
    _require_entitlement(repo, user)
    data = await file.read(settings.max_file_bytes + 1)
    try:
        extracted = extract(
            data,
            file.filename or "",
            max_bytes=settings.max_file_bytes,
            max_words=settings.max_words,
        )
    except InputRejected as exc:
        raise _reject(exc) from None
    return _submit(extracted, user, repo, settings, background, response)


def _owned(repo: Repository, user: CurrentUser, scan_id: UUID):
    sub = repo.get_submission(user.id, scan_id)
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, {"code": "not_found"})
    return sub


@router.get("/scans")
def history(
    limit: int = Query(100, ge=1, le=500),
    user: CurrentUser = Depends(current_user),
    repo: Repository = Depends(get_repo),
):
    """Scores, dates and labels only. Never returns text."""
    return {"items": repo.history(user.id, limit)}


@router.get("/scans/{scan_id}")
def job_status(
    scan_id: UUID, user: CurrentUser = Depends(current_user), repo: Repository = Depends(get_repo)
):
    sub = _owned(repo, user, scan_id)
    return {
        "id": str(sub.id),
        "status": sub.status,
        "word_count": sub.word_count,
        "created_at": sub.created_at.isoformat(),
        "text_available": repo.get_raw_text(user.id, scan_id) is not None,
    }


@router.get("/scans/{scan_id}/result")
def get_result(
    scan_id: UUID, user: CurrentUser = Depends(current_user), repo: Repository = Depends(get_repo)
):
    sub = _owned(repo, user, scan_id)
    result = repo.get_result(user.id, scan_id)
    if result is None:
        raise HTTPException(status.HTTP_409_CONFLICT, {"code": "not_ready", "status": sub.status})
    return result


@router.get("/scans/{scan_id}/report")
def export_report(
    scan_id: UUID,
    format: Literal["pdf", "docx"] = "pdf",
    lang: Literal["ar", "en"] = "ar",
    user: CurrentUser = Depends(current_user),
    repo: Repository = Depends(get_repo),
):
    _owned(repo, user, scan_id)
    result = repo.get_result(user.id, scan_id)
    if result is None:
        raise HTTPException(status.HTTP_409_CONFLICT, {"code": "not_ready"})
    text = repo.get_raw_text(user.id, scan_id)
    if format == "pdf":
        body, media = render.pdf(result, text, lang), "application/pdf"
    else:
        body = render.docx(result, text, lang)
        media = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return Response(
        body,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="detector-report-{scan_id}.{format}"'
        },
    )


@router.delete("/scans/{scan_id}/text", status_code=status.HTTP_200_OK)
def delete_text(
    scan_id: UUID, user: CurrentUser = Depends(current_user), repo: Repository = Depends(get_repo)
):
    _owned(repo, user, scan_id)
    return {"deleted": repo.delete_texts(user.id, scan_id, "user_request")}


@router.delete("/scans/text", status_code=status.HTTP_200_OK)
def delete_all_texts(
    user: CurrentUser = Depends(current_user), repo: Repository = Depends(get_repo)
):
    return {"deleted": repo.delete_texts(user.id, None, "user_request")}
