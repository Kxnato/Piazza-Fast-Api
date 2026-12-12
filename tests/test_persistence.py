"""Persistence test: data survives reopening the app against the same DB file."""

import os
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import app.core.database as db_module
from app.core.database import Base, get_db
from app.main import app
from app.models import comment, post, reaction, user  # noqa: F401


def test_data_persists_across_app_reopen(tmp_path):
    db_path = tmp_path / "persist.db"
    db_url = f"sqlite:///{db_path}"

    # Configure module globals to point at this file DB.
    db_module.engine = create_engine(db_url, connect_args={"check_same_thread": False})

    @event.listens_for(db_module.engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    db_module.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_module.engine)
    Base.metadata.create_all(bind=db_module.engine)

    def override_get_db():
        db = db_module.SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # First "run": create data
    with TestClient(app) as c1:
        r = c1.post("/auth/register", json={"email": "persist@example.com", "password": "password123"})
        assert r.status_code == 201
        r = c1.post("/auth/login", json={"email": "persist@example.com", "password": "password123"})
        assert r.status_code == 200
        token = r.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}
        r = c1.post(
            "/posts",
            json={
                "title": "Persisted",
                "body": "Still here",
                "topics": ["Tech"],
                "expires_at": "2099-01-01T00:00:00Z",
            },
            headers=h,
        )
        assert r.status_code == 201
        post_id = r.json()["id"]

    # Simulate app restart: dispose engine/session and reopen against same file
    db_module.engine.dispose()
    db_module.engine = create_engine(db_url, connect_args={"check_same_thread": False})

    @event.listens_for(db_module.engine, "connect")
    def set_sqlite_pragma_again(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    db_module.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_module.engine)

    def override_get_db2():
        db = db_module.SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db2

    # Second "run": data should still be there
    with TestClient(app) as c2:
        # login still works (user persisted)
        r = c2.post("/auth/login", json={"email": "persist@example.com", "password": "password123"})
        assert r.status_code == 200
        token = r.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}
        r = c2.get(f"/posts/{post_id}", headers=h)
        assert r.status_code == 200
        body = r.json()
        assert body["title"] == "Persisted"
        assert body["body"] == "Still here"

    app.dependency_overrides.clear()
