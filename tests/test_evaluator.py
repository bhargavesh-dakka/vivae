from uuid import UUID

from fastapi.testclient import TestClient

from apps.api import main
from apps.api.main import app


def test_interview_can_be_evaluated_and_completed(auth_client: TestClient, monkeypatch) -> None:
    # Return a valid EvaluationResult JSON so the parser can validate it.
    fake_eval_json = (
        '{"overall_score": 8.0, "summary": "Good performance.", "competencies": [], '
        '"strengths": [], "weaknesses": [], "reasoning": "Solid answers."}'
    )
    monkeypatch.setattr(
        main,
        "evaluate_interview",
        lambda context, transcript, configured, **kwargs: (
            "fake",
            {"messages": [type("Message", (), {"content": fake_eval_json})()]},
        ),
    )

    created = auth_client.post(
        "/interviews",
        json={"project_name": "Demo", "model_context": "Uses PostgreSQL."},
    )
    assert created.status_code == 201
    interview_id = UUID(created.json()["id"])

    auth_client.post(
        f"/interviews/{interview_id}/responses",
        json={"content": "I designed the database."},
    )

    response = auth_client.post(f"/interviews/{interview_id}/evaluate")

    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "fake"
    # v0.2: structured evaluation instead of raw result
    assert body["evaluation"]["overall_score"] == 8.0
    assert body["evaluation"]["summary"] == "Good performance."
    assert auth_client.get(f"/interviews/{interview_id}").json()["status"] == "completed"


def test_empty_interview_cannot_be_evaluated(auth_client: TestClient, monkeypatch) -> None:
    created = auth_client.post(
        "/interviews",
        json={"project_name": "Demo", "model_context": "Context"},
    )
    assert created.status_code == 201
    response = auth_client.post(f"/interviews/{created.json()['id']}/evaluate")
    assert response.status_code == 422
