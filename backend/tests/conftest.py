from secrets import token_hex
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def sessions(tmp_path, monkeypatch):
    # The application reads configuration at import time. Never open the
    # developer's configured database or use provider credentials in tests.
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("SQL_URL", "sqlite://")
    monkeypatch.setenv("SECRET_KEY", token_hex(32))
    monkeypatch.setenv("NVIDIA_API_KEY", "unused-in-tests")
    monkeypatch.setenv("BREVO_API_KEY", "unused-in-tests")

    import app
    from src.AI import generate_tableAI
    from src.auth import otp
    from src.database import Base

    monkeypatch.setattr(generate_tableAI, "nvidia_client", Mock(spec=[]))
    monkeypatch.setattr(app, "send_otp_email", Mock())
    monkeypatch.setattr(otp, "redis_client", AsyncMock())

    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    try:
        yield sessionmaker(bind=engine)
    finally:
        engine.dispose()


@pytest.fixture
def client(sessions, monkeypatch):
    import app

    def test_db():
        with sessions() as session:
            yield session

    monkeypatch.setitem(app.app.dependency_overrides, app.get_db, test_db)
    with TestClient(app.app) as test_client:
        yield test_client


@pytest.fixture
def account():
    return {
        "username": "student",
        "email": "student@example.com",
        "password": "example-only",
    }


@pytest.fixture
def student(client, account):
    user = client.post("/users", json=account)
    assert user.status_code == 200
    login = client.post("/login", data=account)
    assert login.status_code == 200
    client.headers["Authorization"] = "Bearer " + login.json()["access_token"]
    return user.json()["id"]


@pytest.fixture
def subject():
    return {"subject_name": "Math", "exam_date": "2099-05-01", "difficulty": "medium"}
