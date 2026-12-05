"""Account endpoints: profile, training opt-out, entitlement, trials, account deletion."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.auth import CurrentUser, current_user
from app.core.config import Settings, get_settings
from app.db.repo import Repository, get_repo
from app.services import entitlements

router = APIRouter(prefix="/v1/me", tags=["account"])


class OptOut(BaseModel):
    opt_out: bool


@router.get("")
def me(
    user: CurrentUser = Depends(current_user),
    repo: Repository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
):
    return {
        "id": str(user.id),
        "profile": repo.get_profile(user.id),
        "entitlement": entitlements.view(repo.get_entitlement(user.id), settings),
    }


@router.put("/training-opt-out")
def training_opt_out(
    body: OptOut, user: CurrentUser = Depends(current_user), repo: Repository = Depends(get_repo)
):
    repo.set_training_opt_out(user.id, body.opt_out)
    return repo.get_profile(user.id)


@router.get("/entitlement")
def entitlement(
    user: CurrentUser = Depends(current_user),
    repo: Repository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
):
    return entitlements.view(repo.get_entitlement(user.id), settings)


@router.post("/trials")
def start_trial(
    user: CurrentUser = Depends(current_user),
    repo: Repository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
):
    try:
        ent = entitlements.start_trial(repo, user.id, settings)
    except entitlements.EntitlementError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT, {"code": exc.code, "message": str(exc)}
        ) from None
    return entitlements.view(ent, settings)


@router.delete("", status_code=status.HTTP_200_OK)
def delete_account(user: CurrentUser = Depends(current_user), repo: Repository = Depends(get_repo)):
    repo.delete_account(user.id)
    return {"deleted": True}
