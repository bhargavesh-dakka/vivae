"""Shared pytest fixtures for the Viva Reviewer test suite."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.api import main
from apps.api.auth import issue_token
from apps.api.main import app, get_settings
from apps.api.settings import Settings

# Fixed test credentials — never used in production.
TEST_EMAIL = "test@example.com"
TEST_PASSWORD = "test-password"
TEST_JWT_SECRET = "test-secret-that-is-at-least-32-characters-long"


@pytest.fixture()
def auth_settings(tmp_path: Path, monkeypatch) -> Settings:
    """Return a Settings object wired to a temp storage dir and test auth credentials.

    Uses FastAPI's dependency_overrides so that every Depends(get_settings) in the
    app — including _require_user — receives the patched settings.
    """
    settings = Settings(
        storage_path=str(tmp_path),
        auth_email=TEST_EMAIL,
        auth_password=TEST_PASSWORD,
        jwt_secret=TEST_JWT_SECRET,
    )
    # Override via the official FastAPI mechanism so Depends() picks it up.
    app.dependency_overrides[get_settings] = lambda: settings
    # Also patch the module attribute for tests that monkeypatch main.get_settings.
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    yield settings
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(auth_settings: Settings) -> dict[str, str]:
    """Return HTTP headers carrying a valid JWT for the test user."""
    token = issue_token(TEST_EMAIL, TEST_PASSWORD, auth_settings)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def auth_client(auth_headers: dict[str, str], auth_settings: Settings) -> TestClient:
    """Return a TestClient that automatically sends a valid bearer token."""

    class _AuthClient(TestClient):
        def request(self, method: str, url, **kwargs):  # type: ignore[override]
            existing = kwargs.pop("headers", None) or {}
            headers = dict(existing)
            headers.update(auth_headers)
            return super().request(method, url, headers=headers, **kwargs)

    return _AuthClient(app)
