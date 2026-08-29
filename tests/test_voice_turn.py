from uuid import UUID

from fastapi.testclient import TestClient

from apps.api import main
from apps.api.main import app


def test_voice_turn_transcribes_interviews_and_synthesizes_question(
    auth_client: TestClient, monkeypatch
) -> None:
    class FakeSTT:
        def __init__(self, configured):
            pass

        async def transcribe(self, audio, filename, content_type):
            return "I implemented glucose logging with local state."

    class FakeTTS:
        def __init__(self, configured):
            pass

        async def synthesize(self, text):
            assert text == "How does glucose logging work?"
            return b"mp3-audio"

    monkeypatch.setattr(main, "ElevenLabsSTT", FakeSTT)
    monkeypatch.setattr(main, "ElevenLabsTTS", FakeTTS)
    monkeypatch.setattr(
        main,
        "ask_next_question",
        lambda context, transcript, configured, **kwargs: (
            "fake",
            {"messages": [type("Message", (), {"content": '{"question":"How does glucose logging work?"}'})()]},
        ),
    )

    created = auth_client.post(
        "/interviews",
        json={"project_name": "Sugar Monitoring App", "model_context": "Uses glucose logs."},
    )
    assert created.status_code == 201
    interview_id = UUID(created.json()["id"])

    response = auth_client.post(
        f"/interviews/{interview_id}/voice-turn",
        files={"audio": ("answer.webm", b"fake-audio", "audio/webm")},
    )

    assert response.status_code == 200
    assert response.json()["transcript"] == "I implemented glucose logging with local state."
    assert response.json()["question"] == "How does glucose logging work?"
    assert response.json()["audio_base64"]
    assert [turn["role"] for turn in auth_client.get(f"/interviews/{interview_id}").json()["transcript"]] == [
        "candidate",
        "interviewer",
    ]
