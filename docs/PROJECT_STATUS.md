# Viva Reviewer Project Status

Updated: 2026-08-28

## Purpose

Viva Reviewer is an evidence-led AI project viva system. It ingests project documents or a public GitHub repository, converts sources into Markdown, builds structured project knowledge with **code understanding and ownership verification (v0.3)**, runs an adaptive interviewer with per-turn response analysis, optionally challenges weak claims via a Devil's Advocate agent, captures voice answers, and generates a structured competency-based evaluation.

## Current Architecture (v0.3)

```text
React + Vite frontend
        |
        v
FastAPI backend (v0.3.0)
        |
        +-- MarkItDown document conversion with metadata preservation (v0.3)
        +-- GitHub archive ingestion with AST parsing (v0.3)
        +-- Enhanced Evidence model with detailed provenance (v0.3)
        +-- Code understanding: Python/JS/TS AST parsing (v0.3)
        +-- Git history analysis: commit patterns, ownership (v0.3)
        +-- ProjectOwnership model: code + Git integration (v0.3)
        +-- Structured claim extraction with source references (v0.3)
        +-- Deep Agents:
        |     - Interviewer (code-specific questions, v0.3)
        |     - Response Analyzer (slide/code reference tracking, v0.3)
        |     - Devil's Advocate (code-level inconsistency detection, v0.3)
        |     - Evaluator (multi-competency scoring)
        +-- ElevenLabs STT/TTS
        +-- JSON interview persistence
        +-- JWT login/session token (all business routes protected)
```

## Implemented User Flow

```text
Sign in
  -> Sources (upload or GitHub URL)
  -> Preparation (knowledge summary)
  -> Live Viva (adaptive voice/text Q&A with response analysis)
  -> Transcript (full conversation history)
  -> Evaluation (per-competency breakdown with evidence)
```

### Sources

- Multiple local uploads: PDF, PPTX, DOCX, TXT, and Markdown.
- Public GitHub repository URL ingestion.
- GitHub archives are restricted to HTTPS GitHub URLs, bounded by file count and download size.
- Text/code files are converted into a Markdown artifact with source file headings.

### Knowledge

- Markdown is converted to a model-ready context.
- Project name, summary, headings, claims, evidence, and uncertainties are represented as typed Pydantic models.
- Context is bounded before being passed to the model.
- Evidence includes document IDs, source type, location, snippets, and confidence.

### Agents (v0.2)

- Prompts are stored in `agents/prompts/*.md`.
- Four specialized Deep Agents:
  - **Interviewer**: Asks adaptive questions, honours enriched interview state (current topic, next objective, claims tested).
  - **Response Analyzer**: Runs after each candidate turn to extract understanding level, specificity, new claims, contradictions, follow-up suggestions, and per-competency delta signals.
  - **Devil's Advocate**: Every 3 turns, identifies weak/unsupported claims in the project and suggests challenge questions.
  - **Evaluator**: Produces a structured per-competency breakdown with evidence, using a configurable rubric.
- Reasoning provider fallback order is configurable: `Ollama -> Groq -> OpenRouter -> Gemini`.
- Providers without credentials are skipped.
- Provider failures continue to the next configured provider.

### Interview (v0.2)

- Interviews are persisted as JSON files under `storage/interviews/`.
- Interview state stores:
  - Project name, model context, transcript
  - Status (active / completed)
  - **Enriched state**: rubric, current_topic, next_objective, claims_tested, competencies (running scores), turn_count
- Each transcript turn can carry an optional `ResponseAnalysis` object.
- Interviewer JSON decisions are validated into `InterviewDecision` Pydantic model (action, question, objective, evidence_refs).
- Response analysis updates running competency scores via delta signals.
- Devil's Advocate suggestions are optionally injected into the interviewer context.
- Candidate responses can be submitted as text or voice.

### Voice

```text
Candidate audio
  -> ElevenLabs Scribe STT
  -> Response Analyzer
  -> Deep Agents interviewer
  -> ElevenLabs TTS
  -> Base64 audio response
```

