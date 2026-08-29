from typing import Any

from agents.evaluator.agent import build_evaluator_agent
from agents.model_provider import invoke_with_fallback
from apps.api.settings import Settings
from evaluation.models import Rubric


def evaluate_interview(
    model_context: str,
    transcript: list[str],
    settings: Settings,
    rubric: Rubric | None = None,
) -> tuple[str, Any]:
    """Invoke the evaluator agent to produce a structured evaluation report.

    The optional rubric parameter configures which competency dimensions to score
    and their relative weights.
    """
    rubric_block = f"\n\n{rubric.as_prompt_block()}" if rubric else ""

    prompt = (
        "PROJECT KNOWLEDGE CONTEXT:\n"
        f"{model_context}\n\n"
        "VIVA TRANSCRIPT:\n"
        f"{chr(10).join(transcript) or '(no transcript)'}"
        f"{rubric_block}\n\n"
        "Evaluate the candidate using only demonstrated evidence. Return a JSON "
        "object with one CompetencyResult per rubric dimension."
    )
    return invoke_with_fallback(build_evaluator_agent, prompt, settings)
