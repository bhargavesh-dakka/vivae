from collections.abc import Callable, Iterator
from typing import Any

from apps.api.settings import Settings


class ModelProviderError(RuntimeError):
    """Raised when no configured reasoning provider can answer."""


ModelFactory = Callable[[Settings], Any]


def configured_models(settings: Settings) -> Iterator[tuple[str, Any]]:
    factories: dict[str, ModelFactory] = {
        "ollama": _ollama_model,
        "groq": _groq_model,
        "openrouter": _openrouter_model,
        "gemini": _gemini_model,
    }
    for provider in settings.llm_provider_order.split(","):
        provider = provider.strip().lower()
        factory = factories.get(provider)
        if factory is None:
            continue
        try:
            yield provider, factory(settings)
        except ValueError:
            continue


def invoke_with_fallback(agent_factory: Callable[[Any], Any], prompt: str, settings: Settings) -> tuple[str, Any]:
    failures: list[str] = []
    for provider, model in configured_models(settings):
        try:
            result = agent_factory(model).invoke({"messages": [{"role": "user", "content": prompt}]})
            return provider, result
        except Exception as exc:  # noqa: BLE001 - one provider failure must not stop fallback
            failures.append(f"{provider}: {type(exc).__name__}")
    detail = ", ".join(failures) or "no providers are configured"
    raise ModelProviderError(f"All reasoning providers failed: {detail}")


def _ollama_model(settings: Settings) -> Any:
    from langchain_ollama import ChatOllama

    return ChatOllama(model=settings.ollama_model, base_url=settings.ollama_base_url)


def _groq_model(settings: Settings) -> Any:
    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY is not configured")
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.groq_model,
        api_key=settings.groq_api_key,
        base_url="https://api.groq.com/openai/v1",
    )


def _openrouter_model(settings: Settings) -> Any:
    if not settings.openrouter_api_key:
        raise ValueError("OPENROUTER_API_KEY is not configured")
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.openrouter_model,
        api_key=settings.openrouter_api_key,
        base_url="https://openrouter.ai/api/v1",
    )


def _gemini_model(settings: Settings) -> Any:
    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is not configured")
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(model=settings.gemini_model, google_api_key=settings.gemini_api_key)
