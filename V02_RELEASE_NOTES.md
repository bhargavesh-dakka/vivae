# Viva Reviewer v0.2 Release Notes

**Release Date**: August 28, 2026

## Overview

Version 0.2 is a major architectural upgrade that transforms Viva Reviewer from a simple question-and-answer system into an intelligent, adaptive interviewer with structured evaluation capabilities.

## What's New

### 🔒 Security (Phase A)

**Authentication on all business routes**
- All API endpoints (except `/health`, `/auth/login`, `/auth/me`) now require JWT bearer token authentication
- New `_require_user` dependency enforces auth across documents, knowledge, interviews, and evaluation routes
- Test suite updated with proper auth fixtures using FastAPI's `dependency_overrides` pattern

**Structured agent output validation**
- `InterviewDecision` model validates interviewer JSON output (action, question, objective, evidence_refs)
- `EvaluationResult` model validates evaluator JSON output (overall_score, summary, competencies, strengths, weaknesses, reasoning)
- Server-side parsing with graceful fallbacks prevents malformed agent responses from breaking the API
- **Bug fix**: Valid JSON questions from the interviewer are no longer silently dropped from the transcript

**Frontend evaluation display**
- Updated to consume structured `evaluation.evaluation` path (v0.2 format)
- Renders per-competency score breakdown with evidence highlights and identified weaknesses
- Backward compatible with legacy `result.messages` parsing

---

### 🧠 Response Analysis (Phase B)

**Per-turn candidate response analysis**
- New `ResponseAnalysis` model captures understanding level, specificity, new claims, contradictions, topics covered, follow-up suggestions, and competency signals
- Response analysis agent runs automatically after every candidate turn (both text and voice)
- Analysis results are stored in each `TranscriptTurn` as optional `analysis` field

**Enriched interview state**
- `InterviewState` now tracks:
  - `rubric: Rubric` — configurable evaluation dimensions
  - `current_topic: str` — the active discussion area
  - `next_objective: str` — what the interviewer plans to probe next
  - `claims_tested: list[str]` — claims already challenged during the interview
  - `competencies: list[CompetencyScore]` — running scores per dimension (updated by response analysis delta signals)
  - `turn_count: int` — number of candidate responses so far

**Dynamic competency scoring**
- Response analysis agent emits per-competency delta signals (-1.0 to +1.0) based on candidate answers
- `_apply_analysis_to_state()` helper applies deltas to running scores in real-time
- Competency scores evolve throughout the interview as evidence accumulates

**Context-aware interviewer**
- `ask_next_question` service now accepts enriched state kwargs
- Interviewer prompt includes an INTERVIEW STATE block with current topic, next objective, and tested claims
- Agent can make more strategic decisions about follow-ups vs. topic transitions

---

### 👿 Devil's Advocate (Phase C)

**Weak claim detection**
- New Devil's Advocate agent analyzes project documents and transcript to identify weak, vague, or unsupported claims
- Returns `WeakClaim` objects with claim text, weakness reason, and suggested challenge angle
- Runs every 3 candidate turns (configurable cadence)

**Challenge injection**
- When weak claims are found, a DEVIL'S ADVOCATE CHALLENGE block is injected into the interviewer context
- Interviewer can choose to incorporate the challenge if relevant to the conversation flow
- Prevents superficial answers from going unchallenged

---

### 📋 Configurable Rubric (Phase C)

**Dimension-based evaluation**
- `Rubric` model defines up to 10 competency dimensions with names, descriptions, and weights
- Default rubric includes 5 dimensions:
  - Project Understanding (weight: 1.0)
  - Technical Depth (weight: 1.0)
  - Problem Solving (weight: 1.0)
  - Project Ownership (weight: 1.5)
  - Communication (weight: 0.5)

**Custom rubrics**
- Interviews can be created with a custom rubric via `POST /interviews` with `rubric` field
- `InterviewState.init_competencies_from_rubric()` initializes running scores from rubric dimensions
- Evaluator agent receives the rubric and produces one `CompetencyResult` per dimension

**Weighted scoring**
- Each `CompetencyResult` includes a weight field
- `Rubric.as_prompt_block()` renders dimension weights as percentages in agent prompts
- Frontend displays competency-specific scores with evidence and weaknesses

---

## API Changes

### New Request/Response Fields

**`POST /interviews` — InterviewCreateRequest**
```json
{
  "project_name": "My Project",
  "model_context": "...",
  "rubric": {  // OPTIONAL (defaults to DEFAULT_RUBRIC)
    "dimensions": [
      {
        "name": "Technical Depth",
        "description": "Understanding of implementation details",
        "weight": 1.5
      }
    ]
  }
}
```

