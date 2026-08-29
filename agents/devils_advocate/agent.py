from typing import Any

from deepagents import create_deep_agent

from agents.prompts.loader import load_prompt

DEVILS_ADVOCATE_PROMPT = load_prompt("devils_advocate")


def build_devils_advocate_agent(model: Any):
    """Create the Devil's Advocate Deep Agent without making a model request."""
    return create_deep_agent(model=model, system_prompt=DEVILS_ADVOCATE_PROMPT)
