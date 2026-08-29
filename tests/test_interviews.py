from uuid import UUID

from fastapi.testclient import TestClient

from apps.api import main
from apps.api.main import app


def test_interview_state_persists_and_resumes(auth_client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(
        main,
        "ask_next_question",
        lambda context, transcript, configured, **kwargs: (
            "fake",
            {"messages": [type("Message", (), {"content": "Explain the data model."})()]},
        ),
    )

    created = auth_client.post(
        "/interviews",
        json={"project_name": "Demo", "model_context": "Uses PostgreSQL."},
    )
    assert created.status_code == 201
    interview_id = UUID(created.json()["id"])

    question = auth_client.post(f"/interviews/{interview_id}/next")
    assert question.status_code == 200
    assert question.json()["provider"] == "fake"

    response = auth_client.post(
        f"/interviews/{interview_id}/responses",
        json={"content": "I used a profile table and glucose log rows."},
    )
    assert response.status_code == 200
    resumed = auth_client.get(f"/interviews/{interview_id}")
    assert resumed.status_code == 200
    assert [turn["role"] for turn in resumed.json()["transcript"]] == ["interviewer", "candidate"]
