import httpx

from apps.api.settings import Settings


class TTSConfigurationError(RuntimeError):
    """Raised when ElevenLabs settings are incomplete."""


class TTSProviderError(RuntimeError):
    """Raised when ElevenLabs cannot synthesize audio."""


class ElevenLabsTTS:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        if not settings.elevenlabs_api_key or not settings.elevenlabs_voice_id:
            raise TTSConfigurationError("ElevenLabs API key and voice ID are required")
        self.settings = settings
        self.client = client

    async def synthesize(self, text: str) -> bytes:
        if not text.strip():
            raise ValueError("Text must not be empty")

        url = (
            "https://api.elevenlabs.io/v1/text-to-speech/"
            f"{self.settings.elevenlabs_voice_id}"
        )
        headers = {
            "xi-api-key": self.settings.elevenlabs_api_key or "",
            "accept": "audio/mpeg",
            "content-type": "application/json",
        }
        payload = {
            "text": text,
            "model_id": self.settings.elevenlabs_model_id,
        }
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(timeout=30.0)
        try:
            response = await client.post(url, headers=headers, json=payload)
            if response.is_error:
                detail = _error_detail(response)
                raise TTSProviderError(detail or f"ElevenLabs request failed with status {response.status_code}")
            return response.content
        except httpx.HTTPError as exc:
            raise TTSProviderError("ElevenLabs request failed") from exc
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
