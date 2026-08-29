from pathlib import Path

import httpx

from apps.api.settings import Settings


class STTConfigurationError(RuntimeError):
    """Raised when ElevenLabs STT settings are incomplete."""


class STTProviderError(RuntimeError):
    """Raised when ElevenLabs cannot transcribe audio."""


class ElevenLabsSTT:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        if not settings.elevenlabs_api_key:
            raise STTConfigurationError("ElevenLabs API key is required")
        self.settings = settings
        self.client = client

    async def transcribe(self, audio: bytes, filename: str, content_type: str | None) -> str:
        if not audio:
            raise ValueError("Audio must not be empty")

        headers = {"xi-api-key": self.settings.elevenlabs_api_key or ""}
        files = {
            "file": (
                Path(filename).name or "response.webm",
                audio,
                content_type or "audio/webm",
            )
        }
        data = {"model_id": self.settings.elevenlabs_stt_model_id}
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(timeout=60.0)
        try:
            response = await client.post(
                "https://api.elevenlabs.io/v1/speech-to-text",
                headers=headers,
                files=files,
                data=data,
            )
            if response.is_error:
                detail = _error_detail(response)
                raise STTProviderError(detail or f"ElevenLabs STT request failed with status {response.status_code}")
            transcript = response.json().get("text", "").strip()
            if not transcript:
                raise STTProviderError("ElevenLabs returned an empty transcript")
            return transcript
        except httpx.HTTPError as exc:
            raise STTProviderError("ElevenLabs STT request failed") from exc
        finally:
            if owns_client:
                await client.aclose()


def _error_detail(response: httpx.Response) -> str:
    try:
        detail = response.json().get("detail", {})
        if isinstance(detail, dict) and detail.get("message"):
            return str(detail["message"])
    except ValueError:
        pass
    return ""
