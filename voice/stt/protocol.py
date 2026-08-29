from typing import Protocol


class STTProvider(Protocol):
    async def transcribe(self, audio: bytes, filename: str, content_type: str | None) -> str:
        ...
