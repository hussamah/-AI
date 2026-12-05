import time
import uuid

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.db.repo import MemoryRepository, get_repo
from app.main import create_app

SECRET = "test-secret-not-real-0123456789abcdef"


def make_token(user_id: uuid.UUID, secret: str = SECRET, exp_offset: int = 3600) -> str:
    return jwt.encode(
        {"sub": str(user_id), "aud": "authenticated", "exp": int(time.time()) + exp_offset},
        secret,
        algorithm="HS256",
    )


@pytest.fixture
def settings():
    return Settings(_env_file=None, supabase_jwt_secret=SECRET, sync_max_words=200)


@pytest.fixture
def repo():
    return MemoryRepository()


@pytest.fixture
def client(settings, repo):
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_repo] = lambda: repo
    return TestClient(app)


@pytest.fixture
def user():
    return uuid.uuid4()


@pytest.fixture
def auth(user):
    return {"Authorization": f"Bearer {make_token(user)}"}
