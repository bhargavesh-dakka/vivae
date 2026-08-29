import base64
import json
import logging
from pathlib import Path
from uuid import UUID

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from agents.devils_advocate.service import find_weak_claims
from agents.evaluator.service import evaluate_interview
from agents.interviewer.service import ask_next_question
from agents.model_provider import ModelProviderError
from agents.response_analysis.service import analyse_response
from apps.api.auth import AuthError, current_user, issue_token
from apps.api.interview_store import InterviewNotFoundError, InterviewStore
from apps.api.settings import Settings, get_settings
from evaluation.models import EvaluationReport, EvaluationResult, Rubric
from ingestion.github.repository import RepositoryIngestionError, import_repository
from ingestion.pdf.markitdown_converter import DocumentConversionError, convert_to_markdown
from knowledge.project_model.context import (
    KnowledgeContext,
    KnowledgeContextRequest,
    build_knowledge_context,
)
from knowledge.project_model.models import (
    CompetencyScore,
    Document,
    DocumentBatch,
    InterviewDecision,
    InterviewState,
    InterviewStatus,
    ResponseAnalysis,
    TranscriptTurn,
)
from voice.stt.elevenlabs import ElevenLabsSTT, STTConfigurationError, STTProviderError
from voice.tts.elevenlabs import ElevenLabsTTS, TTSConfigurationError, TTSProviderError

app = FastAPI(title="Viva Reviewer API", version="0.2.0")
bearer = HTTPBearer(auto_error=False)


def _require_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> str:
    """FastAPI dependency that enforces a valid JWT on any route."""
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    return current_user(credentials.credentials, settings)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class InterviewQuestionRequest(BaseModel):
    model_context: str = Field(min_length=1, max_length=50000)
    transcript: list[str] = Field(default_factory=list, max_length=100)


class InterviewQuestionResponse(BaseModel):
    provider: str
    decision: InterviewDecision
    result: object


class InterviewCreateRequest(BaseModel):
    project_name: str = Field(min_length=1, max_length=200)
    model_context: str = Field(min_length=1, max_length=50000)
    rubric: Rubric | None = None


class InterviewResponseRequest(BaseModel):
    content: str = Field(min_length=1, max_length=10000)


class VoiceTurnResponse(BaseModel):
    transcript: str
    question: str
    interviewer_provider: str
    audio_base64: str
    audio_content_type: str = "audio/mpeg"


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=200)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    email: str


def _public_agent_result(result: object) -> dict[str, list[dict[str, str]]]:
    messages = result.get("messages", []) if isinstance(result, dict) else []
    public_messages = [
        {"role": "assistant", "content": str(getattr(message, "content", message))}
        for message in messages
        if not isinstance(message, dict) or getattr(message, "content", message)
    ]
    return {"messages": public_messages}


def _decision_from_result(result: object) -> InterviewDecision:
    """Parse and validate the interviewer agent JSON output into an InterviewDecision.

    Falls back gracefully: if the model returns plain text rather than JSON the
    text is treated as the question and a default ASK_QUESTION decision is returned.
    Handles Gemini multimodal responses where content is a list of parts.
    """
    messages = result.get("messages", []) if isinstance(result, dict) else []
    if not messages:
        return InterviewDecision(question="")

    raw_content = getattr(messages[-1], "content", "")

    # Gemini returns content as a list of parts: [{'type':'text','text':'...'}, ...]
    # Extract only text parts and concatenate them.
    if isinstance(raw_content, list):
        text_parts = []
        for part in raw_content:
            if isinstance(part, dict):
                # Standard multimodal format: {'type':'text', 'text':'...'}
                if part.get("type") == "text":
                    text_parts.append(part.get("text", ""))
                # Some models use just {'text': '...'}
                elif "text" in part and "type" not in part:
                    text_parts.append(part["text"])
            elif isinstance(part, str):
                text_parts.append(part)
        content = "\n".join(text_parts)
    else:
        content = str(raw_content)

    content = content.strip()
    if not content:
        return InterviewDecision(question="")

    try:
        payload = json.loads(content)
        return InterviewDecision.model_validate(payload)
    except Exception:  # noqa: BLE001
        # Truncate to max_length if model was verbose
        if len(content) > 2000:
            content = content[:1997] + "..."
        return InterviewDecision(question=content)



