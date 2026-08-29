import json
from typing import Any

from agents.devils_advocate.agent import build_devils_advocate_agent
from agents.model_provider import invoke_with_fallback
from apps.api.settings import Settings
from pydantic import BaseModel, Field


class WeakClaim(BaseModel):
    claim: str
    reason: str
    challenge_angle: str
    inconsistency_type: str = "vague"  # v0.3: ownership|implementation|technical_depth|timeline|vague


class DevilsAdvocateResult(BaseModel):
    """Structured output from the Devil's Advocate agent."""

    weak_claims: list[WeakClaim] = Field(default_factory=list)
    suggested_challenge: str = ""
    objective: str = ""


def find_weak_claims(
    model_context: str,
    claims_tested: list[str],
    transcript: list[str],
    settings: Settings,
) -> tuple[str, DevilsAdvocateResult]:
    """Run the Devil's Advocate agent to identify weak/unsupported claims.

    Returns (provider_name, DevilsAdvocateResult). Falls back to an empty result
    rather than raising so that a provider failure never blocks the interview.
    """
    prompt = (
        "PROJECT KNOWLEDGE CONTEXT:\n"
        f"{model_context}\n\n"
        "CLAIMS ALREADY TESTED:\n"
        f"{chr(10).join(f'- {c}' for c in claims_tested) if claims_tested else '(none yet)'}\n\n"
        "CANDIDATE TRANSCRIPT SO FAR:\n"
        f"{chr(10).join(transcript) or '(no turns yet)'}\n\n"
        "Identify weak claims and return the JSON object."
    )
    try:
        provider, result = invoke_with_fallback(build_devils_advocate_agent, prompt, settings)
        da_result = _parse_da_result(result)
        return provider, da_result
    except Exception:  # noqa: BLE001 — DA failure must not break the interview
        return "none", DevilsAdvocateResult()


def _parse_da_result(result: Any) -> DevilsAdvocateResult:
    messages = result.get("messages", []) if isinstance(result, dict) else []
    content = str(getattr(messages[-1], "content", "")) if messages else ""
    stripped = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        payload = json.loads(stripped)
        return DevilsAdvocateResult.model_validate(payload)
    except Exception:  # noqa: BLE001
        return DevilsAdvocateResult()