**`InterviewState` response**
```json
{
  "id": "...",
  "rubric": { "dimensions": [...] },
  "current_topic": "Database Design",
  "next_objective": "Probe normalization choices",
  "claims_tested": ["Used PostgreSQL", "Implemented caching"],
  "competencies": [
    { "name": "Technical Depth", "score": 6.5, "evidence_count": 3 }
  ],
  "turn_count": 4,
  "transcript": [
    {
      "role": "candidate",
      "content": "...",
      "analysis": {  // NEW: response analysis results
        "understanding_level": "conceptual",
        "specificity": "Provided concrete examples",
        "new_claims": [],
        "contradictions": [],
        "topics_covered": ["Database Design"],
        "follow_up_suggestions": ["Ask about indexing strategy"],
        "competency_signals": {
          "Technical Depth": 0.3,
          "Problem Solving": 0.1
        }
      }
    }
  ]
}
```

**`POST /interviews/{id}/next` — InterviewQuestionResponse**
```json
{
  "provider": "openrouter",
  "decision": {  // NEW: validated structured decision
    "action": "ASK_QUESTION",
    "question": "How did you handle connection pooling?",
    "objective": "Test database optimization understanding",
    "evidence_refs": ["claim-uuid-123"]
  },
  "result": { "messages": [...] }  // raw agent output preserved
}
```

**`POST /interviews/{id}/evaluate` — EvaluationReport**
```json
{
  "interview_id": "...",
  "provider": "openrouter",
  "evaluation": {  // NEW: validated structured evaluation
    "overall_score": 7.4,
    "summary": "Strong technical understanding with minor gaps.",
    "competencies": [
      {
        "name": "Technical Depth",
        "score": 8.0,
        "weight": 1.5,
        "confidence": "HIGH",
        "supporting_evidence": ["Explained indexing strategy clearly"],
        "weaknesses": ["Did not mention connection pooling"]
      }
    ],
    "strengths": ["Clear communication", "Owned design decisions"],
    "weaknesses": ["Limited discussion of trade-offs"],
    "reasoning": "Candidate demonstrated strong understanding of core concepts..."
  },
  "raw_result": { "messages": [...] }
}
```

---

## Agent Architecture

```
┌─────────────────────────────────────────┐
│        Candidate Response               │
└────────────┬────────────────────────────┘
             │
             v
    ┌────────────────────┐
    │ Response Analyzer  │  ← Per-turn analysis
    └────────┬───────────┘
             │ (analysis: ResponseAnalysis)
             v
    ┌────────────────────┐
    │ Interview State    │  ← Update competencies,
    └────────┬───────────┘    claims_tested, topic
             │
             v
    ┌────────────────────┐
    │ Devil's Advocate   │  ← Every 3 turns
    └────────┬───────────┘
             │ (suggested_challenge)
             v
    ┌────────────────────┐
    │   Interviewer      │  ← Next question with
    └────────┬───────────┘    enriched context + DA challenge
             │
             v
       Next Question
```

---

## Migration Guide

### For API Clients

1. **Authentication**: Add `Authorization: Bearer <token>` header to all business requests. Obtain token via `POST /auth/login`.

2. **Interview creation**: Optionally pass a custom `rubric` in the request body:
   ```json
   { "project_name": "...", "model_context": "...", "rubric": {...} }
   ```

3. **Interviewer responses**: Read `decision.question` instead of parsing raw `result.messages[-1].content`:
   ```javascript
   const question = response.decision.question;
   ```

4. **Evaluation results**: Read `evaluation.evaluation` instead of `evaluation.result.messages[-1].content`:
   ```javascript
   const { overall_score, competencies } = response.evaluation;
   ```

### For Frontend

- Update token storage: store JWT from `/auth/login` in `localStorage.viva_access_token`
- Include token in all fetch headers: `{ Authorization: "Bearer " + token }`
- Render per-competency scores from `evaluation.competencies` array
- Display `analysis` data from transcript turns if desired (understanding level, specificity, etc.)

---

## Testing

**All 20 existing tests updated and passing:**
- Auth fixtures use FastAPI `dependency_overrides` pattern
- Test mocks accept `**kwargs` for new agent service signatures
- Structured model validation verified in evaluator and interviewer tests

**Run tests:**
```bash
python -m pytest tests/ -v
```

---

## Known Limitations

1. **Single-user auth**: Still using `AUTH_EMAIL`/`AUTH_PASSWORD` in settings. No user registration or multi-tenant support.
2. **Interview ownership**: All interviews are globally accessible by UUID. No per-user scoping.
3. **Evidence provenance**: Source type metadata (PDF page, PPTX slide) is lost during Markdown conversion.
4. **Audio delivery**: Returned as Base64 in JSON. Not streamed.
5. **Storage safety**: JSON file storage is not transactional. Concurrent writes could corrupt interview state.

See `docs/PROJECT_STATUS.md` for full roadmap and future plans.

---

## Upgrade Notes

- **Breaking change**: All business API routes now require authentication. Update clients to include bearer token.
- **Non-breaking**: `rubric` field in interview creation is optional. Defaults to `DEFAULT_RUBRIC`.
- **Non-breaking**: Frontend can still parse legacy `result.messages` path if `evaluation.evaluation` is missing.
- **Non-breaking**: `TranscriptTurn.analysis` is optional. Existing transcripts without analysis remain valid.

---

## Contributors

Built with Deep Agents, FastAPI, React, ElevenLabs, and MarkItDown.

For questions or issues, see `README.md` or `docs/PROJECT_STATUS.md`.
