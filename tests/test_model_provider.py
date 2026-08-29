from types import SimpleNamespace

import pytest

from agents import model_provider
from apps.api.settings import Settings


def test_configured_models_skips_missing_credentials() -> None:
    providers = list(
        model_provider.configured_models(
            Settings(
                llm_provider_order="groq,openrouter,ollama",
                groq_api_key=None,
                openrouter_api_key=None,
                ollama_model="test-model",
            )
        )
    )

    assert [provider for provider, _ in providers] == ["ollama"]


def test_invoke_with_fallback_uses_next_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    models = iter([("first", object()), ("second", object())])
    calls: list[object] = []

    class FakeAgent:
        def __init__(self, model: object) -> None:
            self.model = model

        def invoke(self, payload: dict[str, object]) -> object:
            calls.append(self.model)
            if self.model is not calls[-1] or len(calls) == 1:
                raise RuntimeError("provider unavailable")
            return {"messages": ["answer"]}

    monkeypatch.setattr(model_provider, "configured_models", lambda settings: models)
    provider, result = model_provider.invoke_with_fallback(FakeAgent, "question", Settings())

    assert provider == "second"
    assert result == {"messages": ["answer"]}
    assert len(calls) == 2


def test_invoke_with_fallback_reports_no_provider() -> None:
    settings = Settings(
        llm_provider_order="groq",
        groq_api_key=None,
    )
    with pytest.raises(model_provider.ModelProviderError, match="no providers"):
        model_provider.invoke_with_fallback(
            lambda model: SimpleNamespace(invoke=lambda payload: None),
            "q",
            settings,
        )
