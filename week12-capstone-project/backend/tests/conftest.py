"""Pytest fixtures providing isolated test database, upload folder, and FastAPI TestClient."""

from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from main import create_app  # noqa: E402
from models.base import Base, get_db  # noqa: E402
from utils.cache import cache_manager  # noqa: E402
from utils.config import get_settings  # noqa: E402
from utils.rate_limiter import rate_limiter  # noqa: E402


@pytest.fixture()
def test_env(tmp_path, monkeypatch):
    """Configure isolated SQLite database and upload directory per test."""
    db_file = tmp_path / "test_taskflow.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("REDIS_URL", "")
    monkeypatch.setenv("CELERY_BROKER_URL", "")
    get_settings.cache_clear()
    cache_manager.clear()
    rate_limiter.reset()

    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    import models.notification  # noqa: F401
    import models.project  # noqa: F401
    import models.task  # noqa: F401
    import models.user  # noqa: F401

    Base.metadata.create_all(bind=engine)

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal


@pytest.fixture()
def client(test_env):
    test_client, _ = test_env
    return test_client


@pytest.fixture()
def auth_headers(client):
    """Register and return Bearer headers for a primary test user."""
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "lead@taskflow.dev",
            "username": "leaddev",
            "full_name": "Lead Developer",
            "password": "StrongPassword123!",
        },
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def teammate_headers(client):
    """Register and return Bearer headers for a second team member."""
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "teammate@taskflow.dev",
            "username": "teammate",
            "full_name": "Team Member",
            "password": "StrongPassword123!",
        },
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

