"""Supabase JWT verification.

Supports Supabase's asymmetric signing keys (JWKS) and the legacy shared secret.
Only the user id (sub) is used; tokens and claims are never logged.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    id: UUID


@lru_cache(maxsize=4)
def _jwks_client(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, cache_keys=True)


def decode_token(token: str, settings: Settings) -> dict:
    secret = settings.supabase_jwt_secret.get_secret_value()
    opts = {"require": ["exp", "sub"]}
    if secret:
        return jwt.decode(
            token, secret, algorithms=["HS256"], audience="authenticated", options=opts
        )
    if not settings.supabase_url:
        raise jwt.InvalidTokenError("auth not configured")
    client = _jwks_client(f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json")
    key = client.get_signing_key_from_jwt(token).key
    return jwt.decode(
        token, key, algorithms=["RS256", "ES256"], audience="authenticated", options=opts
    )


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign-in required.")
    try:
        claims = decode_token(creds.credentials, settings)
        return CurrentUser(id=UUID(claims["sub"]))
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired session.") from None
