"""Shared pytest fixtures for the API test suite."""

import os

# Must be set before importing the app, because settings and the engine are
# created at import time.
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_piazza.db")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-not-for-production")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import app.core.database as db_module  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import comment, post, reaction, user  # noqa: F401,E402


@pytest.fixture()
def db_path(tmp_path):
    return tmp_path / "test.db"


@pytest.fixture()
def db_session_factory(db_path):
    """Create an isolated SQLite database for a test."""
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield TestingSessionLocal, engine, db_path
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session_factory):
    """A TestClient backed by an isolated per-test database."""
    TestingSessionLocal, engine, _ = db_session_factory

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    # Patch globals so app lifespan/init_db uses the isolated DB too.
    old_engine = db_module.engine
    old_session = db_module.SessionLocal
    db_module.engine = engine
    db_module.SessionLocal = TestingSessionLocal

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

    db_module.engine = old_engine
    db_module.SessionLocal = old_session


@pytest.fixture()
def db(db_session_factory):
    """Direct database session for unit tests."""
    TestingSessionLocal, _, _ = db_session_factory
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def make_user(client, email: str, password: str = "password123"):
    r = client.post("/auth/register", json={"email": email, "password": password})
    assert r.status_code == 201, r.text
    return r.json()


def login_user(client, email: str, password: str = "password123"):
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def auth_header_for(client, email: str, password: str = "password123"):
    make_user(client, email, password)
    return login_user(client, email, password)


def register_and_login(client, email: str, password: str = "password123"):
    make_user(client, email, password)
    return login_user(client, email, password)
