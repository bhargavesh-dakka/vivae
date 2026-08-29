from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.main import app
from apps.api.settings import Settings


def test_login_issues_and_validates_token(tmp_path: Path, monkeypatch) -> None:
    settings = Settings(storage_path=str(tmp_path), auth_email="examiner@example.com", auth_password="secret", jwt_secret="test-secret-with-at-least-32-bytes-long")
    from apps.api.main import get_settings
    app.dependency_overrides[get_settings] = lambda: settings
    client = TestClient(app)

    login = client.post("/auth/login", json={"email": "examiner@example.com", "password": "secret"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).json() == {"email": "examiner@example.com"}
    app.dependency_overrides.clear()


def test_login_rejects_invalid_credentials(tmp_path: Path, monkeypatch) -> None:
    settings = Settings(storage_path=str(tmp_path), auth_email="examiner@example.com", auth_password="secret", jwt_secret="test-secret-with-at-least-32-bytes-long")
    from apps.api.main import get_settings
    app.dependency_overrides[get_settings] = lambda: settings
    response = TestClient(app).post("/auth/login", json={"email": "wrong@example.com", "password": "secret"})
    assert response.status_code == 401
    app.dependency_overrides.clear()
