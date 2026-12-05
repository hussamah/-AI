"""Server-side store purchase verification.

The client sends only identifiers (transaction id / purchase token). The server asks the
store itself, over authenticated TLS, whether the purchase is valid, and only then grants
the subscription. Credentials come from environment variables, never from the client.

* Apple (App Store and Mac App Store): App Store Server API, Get Transaction Info.
* Google Play: Android Publisher API, purchases.subscriptionsv2.get.
* Microsoft Store: Store collections API (b2b), queried with an Azure AD app token.

Store responses are trusted because the server fetched them directly from the store
with its own credentials; client-supplied receipts are never trusted on their own.
"""

from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

import httpx

from app.core.config import Settings


class VerificationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class VerifiedPurchase:
    store: str
    product_id: str
    transaction_id: str
    expires_at: datetime | None
    active: bool


class Verifier(Protocol):
    def verify(self, *, product_id: str, token: str, extra: dict) -> VerifiedPurchase: ...


def _b64json(segment: str) -> dict:
    pad = "=" * (-len(segment) % 4)
    return json.loads(base64.urlsafe_b64decode(segment + pad))


def _ms(ms: int | str | None) -> datetime | None:
    return datetime.fromtimestamp(int(ms) / 1000, UTC) if ms else None


class AppleVerifier:
    """App Store Server API. Same API for iOS and macOS apps."""

    def __init__(self, settings: Settings, store: str):
        self.s = settings
        self.store = store

    def _token(self) -> str:
        import jwt

        key = self.s.apple_private_key.get_secret_value()
        if not (key and self.s.apple_key_id and self.s.apple_issuer_id and self.s.apple_bundle_id):
            raise VerificationError("store_not_configured", "Apple verification is not configured.")
        now = int(time.time())
        payload = {
            "iss": self.s.apple_issuer_id,
            "iat": now,
            "exp": now + 600,
            "aud": "appstoreconnect-v1",
            "bid": self.s.apple_bundle_id,
        }
        return jwt.encode(payload, key, algorithm="ES256", headers={"kid": self.s.apple_key_id})

    def verify(self, *, product_id, token, extra):
        hosts = ["https://api.storekit.itunes.apple.com"]
        if self.s.store_sandbox:
            hosts = ["https://api.storekit-sandbox.itunes.apple.com"]
        headers = {"Authorization": f"Bearer {self._token()}"}
        for host in hosts:
            r = httpx.get(f"{host}/inApps/v1/transactions/{token}", headers=headers, timeout=20)
            if r.status_code == 200:
                info = _b64json(r.json()["signedTransactionInfo"].split(".")[1])
                if (
                    info.get("bundleId") != self.s.apple_bundle_id
                    or info.get("productId") != product_id
                ):
                    raise VerificationError(
                        "mismatch", "Purchase does not match this app or product."
                    )
                expires = _ms(info.get("expiresDate"))
                revoked = info.get("revocationDate") is not None
                active = not revoked and (expires is None or expires > datetime.now(UTC))
                return VerifiedPurchase(
                    self.store, product_id, info["originalTransactionId"], expires, active
                )
        raise VerificationError("invalid_purchase", "The store did not confirm this purchase.")


class GooglePlayVerifier:
    def __init__(self, settings: Settings):
        self.s = settings

    def _access_token(self) -> str:
        from google.auth.transport.requests import Request
        from google.oauth2 import service_account

        raw = self.s.google_play_service_account_json.get_secret_value()
        if not (raw and self.s.google_play_package_name):
            raise VerificationError(
                "store_not_configured", "Google Play verification is not configured."
            )
        creds = service_account.Credentials.from_service_account_info(
            json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"]
        )
        creds.refresh(Request())
        return creds.token

    def verify(self, *, product_id, token, extra):
        url = (
            "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"
            f"{self.s.google_play_package_name}/purchases/subscriptionsv2/tokens/{token}"
        )
        r = httpx.get(url, headers={"Authorization": f"Bearer {self._access_token()}"}, timeout=20)
        if r.status_code != 200:
            raise VerificationError("invalid_purchase", "The store did not confirm this purchase.")
        data = r.json()
        items = [i for i in data.get("lineItems", []) if i.get("productId") == product_id]
        if not items:
            raise VerificationError("mismatch", "Purchase does not match this product.")
        expires = datetime.fromisoformat(items[0]["expiryTime"].replace("Z", "+00:00"))
        active = data.get("subscriptionState") in {
            "SUBSCRIPTION_STATE_ACTIVE",
            "SUBSCRIPTION_STATE_IN_GRACE_PERIOD",
        } and expires > datetime.now(UTC)
        tx = data.get("latestOrderId") or token
        return VerifiedPurchase("google_play", product_id, tx, expires, active)


class MicrosoftStoreVerifier:
    def __init__(self, settings: Settings):
        self.s = settings

    def _access_token(self) -> str:
        secret = self.s.ms_client_secret.get_secret_value()
        if not (secret and self.s.ms_tenant_id and self.s.ms_client_id):
            raise VerificationError(
                "store_not_configured", "Microsoft Store verification is not configured."
            )
        r = httpx.post(
            f"https://login.microsoftonline.com/{self.s.ms_tenant_id}/oauth2/v2.0/token",
            data={
                "grant_type": "client_credentials",
                "client_id": self.s.ms_client_id,
                "client_secret": secret,
                "scope": "https://onestore.microsoft.com/.default",
            },
            timeout=20,
        )
        r.raise_for_status()
        return r.json()["access_token"]

    def verify(self, *, product_id, token, extra):
        user_store_id = extra.get("user_store_id")
        if not user_store_id:
            raise VerificationError(
                "missing_field", "user_store_id is required for Microsoft Store."
            )
        r = httpx.post(
            "https://collections.mp.microsoft.com/v6.0/collections/query",
            headers={"Authorization": f"Bearer {self._access_token()}"},
            json={
                "beneficiaries": [
                    {
                        "identityType": "b2b",
                        "identityValue": user_store_id,
                        "localTicketReference": token,
                    }
                ],
                "productSkuIds": [{"productId": product_id}],
                "productTypes": ["Durable", "UnmanagedConsumable"],
            },
            timeout=20,
        )
        if r.status_code != 200:
            raise VerificationError("invalid_purchase", "The store did not confirm this purchase.")
        items = [i for i in r.json().get("items", []) if i.get("productId") == product_id]
        if not items:
            raise VerificationError("invalid_purchase", "No matching purchase was found.")
        item = items[0]
        end = item.get("endDate")
        expires = datetime.fromisoformat(end.replace("Z", "+00:00")) if end else None
        active = item.get("status", "Active") == "Active" and (
            expires is None or expires > datetime.now(UTC)
        )
        return VerifiedPurchase(
            "microsoft_store", product_id, item.get("id", token), expires, active
        )


def verifier_for(store: str, settings: Settings) -> Verifier:
    if store in {"app_store", "mac_app_store"}:
        return AppleVerifier(settings, store)
    if store == "google_play":
        return GooglePlayVerifier(settings)
    if store == "microsoft_store":
        return MicrosoftStoreVerifier(settings)
    raise VerificationError("unknown_store", "Unknown store.")
