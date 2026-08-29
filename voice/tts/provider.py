from collections.abc import Awaitable, Callable
from typing import Protocol


class TTSProvider(Protocol):
    async def synthesize(self, text: str) -> bytes:
        ...


HttpPost = Callable[..., Awaitable[object]]