def _apply_analysis_to_state(state: InterviewState, analysis: ResponseAnalysis, decision: InterviewDecision | None = None) -> None:
    """Mutate InterviewState in-place using analysis results from a candidate turn."""
    # Update running competency scores
    for competency in state.competencies:
        delta = analysis.competency_signals.get(competency.name, 0.0)
        if delta != 0.0:
            competency.score = max(0.0, min(10.0, competency.score + delta * 2))
            competency.evidence_count += 1

    # Track tested claims
    for claim in analysis.new_claims:
        if claim and claim not in state.claims_tested:
            state.claims_tested.append(claim)

    # Update current topic and next objective from analysis or decision
    if analysis.topics_covered:
        state.current_topic = analysis.topics_covered[0]
    if decision and decision.objective:
        state.next_objective = decision.objective
    elif analysis.follow_up_suggestions:
        state.next_objective = analysis.follow_up_suggestions[0]

    state.turn_count += 1


def _evaluation_from_result(result: object) -> EvaluationResult:
    """Parse and validate the evaluator agent JSON output into an EvaluationResult.

    Falls back to a minimal EvaluationResult with score 0 if the model output
    cannot be parsed, so the API always returns a well-typed response.
    Handles Gemini multimodal responses where content is a list of parts.
    """
    messages = result.get("messages", []) if isinstance(result, dict) else []
    if not messages:
        return EvaluationResult(overall_score=0.0, summary="No evaluator response received.")

    raw_content = getattr(messages[-1], "content", "")

    # Gemini returns content as a list of parts: [{'type':'text','text':'...'}, ...]
    if isinstance(raw_content, list):
        text_parts = []
        for part in raw_content:
            if isinstance(part, dict):
                if part.get("type") == "text":
                    text_parts.append(part.get("text", ""))
                elif "text" in part and "type" not in part:
                    text_parts.append(part["text"])
            elif isinstance(part, str):
                text_parts.append(part)
        content = "\n".join(text_parts)
    else:
        content = str(raw_content)

    # Strip markdown code fences the model may wrap around the JSON
    stripped = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        payload = json.loads(stripped)
        return EvaluationResult.model_validate(payload)
    except Exception:  # noqa: BLE001
        return EvaluationResult(
            overall_score=0.0,
            summary="The evaluator did not return a parseable result.",
            reasoning=content[:500],
        )



@app.post("/auth/login", response_model=LoginResponse)
def login(request: LoginRequest, settings: Settings = Depends(get_settings)) -> LoginResponse:  # noqa: B008
    try:
        token = issue_token(request.email, request.password, settings)
    except AuthError as exc:
        status_code = 503 if "not configured" in str(exc) else 401
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return LoginResponse(access_token=token)


