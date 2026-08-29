from typing import Any

from deepagents import create_deep_agent

from agents.prompts.loader import load_prompt

INTERVIEWER_PROMPT = load_prompt("interviewer")


def build_interviewer_agent(model: Any):
    """Create the interviewer Deep Agent without making a model request."""
    return create_deep_agent(model=model, system_prompt=INTERVIEWER_PROMPT)
