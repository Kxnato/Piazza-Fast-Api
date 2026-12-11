"""Shared pytest fixtures for the API test suite."""

import os

# Must be set before importing the app, because settings and the engine are
# created at import time.
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_piazza.db")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-not-for-production")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    """A TestClient that runs the app's lifespan (creates tables)."""
    with TestClient(app) as test_client:
        yield test_client
