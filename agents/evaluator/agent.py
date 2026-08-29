from typing import Any

from deepagents import create_deep_agent

from agents.prompts.loader import load_prompt

EVALUATOR_PROMPT = load_prompt("evaluator")


def build_evaluator_agent(model: Any):
    """Create the evaluator Deep Agent without making a model request."""
    return create_deep_agent(model=model, system_prompt=EVALUATOR_PROMPT)
