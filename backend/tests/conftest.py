from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import get_current_user
from app.config import Settings
from app.main import create_app
from app.models import User
from app.repository import MemoryRepository


@pytest.fixture
def app(tmp_path: Path):
    settings = Settings(app_env="test", local_storage_dir=str(tmp_path), demo_auth_enabled=True)
    application = create_app(MemoryRepository(), settings)
    user = User(id=uuid4(), email="test@example.com")
    application.dependency_overrides[get_current_user] = lambda: user
    application.state.test_user = user
    return application


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client

