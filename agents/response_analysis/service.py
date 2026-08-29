import json
from typing import Any

from agents.model_provider import invoke_with_fallback
from agents.response_analysis.agent import build_response_analysis_agent
from apps.api.settings import Settings
from knowledge.project_model.models import ResponseAnalysis


def analyse_response(
    model_context: str,
    transcript: list[str],
    latest_response: str,
    settings: Settings,
) -> tuple[str, ResponseAnalysis]:
    """Run the response analysis agent and return a validated ResponseAnalysis.

    Returns (provider_name, ResponseAnalysis).  Falls back to an empty
    ResponseAnalysis rather than raising so that a provider failure never
    blocks the interview flow.
    """
    prompt = (
        "PROJECT KNOWLEDGE CONTEXT:\n"
        f"{model_context}\n\n"
        "INTERVIEW TRANSCRIPT SO FAR:\n"
        f"{chr(10).join(transcript) or '(no prior turns)'}\n\n"
        "LATEST CANDIDATE RESPONSE:\n"
        f"{latest_response}\n\n"
        "Analyse this response and return the JSON object."
    )
    try:
        provider, result = invoke_with_fallback(build_response_analysis_agent, prompt, settings)
        analysis = _parse_analysis(result)
        return provider, analysis
    except Exception:  # noqa: BLE001 — analysis failure must not break the interview
        return "none", ResponseAnalysis()


def _parse_analysis(result: Any) -> ResponseAnalysis:
    messages = result.get("messages", []) if isinstance(result, dict) else []
    content = str(getattr(messages[-1], "content", "")) if messages else ""
    stripped = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        payload = json.loads(stripped)
        return ResponseAnalysis.model_validate(payload)
    except Exception:  # noqa: BLE001
        return ResponseAnalysis()