- TTS model is configured with `ELEVENLABS_MODEL_ID`.
- STT model defaults to `scribe_v2`.
- Audio upload size is bounded.
- The voice endpoint is `POST /interviews/{id}/voice-turn`.
- Mocked STT/TTS tests do not require external credentials.

### Evaluation (v0.2)

- Evaluation is only allowed after at least one candidate response.
- The evaluator receives the model context, full transcript, and the interview's rubric.
- Rubric defines up to 10 competency dimensions with descriptions and weights.
- Default rubric: Project Understanding, Technical Depth, Problem Solving, Project Ownership, Communication.
- Evaluation result is validated into `EvaluationResult` Pydantic model:
  - `overall_score` (0–10)
  - `summary`, `reasoning`
  - `competencies`: list of `CompetencyResult` (name, score, weight, confidence, supporting_evidence, weaknesses)
  - `strengths`, `weaknesses`: top-level observations
- Frontend displays per-competency score breakdown with evidence and weakness highlights.
- Evaluation marks the interview as completed.

## Important API Endpoints (v0.2)

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | None | Service health check |
| POST | `/auth/login` | None | Issue a JWT access token |
| GET | `/auth/me` | Bearer | Validate the current bearer token |
| POST | `/documents` | Bearer | Convert one uploaded document to Markdown |
| POST | `/documents/batch` | Bearer | Convert multiple uploaded documents |
| GET | `/documents/{document_id}/markdown` | Bearer | Read a generated Markdown artifact |
| POST | `/repositories/github` | Bearer | Import a public GitHub repository |
| POST | `/knowledge/context` | Bearer | Build structured model knowledge |
| POST | `/interviews` | Bearer | Create a persisted interview (optional rubric) |
| GET | `/interviews/{interview_id}` | Bearer | Resume an interview |
| POST | `/interviews/{interview_id}/next` | Bearer | Ask the next interviewer question (with optional Devil's Advocate challenge) |
| POST | `/interviews/{interview_id}/responses` | Bearer | Add a text response (runs response analysis) |
| POST | `/interviews/{interview_id}/voice-turn` | Bearer | STT -> response analysis -> interviewer -> TTS voice turn |
| POST | `/interviews/{interview_id}/evaluate` | Bearer | Generate final per-competency evaluation |

## Local Setup

Backend uses the project virtual environment:

```powershell
& ".\.venv\Scripts\python.exe" -m pip install -e ".[agents,dev]"
& ".\.venv\Scripts\python.exe" -m uvicorn apps.api.main:app --reload
```

Frontend:

```powershell
Push-Location apps/web
npm install
npm run dev
Pop-Location
```

URLs:

- Frontend: `http://localhost:5173/`
- Backend: `http://127.0.0.1:8000/`
- API docs: `http://127.0.0.1:8000/docs`

## Environment Configuration

Use `.env` or `.env.local`. Never commit real secrets.

Required for login:

```env
AUTH_EMAIL=you@example.com
AUTH_PASSWORD=change-me
JWT_SECRET=replace-with-a-long-random-secret-at-least-32-characters
JWT_EXPIRE_MINUTES=480
```

Reasoning providers:

```env
LLM_PROVIDER_ORDER=ollama,groq,openrouter,gemini
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1
GROQ_MODEL=llama-3.1-8b-instant
GROQ_API_KEY=
OPENROUTER_MODEL=openai/gpt-4o-mini
OPENROUTER_API_KEY=
GEMINI_MODEL=gemini-2.0-flash
GEMINI_API_KEY=
```

ElevenLabs:

```env
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
ELEVENLABS_MODEL_ID=eleven_v3
ELEVENLABS_STT_MODEL_ID=scribe_v2
```

## Testing

Run the full test suite:

```powershell
& ".\.venv\Scripts\python.exe" -m pytest tests/ -v
```

v0.2: 20 tests (auth, document ingestion, GitHub import, knowledge, interview, voice, evaluation)
v0.3: +119 tests for code understanding, Git analysis, ownership verification, provenance tracking, claim extraction

Total: 139 tests covering all major features.

## v0.2 Changes

### Completed (August 2026)

**Phase A — Security and Structured Models**
- ✅ All business API routes now require JWT bearer token authentication (`_require_user` dependency)
- ✅ `InterviewDecision` Pydantic model validates interviewer agent JSON output (action, question, objective, evidence_refs)
- ✅ Bug fix: valid JSON questions from the interviewer are no longer silently dropped from the transcript
- ✅ `EvaluationResult` Pydantic model validates evaluator agent JSON output (overall_score, summary, competencies, strengths, weaknesses, reasoning)
- ✅ `CompetencyResult` model added (name, score, weight, confidence, supporting_evidence, weaknesses)
- ✅ Frontend updated to display per-competency breakdown from `evaluation.evaluation` path
- ✅ Test suite updated with `auth_settings`, `auth_headers`, `auth_client` fixtures using FastAPI `dependency_overrides`

**Phase B — Response Analysis and Enriched Interview State**
- ✅ `ResponseAnalysis` Pydantic model added (understanding_level, specificity, new_claims, contradictions, topics_covered, follow_up_suggestions, competency_signals)
- ✅ Response analysis agent created (`agents/response_analysis/`) with prompt, agent, and service
- ✅ `TranscriptTurn` gains optional `analysis: ResponseAnalysis | None` field
- ✅ `InterviewState` enriched with:
  - `rubric: Rubric` (configurable evaluation dimensions)
  - `current_topic: str`, `next_objective: str`, `claims_tested: list[str]`
  - `competencies: list[CompetencyScore]` (running scores with evidence counts)
  - `turn_count: int`
- ✅ `_apply_analysis_to_state()` helper updates running competency scores via delta signals
- ✅ `/interviews/{id}/responses` and `/interviews/{id}/voice-turn` endpoints run response analysis after each candidate turn
- ✅ `ask_next_question` service accepts enriched state kwargs (`current_topic`, `next_objective`, `claims_tested`) and includes them in an INTERVIEW STATE block
- ✅ Interviewer prompt updated to honour the interview state block

**Phase C — Devil's Advocate and Configurable Rubric**
- ✅ `Rubric` and `RubricDimension` Pydantic models added to `evaluation/models.py`
- ✅ `DEFAULT_RUBRIC` with 5 standard dimensions (Project Understanding, Technical Depth, Problem Solving, Project Ownership, Communication)
- ✅ `Rubric.as_prompt_block()` method renders rubric as text for agent prompts
- ✅ `InterviewState.init_competencies_from_rubric()` method populates running scores from rubric dimensions
- ✅ `InterviewCreateRequest` gains optional `rubric: Rubric | None` field
- ✅ `/interviews` endpoint accepts rubric and initializes competencies accordingly
- ✅ Devil's Advocate agent created (`agents/devils_advocate/`) with prompt, agent, and service
- ✅ `WeakClaim`, `DevilsAdvocateResult` models
- ✅ `/interviews/{id}/next` endpoint: every 3 candidate turns, runs `find_weak_claims()` and injects DEVIL'S ADVOCATE CHALLENGE block into interviewer prompt
- ✅ `evaluate_interview` service accepts `rubric` kwarg and includes `rubric.as_prompt_block()` in evaluator prompt
- ✅ `/interviews/{id}/evaluate` endpoint passes `state.rubric` to evaluator

## v0.3 Changes — Code Understanding & Ownership Verification

### Completed (August 2026)

**Phase A — AST Parsing and Code Structure**
- ✅ Created `ingestion/code/` module with `CodeFile`, `FunctionSignature`, `ClassDefinition`, `ImportStatement` models
- ✅ `PythonASTParser` using Python's `ast` module: extracts functions, classes, imports, decorators, docstrings, line numbers
- ✅ `JavaScriptParser` using regex patterns: supports JS/TS, regular + arrow functions, ES6/CommonJS imports, classes
- ✅ `CodeParserFactory` for language detection (.py, .js, .jsx, .ts, .tsx, .java, .go, .rs, etc.)
- ✅ `CodebaseStructure` and `DependencyGraph` models for codebase-level analysis
- ✅ `CodebaseAnalyzer`: analyzes ZIP archives or directories, filters code files, builds dependency graphs, identifies key modules
- ✅ Comprehensive tests: `test_python_parser.py` (7), `test_javascript_parser.py` (8), `test_code_analyzer.py` (10)

**Phase B — Git History Analysis**
- ✅ Created `ingestion/git/` module with `CommitInfo`, `FileContribution`, `ContributorStats`, `GitHistory` models
- ✅ `GitHistoryAnalyzer`: extracts commit history via `git log`, builds per-contributor stats (commits, insertions/deletions, files touched)
- ✅ Per-file contribution tracking: primary author, commit count, contributors breakdown
- ✅ `get_file_blame()`: line-level attribution using `git blame`
- ✅ `analyze_contributor_expertise()`: directory-based expertise mapping
- ✅ Max commits limit (default 1000) to prevent timeout on large repos
- ✅ Comprehensive tests: `test_git_analyzer.py` (13 tests)

**Phase C — Project Ownership Model**
- ✅ `ProjectOwnership` model combining `CodebaseStructure` + `GitHistory`
- ✅ `FileOwnership`: primary author, commit count, all contributors
- ✅ `ComponentOwnership`: function/class level attribution with confidence scoring
- ✅ `OwnershipClaim`: verification of "I built X" claims (verified/partially_verified/contradicted/unknown status)
- ✅ `verify_ownership_claim()`: fuzzy name matching, confidence calculation based on commit dominance
- ✅ `get_author_contributions()`, `get_ownership_summary()` helper methods
- ✅ Comprehensive tests: `test_project_ownership.py` (12 tests)

**Phase D — Enhanced Evidence with Provenance**
- ✅ `Provenance` model: page_number/page_count (PDF/DOCX), slide_number/slide_title/slide_count (PPTX), file_path/line_number/function_name/class_name (code), section_title/section_level (all types)
- ✅ `to_human_readable()`: formatted references ("page 5 of 20", "slide 3: Title", "auth.py:42 in function authenticate")
- ✅ Enhanced `Evidence` model: provenance field, extracted_at, context_before/context_after, get_reference()
- ✅ Enhanced `Claim` model: claim_type, keywords, extracted_at, get_evidence_summary()
- ✅ Added `CODE` and `MARKDOWN` to SourceType enum
- ✅ `EvidenceBuilder` helper with from_pdf/from_pptx/from_code/from_docx/from_markdown methods
- ✅ Comprehensive tests: `test_evidence_provenance.py` (20), `test_evidence_builder.py` (13)

**Phase E — Document Metadata Preservation**
- ✅ `convert_with_metadata()`: preserves structural metadata during document conversion
- ✅ `EnhancedDocumentMetadata`: tracks page_breaks, slide_breaks (with titles), sections (with levels), total_lines
- ✅ PDF processor: explicit page markers + heading tracking + estimated breaks (every 50 lines)
- ✅ PPTX processor: slide headings (H1/H2) + horizontal rules as separators, inserts HTML comment markers
- ✅ DOCX processor: heading extraction + page estimation (~40 lines/page)
- ✅ `find_line_metadata()`: looks up page/slide/section for any line number
- ✅ Comprehensive tests: `test_enhanced_converter.py` (18 tests)

**Phase F — Structured Claim Extraction**
- ✅ `ClaimExtractor` with 15+ regex patterns: I/we built/developed/led/achieved/worked/experience
- ✅ 50+ technical keywords: Python/JS/frameworks/cloud/DevOps practices
- ✅ `extract_from_document()`: processes markdown line-by-line with provenance tracking
- ✅ `_create_evidence()`: builds Evidence with EvidenceBuilder (page/slide/line context)
- ✅ `_create_claim()`: classifies claims (project_contribution/leadership/experience_duration/achievement/role/technical_skill)
- ✅ `_extract_keywords()`: finds technical terms + capitalized nouns
- ✅ `merge_related_claims()`: deduplicates similar statements via normalization
- ✅ Supports PDF/PPTX/DOCX/MARKDOWN with full metadata
- ✅ Comprehensive tests: `test_claim_extractor.py` (18 tests)

**Phase G — Agent Enhancements for Code Understanding**
- ✅ Enhanced interviewer prompt: code-specific questioning guidelines (ask about implementations with function/class names, probe design decisions, test ownership via implementation details, reference line numbers/file paths, ask about dependencies/integrations)
- ✅ Updated `knowledge/project_model/context.py`: `KnowledgeContextRequest` accepts optional `project_ownership`, `KnowledgeContext` includes `code_summary`
- ✅ `_build_code_summary()`: generates formatted summary with repo info, language distribution, key modules, dependencies, entry points, sample functions/classes, Git stats, component ownership
- ✅ Enhanced Devil's Advocate prompt: code-level inconsistency detection (ownership contradictions, implementation mismatches, technical depth gaps, timeline inconsistencies)
- ✅ Added `inconsistency_type` field to `WeakClaim` model
- ✅ Enhanced response analysis prompt: presentation mode support (slide reference tracking, code component mentions, provenance specificity checking)
- ✅ Added optional `source_references` field to response analysis output

**Architecture Notes**
- All v0.3 components are designed as standalone modules ready for future API integration
- Integration pattern: convert_with_metadata() → analyze_zip_archive() → analyze_repository() → ProjectOwnership → ClaimExtractor → build_knowledge_context(project_ownership)
- Agents now receive enriched context with code structure, enabling precise technical questioning

### Known Gaps / Technical Debt

1. **User management**: Still single-user auth with email/password in settings. No user database, no password hashing, no registration flow.
2. **Storage scoping**: All interviews are globally accessible by UUID. No per-user namespacing or ownership checks.
3. **Audio delivery**: Returned as Base64 JSON, not streamed. Large audio responses inflate response payloads.
4. **JSON storage**: Not transactional, not multi-user safe. Race conditions possible if two processes write to the same interview file.
5. **Evidence provenance (v0.3 improvement)**: Enhanced Evidence model now supports detailed provenance, but legacy code paths may still use generic "converted-markdown" location. Full integration pending.
6. **Frontend transcript persistence**: The `turns` array in the React app is in-memory state. A page refresh loses the visual transcript display (though the server-side JSON file remains intact).
7. **Test coverage**: No browser-level tests, no mocked LLM response validation, no end-to-end integration tests across all four agents in sequence.
8. **Code/Git API integration (v0.3)**: Components are built and tested but not yet wired into API routes. Future work: add endpoints for uploading code archives, triggering Git analysis, and building ProjectOwnership models.

### Roadmap (from plan.md)

**v0.3 (August 2026) ✅ COMPLETE**
- ✅ GitHub code understanding: AST parsing for Python/JavaScript/TypeScript
- ✅ Project ownership analysis: contribution history via Git, commit pattern analysis
- ✅ Advanced claim extraction: structured extraction per document with page/slide/line references
- ✅ Evidence linking: detailed provenance with source locations
- ✅ Presentation mode: slide-aware questioning with slide number references
- ✅ Code-specific interview questions: reference actual functions/classes from codebase
- ✅ Ownership verification: match candidate claims against Git history

**v0.4 (future)**
- API integration: Wire code/Git analysis into interview creation endpoints
- Real-time code ownership verification during interviews
- Architecture diagram analysis (optional, via vision models)
- Advanced dependency analysis and security scanning

**Future**
- Multi-tenant platform for universities
- Hiring interview mode
- Certification exam mode
- Analytics dashboard
- Real-time collaboration (multiple examiners)
- Structured report export (PDF/DOCX)
