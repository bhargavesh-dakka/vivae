from typing import Any

from deepagents import create_deep_agent

from agents.prompts.loader import load_prompt

RESPONSE_ANALYSIS_PROMPT = load_prompt("response_analysis")


def build_response_analysis_agent(model: Any):
    """Create the response analysis Deep Agent without making a model request."""
    return create_deep_agent(model=model, system_prompt=RESPONSE_ANALYSIS_PROMPT)
