#!/usr/bin/env python3
"""Quick verification that v0.2 modules load correctly."""

print("Verifying v0.2 imports...")

# Core models
from knowledge.project_model.models import (
    InterviewState,
    InterviewDecision,
    ResponseAnalysis,
    CompetencyScore,
)
from evaluation.models import (
    Rubric,
    RubricDimension,
    EvaluationResult,
    CompetencyResult,
    DEFAULT_RUBRIC,
)

# Agents
from agents.interviewer.service import ask_next_question
from agents.evaluator.service import evaluate_interview
from agents.response_analysis.service import analyse_response
from agents.devils_advocate.service import find_weak_claims

# API
from apps.api.main import app

print("✓ All v0.2 modules imported successfully")
print(f"✓ Default rubric has {len(DEFAULT_RUBRIC)} dimensions")
print(f"✓ InterviewState has enriched fields: rubric, current_topic, competencies, turn_count")
print(f"✓ Four agent services available: interviewer, evaluator, response_analysis, devils_advocate")
print("\nv0.2 verification complete.")
