"""Tests use a temporary SQLite file, or TEST_DATABASE_URL (a disposable database: it is wiped)."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import date
from pathlib import Path

_tmp = tempfile.mkdtemp()
os.environ.update({
    "APP_ENV": "test",
    "DATABASE_URL": os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_tmp}/test.db",
    "JWT_SECRET": "test-only-secret-" + "x" * 32,
    "CORS_ORIGINS": "http://frontend.test",
    "CHAT_RATE_LIMIT_PER_MINUTE": "1000",
    "PUBLIC_RATE_LIMIT_PER_MINUTE": "1000",
    "LOGIN_RATE_LIMIT_PER_MINUTE": "1000",
})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.rate_limit import limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.connection import get_engine, get_session_factory  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Admin, AdminRole, Institute  # noqa: E402
from app.services import chatbot_service  # noqa: E402
from scripts.import_data import import_data  # noqa: E402

TODAY = date(2026, 12, 24)
DATA = json.loads((Path(__file__).parents[1] / "data/institutes/syncx.json").read_text(encoding="utf-8"))
PASSWORD = "correct-horse-battery"
OTHER = {
    "institute": {"name": "Other Academy", "slug": "other-academy", "phone": "+92 300 9999999",
                  "address": "Lahore", "email": "hello@other.example"},
    "courses": [{"code": "ART-1", "name": "Calligraphy", "group_name": "Arts", "fee_monthly": 1234,
                 "duration": "1 month", "duration_months": 1, "aliases": ["calligraphy"], "batches": []}],
    "faqs": [{"external_key": "f1", "question": "Is there a canteen?", "answer": "Yes, Other Academy has a canteen."}],
}


@pytest.fixture(autouse=True)
def database(monkeypatch):
    engine = get_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limiter.reset()
    monkeypatch.setattr(chatbot_service, "current_date", lambda: TODAY)
    with get_session_factory()() as db:
        import_data(db, DATA, today=TODAY)
        import_data(db, OTHER, today=TODAY)
        for slug, email, role in [("demo-coaching", "admin@syncx.example", AdminRole.ADMIN),
                                  ("demo-coaching", "viewer@syncx.example", AdminRole.VIEWER),
                                  ("other-academy", "admin@other.example", AdminRole.ADMIN)]:
            institute = db.query(Institute).filter_by(slug=slug).one()
            db.add(Admin(institute_id=institute.id, name="Test", email=email, role=role,
                         hashed_password=hash_password(PASSWORD)))
        db.commit()
    yield


@pytest.fixture
def db():
    with get_session_factory()() as session:
        yield session


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def _login(client: TestClient, email: str) -> dict[str, str]:
    response = client.post("/api/v1/admin/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


@pytest.fixture
def admin(client):
    return _login(client, "admin@syncx.example")


@pytest.fixture
def viewer(client):
    return _login(client, "viewer@syncx.example")


@pytest.fixture
def other_admin(client):
    return _login(client, "admin@other.example")


@pytest.fixture
def ask(client):
    def _ask(message: str, session_id: str | None = None, slug: str = "demo-coaching") -> dict:
        response = client.post("/api/v1/chat", json={"institute_slug": slug, "session_id": session_id,
                                                     "message": message})
        assert response.status_code == 200, response.text
        return response.json()
    return _ask
