from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import httpx
import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from apps.api.settings import Settings
from ingestion.github.repository import import_repository
from knowledge.project_model.context import KnowledgeContextRequest, build_knowledge_context
from voice.stt.elevenlabs import ElevenLabsSTT, STTProviderError
from voice.tts.elevenlabs import ElevenLabsTTS, TTSProviderError


def test_health_endpoint() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_elevenlabs_synthesizes_audio_without_exposing_key() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=b"audio")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = Settings(elevenlabs_api_key="test-key", elevenlabs_voice_id="voice-id")
    audio = await ElevenLabsTTS(settings, client).synthesize("Hello")
    await client.aclose()

    assert audio == b"audio"
    assert requests[0].headers["xi-api-key"] == "test-key"
    assert requests[0].url.path == "/v1/text-to-speech/voice-id"


@pytest.mark.asyncio
async def test_elevenlabs_surfaces_provider_error_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            402,
            json={"detail": {"message": "paid plan required for this voice"}},
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = Settings(elevenlabs_api_key="test-key", elevenlabs_voice_id="voice-id")
    with pytest.raises(TTSProviderError, match="paid plan required"):
        await ElevenLabsTTS(settings, client).synthesize("Hello")
    await client.aclose()


@pytest.mark.asyncio
async def test_elevenlabs_stt_surfaces_provider_error_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={"detail": {"message": "speech_to_text permission required"}},
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = Settings(elevenlabs_api_key="test-key")
    with pytest.raises(STTProviderError, match="speech_to_text permission"):
        await ElevenLabsSTT(settings, client).transcribe(b"audio", "answer.mp3", "audio/mpeg")
    await client.aclose()


def test_elevenlabs_requires_configuration() -> None:
    settings = Settings(elevenlabs_api_key=None, elevenlabs_voice_id=None)
    with pytest.raises(RuntimeError, match="API key and voice ID"):
        ElevenLabsTTS(settings)


def test_batch_upload_accepts_multiple_documents(auth_client) -> None:
    response = auth_client.post(
        "/documents/batch",
        files=[
            ("files", ("report.md", b"# Report", "text/markdown")),
            ("files", ("resume.txt", b"Candidate", "text/plain")),
        ],
    )

    assert response.status_code == 201
    assert [item["filename"] for item in response.json()["documents"]] == ["report.md", "resume.txt"]


@pytest.mark.asyncio
async def test_github_archive_becomes_markdown(tmp_path: Path) -> None:
    archive = BytesIO()
    with ZipFile(archive, "w") as zip_file:
        zip_file.writestr("demo-main/README.md", "# Demo")
        zip_file.writestr("demo-main/main.py", "print('hello')")

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=archive.getvalue())

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    document = await import_repository(
        "https://github.com/demo/demo",
        tmp_path,
        max_files=10,
        max_download_bytes=1024 * 1024,
        timeout_seconds=5,
        client=client,
    )
    await client.aclose()

    markdown = Path(document.markdown_path).read_text(encoding="utf-8")
    assert document.source_type == "github"
    assert "## README.md" in markdown
    assert "## main.py" in markdown


def test_project_markdown_becomes_model_context() -> None:
    result = build_knowledge_context(
        KnowledgeContextRequest(
            project_name="Demo Project",
            markdown="# Architecture\n\n- Uses PostgreSQL\n- TODO: validate scale\n",
        )
    )

    assert result.project.name == "Demo Project"
    assert result.project.claims[0].statement == "Uses PostgreSQL"
    assert "Architecture" in result.model_context
    assert "TODO: validate scale" in result.uncertainties[0]


def test_repository_title_is_preferred_over_source_code() -> None:
    result = build_knowledge_context(
        KnowledgeContextRequest(
            project_name="Sugar Monitoring App",
            markdown="# GitHub Repository\n\n## README.md\n\n```text\n# Sugar-Monitoring-App\n```",
        )
    )

    assert result.project.summary == "Sugar-Monitoring-App"
