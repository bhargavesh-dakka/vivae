import pytest

from agents.evaluator.agent import EVALUATOR_PROMPT, build_evaluator_agent
from agents.interviewer.agent import INTERVIEWER_PROMPT, build_interviewer_agent
from agents.prompts.loader import load_prompt


def test_agent_factories_build_deep_agents_without_network_calls() -> None:
    interviewer = build_interviewer_agent("ollama:llama3.1")
    evaluator = build_evaluator_agent("ollama:llama3.1")

    assert interviewer is not None
    assert evaluator is not None
    assert "project knowledge context" in INTERVIEWER_PROMPT
    assert "supporting_evidence" in EVALUATOR_PROMPT


def test_prompt_loader_rejects_unknown_names() -> None:
    with pytest.raises(FileNotFoundError, match="Prompt not found"):
        load_prompt("missing")

    with pytest.raises(ValueError, match="identifier"):
        load_prompt("../secrets")
