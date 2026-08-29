from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EvidenceConfidence(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class RubricDimension(BaseModel):
    """A single dimension in an evaluation rubric."""

    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    weight: float = Field(default=1.0, gt=0.0, le=5.0)


# Default rubric used when none is provided at interview creation.
DEFAULT_RUBRIC: list[RubricDimension] = [
    RubricDimension(name="Project Understanding", description="Demonstrates knowledge of the project goals, requirements, and outcomes.", weight=1.0),
    RubricDimension(name="Technical Depth", description="Understands technical choices, trade-offs, and implementation details.", weight=1.0),
    RubricDimension(name="Problem Solving", description="Can reason about problems encountered and solutions devised.", weight=1.0),
    RubricDimension(name="Project Ownership", description="Shows genuine involvement and personal contribution to the work.", weight=1.5),
    RubricDimension(name="Communication", description="Explains ideas clearly and responds directly to questions.", weight=0.5),
]


class Rubric(BaseModel):
    """Configurable evaluation rubric attached to an interview."""

    dimensions: list[RubricDimension] = Field(default_factory=lambda: list(DEFAULT_RUBRIC))

    @model_validator(mode="after")
    def _validate_dimensions(self) -> "Rubric":
        if not self.dimensions:
            raise ValueError("Rubric must have at least one dimension")
        if len(self.dimensions) > 10:
            raise ValueError("Rubric cannot have more than 10 dimensions")
        names = [d.name for d in self.dimensions]
        if len(names) != len(set(names)):
            raise ValueError("Rubric dimension names must be unique")
        return self

    def dimension_names(self) -> list[str]:
        return [d.name for d in self.dimensions]

    def as_prompt_block(self) -> str:
        """Render the rubric as a compact block for injection into agent prompts."""
        lines = ["EVALUATION RUBRIC:"]
        total_weight = sum(d.weight for d in self.dimensions)
        for d in self.dimensions:
            pct = round(d.weight / total_weight * 100)
            lines.append(f"- {d.name} ({pct}%): {d.description}")
        return "\n".join(lines)


class CompetencyResult(BaseModel):
    """Score and evidence for a single evaluated competency dimension."""

    name: str = Field(min_length=1, max_length=100)
    score: float = Field(ge=0.0, le=10.0)
    weight: float = Field(default=1.0, gt=0.0, le=5.0)
    confidence: EvidenceConfidence = EvidenceConfidence.MEDIUM
    supporting_evidence: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)


class EvaluationResult(BaseModel):
    """Fully validated, structured output from the evaluator agent."""

    overall_score: float = Field(ge=0.0, le=10.0)
    summary: str = Field(default="", max_length=1000)
    competencies: list[CompetencyResult] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    reasoning: str = Field(default="", max_length=2000)


class EvaluationReport(BaseModel):
    """API response returned by POST /interviews/{id}/evaluate."""

    id: UUID = Field(default_factory=uuid4)
    interview_id: UUID
    provider: str
    evaluation: EvaluationResult
    # Raw agent output preserved for debugging / audit
    raw_result: Any = None
    generated_at: datetime = Field(default_factory=utc_now)
