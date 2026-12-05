"""Store purchase verification endpoint. Grants a subscription only after the store confirms it."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.auth import CurrentUser, current_user
from app.core.config import Settings, get_settings
from app.db.repo import Repository, get_repo
from app.services import entitlements, stores

router = APIRouter(prefix="/v1/purchases", tags=["purchases"])


class PurchaseIn(BaseModel):
    store: Literal["app_store", "google_play", "microsoft_store", "mac_app_store"]
    product_id: str = Field(min_length=1, max_length=200)
    token: str = Field(
        min_length=1, max_length=4000, description="Transaction id or purchase token"
    )
    user_store_id: str | None = Field(default=None, max_length=8000)


def get_verifier_factory():
    return stores.verifier_for


@router.post("/verify")
def verify(
    body: PurchaseIn,
    user: CurrentUser = Depends(current_user),
    repo: Repository = Depends(get_repo),
    settings: Settings = Depends(get_settings),
    factory=Depends(get_verifier_factory),
):
    if body.product_id not in settings.subscription_product_ids:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, {"code": "unknown_product"})
    try:
        verified = factory(body.store, settings).verify(
            product_id=body.product_id,
            token=body.token,
            extra={"user_store_id": body.user_store_id},
        )
    except stores.VerificationError as exc:
        code = (
            status.HTTP_503_SERVICE_UNAVAILABLE
            if exc.code == "store_not_configured"
            else status.HTTP_402_PAYMENT_REQUIRED
        )
        raise HTTPException(code, {"code": exc.code, "message": str(exc)}) from None
    if not repo.record_purchase(
        user.id,
        store=verified.store,
        product_id=verified.product_id,
        transaction_id=verified.transaction_id,
        expires_at=verified.expires_at,
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            {"code": "purchase_in_use", "message": "This purchase belongs to another account."},
        )
    ent = repo.get_entitlement(user.id)
    ent.subscription_status = "active" if verified.active else "expired"
    ent.subscription_store = verified.store
    ent.subscription_expires_at = verified.expires_at
    repo.save_entitlement(ent)
    return entitlements.view(ent, settings)