@app.get("/auth/me", response_model=UserResponse)
def me(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> UserResponse:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    return UserResponse(email=current_user(credentials.credentials, settings))


@app.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:  # noqa: B008
    return {"status": "ok", "service": settings.app_name}


@app.post("/documents", response_model=Document, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> Document:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in settings.allowed_suffixes:
        raise HTTPException(status_code=415, detail="Unsupported document type")

    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="Document exceeds the upload limit")

    try:
        return convert_to_markdown(content, file.filename or "document", Path(settings.storage_path))
    except DocumentConversionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/documents/batch", response_model=DocumentBatch, status_code=status.HTTP_201_CREATED)
async def upload_documents(
    files: list[UploadFile] = File(...),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> DocumentBatch:
    if len(files) > settings.max_documents_per_request:
        raise HTTPException(status_code=413, detail="Too many documents in one request")

    documents: list[Document] = []
    for file in files:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in settings.allowed_suffixes:
            raise HTTPException(status_code=415, detail=f"Unsupported document type: {suffix}")
        content = await file.read(settings.max_upload_bytes + 1)
        if len(content) > settings.max_upload_bytes:
            raise HTTPException(status_code=413, detail=f"Document exceeds the upload limit: {file.filename}")
        try:
            documents.append(convert_to_markdown(content, file.filename or "document", Path(settings.storage_path)))
        except DocumentConversionError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    return DocumentBatch(documents=documents)


@app.get("/documents/{document_id}/markdown", response_class=PlainTextResponse)
def get_document_markdown(
    document_id: UUID,
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> str:
    storage_path = Path(settings.storage_path).resolve()
    markdown_path = (storage_path / f"{document_id}.md").resolve()
    if storage_path not in markdown_path.parents or not markdown_path.is_file():
        raise HTTPException(status_code=404, detail="Document not found")
    return markdown_path.read_text(encoding="utf-8")


@app.post("/repositories/github", response_model=Document, status_code=status.HTTP_201_CREATED)
async def import_github_repository(
    repository_url: str = Form(...),
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> Document:
    try:
        return await import_repository(
            repository_url,
            Path(settings.storage_path),
            settings.max_github_files,
            settings.max_github_download_bytes,
            settings.github_timeout_seconds,
        )
    except RepositoryIngestionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/knowledge/context", response_model=KnowledgeContext)
def create_knowledge_context(
    request: KnowledgeContextRequest,
    _user: str = Depends(_require_user),  # noqa: B008
) -> KnowledgeContext:
    return build_knowledge_context(request)


@app.post("/agents/interviewer/next", response_model=InterviewQuestionResponse)
def next_interview_question(
    request: InterviewQuestionRequest,
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> InterviewQuestionResponse:
    try:
        provider, result = ask_next_question(request.model_context, request.transcript, settings)
    except ModelProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    decision = _decision_from_result(result)
    return InterviewQuestionResponse(provider=provider, decision=decision, result=_public_agent_result(result))


@app.post("/interviews", response_model=InterviewState, status_code=status.HTTP_201_CREATED)
def create_interview(
    request: InterviewCreateRequest,
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> InterviewState:
    state = InterviewState(
        project_name=request.project_name,
        model_context=request.model_context,
        rubric=request.rubric or Rubric(),
    )
    state.init_competencies_from_rubric()
    return InterviewStore(Path(settings.storage_path)).create(state)


@app.get("/interviews/{interview_id}", response_model=InterviewState)
def get_interview(
    interview_id: UUID,
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> InterviewState:
    try:
        return InterviewStore(Path(settings.storage_path)).get(interview_id)
    except InterviewNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Interview not found") from exc


@app.post("/interviews/{interview_id}/responses", response_model=InterviewState)
def submit_interview_response(
    interview_id: UUID,
    request: InterviewResponseRequest,
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> InterviewState:
    store = InterviewStore(Path(settings.storage_path))
    try:
        state = store.get(interview_id)
    except InterviewNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Interview not found") from exc

    # Run response analysis before appending so the transcript passed to the
    # agent reflects the conversation up to (but not including) this response.
    prior_transcript = [f"{turn.role}: {turn.content}" for turn in state.transcript]
    _provider, analysis = analyse_response(
        state.model_context, prior_transcript, request.content, settings
    )

    turn = TranscriptTurn(role="candidate", content=request.content, analysis=analysis)
    state.transcript.append(turn)
    _apply_analysis_to_state(state, analysis)
    return store.save(state)


@app.post("/interviews/{interview_id}/next", response_model=InterviewQuestionResponse)
def next_persisted_interview_question(
    interview_id: UUID,
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> InterviewQuestionResponse:
    store = InterviewStore(Path(settings.storage_path))
    try:
        state = store.get(interview_id)
    except InterviewNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Interview not found") from exc

    transcript = [f"{turn.role}: {turn.content}" for turn in state.transcript]

    # Every 3 candidate turns, run Devil's Advocate to find weak claims and inject
    # a challenge suggestion into the interviewer context.
    da_block = ""
    if state.turn_count > 0 and state.turn_count % 3 == 0:
        _da_provider, da_result = find_weak_claims(
            state.model_context, state.claims_tested, transcript, settings
        )
        if da_result.suggested_challenge:
            da_block = (
                "\n\nDEVIL'S ADVOCATE CHALLENGE:\n"
                f"Weak claims identified: {len(da_result.weak_claims)}\n"
                f"Suggested challenge: {da_result.suggested_challenge}\n"
                f"Objective: {da_result.objective}\n"
                "Consider incorporating this challenge if relevant to the interview flow."
            )

    try:
        provider, result = ask_next_question(
            state.model_context + da_block,
            transcript,
            settings,
            current_topic=state.current_topic,
            next_objective=state.next_objective,
            claims_tested=state.claims_tested,
        )
    except ModelProviderError as exc:
        logger.exception("[/next] LLM provider failed: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    decision = _decision_from_result(result)
    if decision.question:
        state.transcript.append(TranscriptTurn(role="interviewer", content=decision.question))
        if decision.objective:
            state.next_objective = decision.objective
        store.save(state)
    return InterviewQuestionResponse(provider=provider, decision=decision, result=_public_agent_result(result))


@app.post("/interviews/{interview_id}/evaluate", response_model=EvaluationReport)
def evaluate_persisted_interview(
    interview_id: UUID,
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> EvaluationReport:
    store = InterviewStore(Path(settings.storage_path))
    try:
        state = store.get(interview_id)
    except InterviewNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Interview not found") from exc

    if not any(turn.role == "candidate" for turn in state.transcript):
        raise HTTPException(status_code=422, detail="At least one candidate response is required")

    transcript = [f"{turn.role}: {turn.content}" for turn in state.transcript]
    try:
        provider, result = evaluate_interview(state.model_context, transcript, settings, rubric=state.rubric)
    except ModelProviderError as exc:
        logger.exception("[/evaluate] LLM provider failed: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    evaluation = _evaluation_from_result(result)

    # ── Server-side coverage cap ─────────────────────────────────────────────
    # Count candidate turns to determine the maximum allowable score.
    # This prevents gaming the system with a single polished answer.
    candidate_turns = sum(1 for t in state.transcript if t.role == "candidate")
    COVERAGE_CAPS = {1: 4.0, 2: 5.5, 3: 6.5, 4: 7.5}
    cap = COVERAGE_CAPS.get(candidate_turns, 10.0)  # 5+ turns → no cap

    if evaluation.overall_score > cap:
        original = evaluation.overall_score
        evaluation.overall_score = cap
        note = (
            f"Score capped at {cap}/10 (server policy): "
            f"only {candidate_turns} candidate turn(s) completed. "
            f"Raw LLM score was {original:.1f}. "
            "At least 5 turns are required for an uncapped score."
        )
        evaluation.reasoning = note + " " + (evaluation.reasoning or "")

    # ── Cap individual untested competencies ─────────────────────────────────
    tested_topics = {
        topic
        for turn in state.transcript
        if turn.role == "candidate" and turn.analysis
        for topic in turn.analysis.topics_covered
    }
    for comp in evaluation.competencies:
        if comp.confidence == "LOW" and comp.score > 3.0:
            comp.score = 3.0  # Untested → hard cap at 3.0

    state.status = InterviewStatus.COMPLETED
    store.save(state)
    return EvaluationReport(
        interview_id=state.id,
        provider=provider,
        evaluation=evaluation,
        raw_result=_public_agent_result(result),
    )



@app.post("/interviews/{interview_id}/voice-turn", response_model=VoiceTurnResponse)
async def process_voice_turn(
    interview_id: UUID,
    audio: UploadFile = File(...),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
    _user: str = Depends(_require_user),  # noqa: B008
) -> VoiceTurnResponse:
    store = InterviewStore(Path(settings.storage_path))
    try:
        state = store.get(interview_id)
    except InterviewNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Interview not found") from exc

    audio_bytes = await audio.read(settings.max_audio_bytes + 1)
    if len(audio_bytes) > settings.max_audio_bytes:
        raise HTTPException(status_code=413, detail="Audio exceeds the upload limit")

    try:
        transcript_text = await ElevenLabsSTT(settings).transcribe(
            audio_bytes,
            audio.filename or "response.webm",
            audio.content_type,
        )
    except (STTConfigurationError, STTProviderError, ValueError) as exc:
        logger.exception("[/voice-turn] ElevenLabs STT failed: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    # Run response analysis on the transcribed answer in parallel context
    prior_transcript = [f"{turn.role}: {turn.content}" for turn in state.transcript]
    _analysis_provider, analysis = await run_in_threadpool(
        analyse_response,
        state.model_context,
        prior_transcript,
        transcript_text,
        settings,
    )

    candidate_turn = TranscriptTurn(role="candidate", content=transcript_text, analysis=analysis)
    state.transcript.append(candidate_turn)
    # NOTE: do NOT save here – analysis has not yet been applied to competency scores.

    transcript_lines = [f"{turn.role}: {turn.content}" for turn in state.transcript]
    try:
        provider, result = await run_in_threadpool(
            lambda: ask_next_question(
                state.model_context,
                transcript_lines,
                settings,
                current_topic=state.current_topic,
                next_objective=state.next_objective,
                claims_tested=state.claims_tested,
            )
        )
        decision = _decision_from_result(result)
        question = decision.question
        if not question:
            raise ModelProviderError("Interviewer returned an empty question")
        tts_audio = await ElevenLabsTTS(settings).synthesize(question)
    except (ModelProviderError, TTSConfigurationError, TTSProviderError, ValueError) as exc:
        logger.exception("[/voice-turn] LLM/TTS failed: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    _apply_analysis_to_state(state, analysis, decision)
    state.transcript.append(TranscriptTurn(role="interviewer", content=question))
    store.save(state)
    return VoiceTurnResponse(
        transcript=transcript_text,
        question=question,
        interviewer_provider=provider,
        audio_base64=base64.b64encode(tts_audio).decode("ascii"),
    )
