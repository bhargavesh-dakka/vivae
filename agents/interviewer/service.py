from typing import Any

from agents.interviewer.agent import build_interviewer_agent
from agents.model_provider import invoke_with_fallback
from apps.api.settings import Settings


def ask_next_question(
    model_context: str,
    transcript: list[str],
    settings: Settings,
    *,
    current_topic: str = "",
    next_objective: str = "",
    claims_tested: list[str] | None = None,
) -> tuple[str, Any]:
    """Invoke the interviewer agent to decide the next viva action.

    The optional keyword arguments carry enriched interview state so the agent
    can factor in the current topic, the intended next objective, and which
    claims have already been probed.
    """
    state_lines: list[str] = []
    if current_topic:
        state_lines.append(f"Current topic: {current_topic}")
    if next_objective:
        state_lines.append(f"Next objective: {next_objective}")
    if claims_tested:
        state_lines.append("Claims already tested:\n" + "\n".join(f"- {c}" for c in claims_tested[:10]))

    state_block = ("\n\nINTERVIEW STATE:\n" + "\n".join(state_lines)) if state_lines else ""

    prompt = (
        "PROJECT KNOWLEDGE CONTEXT:\n"
        f"{model_context}\n\n"
        "CANDIDATE TRANSCRIPT:\n"
        f"{chr(10).join(transcript) or '(no responses yet)'}"
        f"{state_block}\n\n"
        "Choose the next best viva interviewer action."
    )
    return invoke_with_fallback(build_interviewer_agent, prompt, settings)
