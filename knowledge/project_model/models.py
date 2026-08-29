from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from evaluation.models import DEFAULT_RUBRIC, Rubric


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SourceType(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    PPTX = "pptx"
    TEXT = "text"
    GITHUB = "github"
    CODE = "code"  # Generic code file
    MARKDOWN = "markdown"


class Provenance(BaseModel):
    """Detailed source location information for evidence."""

    # Page-based sources (PDF, DOCX)
    page_number: int | None = None
    page_count: int | None = None  # Total pages in document
    
    # Slide-based sources (PPTX)
    slide_number: int | None = None
    slide_title: str | None = None
    slide_count: int | None = None  # Total slides in presentation
    
    # Code sources (GitHub, files)
    file_path: str | None = None
    line_number: int | None = None
    line_end: int | None = None  # For multi-line spans
    function_name: str | None = None
    class_name: str | None = None
    
    # Section/heading information (all document types)
    section_title: str | None = None
    section_level: int | None = None  # H1=1, H2=2, etc.
    
    # Character position (for precise references)
    char_offset: int | None = None
    char_length: int | None = None

    def to_human_readable(self) -> str:
        """Generate human-readable reference string.

        Returns:
            Formatted reference like "page 5", "slide 3: Introduction", "auth.py:42"
        """
        parts = []
        
        # Page reference
        if self.page_number is not None:
            parts.append(f"page {self.page_number}")
            if self.page_count:
                parts[-1] += f" of {self.page_count}"
        
        # Slide reference
        elif self.slide_number is not None:
            parts.append(f"slide {self.slide_number}")
            if self.slide_title:
                parts[-1] += f": {self.slide_title}"
            if self.slide_count:
                parts[-1] += f" (of {self.slide_count})"
        
        # Code reference
        elif self.file_path:
            ref = self.file_path
            if self.line_number is not None:
                ref += f":{self.line_number}"
                if self.line_end and self.line_end != self.line_number:
                    ref += f"-{self.line_end}"
            parts.append(ref)
            
            # Add function/class context
            if self.function_name:
                parts.append(f"in function {self.function_name}")
            elif self.class_name:
                parts.append(f"in class {self.class_name}")
        
        # Section reference
        if self.section_title and not parts:
            parts.append(f"section: {self.section_title}")
        
        return ", ".join(parts) if parts else "unknown location"


class Evidence(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    document_id: UUID
    source_type: SourceType
    location: str  # Legacy field, use provenance for detailed location
    text_snippet: str = Field(min_length=1)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    
    # Enhanced provenance (v0.3)
    provenance: Provenance | None = None
    
    # Additional metadata
    extracted_at: datetime = Field(default_factory=utc_now)
    context_before: str = ""  # Text immediately before snippet
    context_after: str = ""  # Text immediately after snippet

    def get_reference(self) -> str:
        """Get human-readable reference to this evidence.

        Returns:
            Formatted reference string for display
        """
        if self.provenance:
            return self.provenance.to_human_readable()
        return self.location  # Fallback to legacy location


class Claim(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    statement: str = Field(min_length=1)
    evidence_ids: list[UUID] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # Enhanced metadata (v0.3)
    claim_type: str = ""  # "technical_skill", "project_contribution", "role", "achievement"
    keywords: list[str] = Field(default_factory=list)
    extracted_at: datetime = Field(default_factory=utc_now)

    def get_evidence_summary(self, evidence_list: list[Evidence]) -> str:
        """Generate a summary of evidence sources for this claim.

        Args:
            evidence_list: List of all evidence to search through

        Returns:
            Human-readable summary of evidence sources
        """
        relevant_evidence = [e for e in evidence_list if e.id in self.evidence_ids]
        if not relevant_evidence:
            return "No evidence"
        
        references = [e.get_reference() for e in relevant_evidence]
        return ", ".join(references[:3])  # Show first 3 sources


class Document(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    filename: str
    markdown_path: str
    source_type: SourceType
    created_at: datetime = Field(default_factory=utc_now)


class Project(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    name: str
    summary: str = ""
    documents: list[Document] = Field(default_factory=list)
    claims: list[Claim] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class DocumentBatch(BaseModel):
    documents: list[Document]


class InterviewAction(StrEnum):
    ASK_QUESTION = "ASK_QUESTION"
    FOLLOW_UP = "FOLLOW_UP"
    CLARIFY = "CLARIFY"
    MOVE_TOPIC = "MOVE_TOPIC"
    END_INTERVIEW = "END_INTERVIEW"


class InterviewDecision(BaseModel):
    """Structured output from the interviewer agent, validated server-side."""

    action: InterviewAction = InterviewAction.ASK_QUESTION
    question: str = Field(default="", max_length=2000)
    objective: str = Field(default="", max_length=500)
    evidence_refs: list[str] = Field(default_factory=list)


class InterviewStatus(StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"


class ResponseAnalysis(BaseModel):
    """Structured output from the response analysis agent for a single candidate turn."""

    understanding_level: str = Field(
        default="",
        max_length=300,
        description="Brief assessment: surface / conceptual / deep",
    )
    specificity: str = Field(
        default="",
        max_length=300,
        description="How specific and concrete the answer was",
    )
    new_claims: list[str] = Field(
        default_factory=list,
        description="New claims the candidate made that were not in the project documents",
    )
    contradictions: list[str] = Field(
        default_factory=list,
        description="Points where the answer contradicts the project documents",
    )
    topics_covered: list[str] = Field(
        default_factory=list,
        description="Technical topics addressed in the answer",
    )
    follow_up_suggestions: list[str] = Field(
        default_factory=list,
        description="Suggested follow-up angles for the interviewer",
    )
    competency_signals: dict[str, float] = Field(
        default_factory=dict,
        description="Per-competency score deltas (-1.0 to +1.0) implied by this response",
    )


class TranscriptTurn(BaseModel):
    role: str
    content: str = Field(min_length=1)
    analysis: ResponseAnalysis | None = None
    created_at: datetime = Field(default_factory=utc_now)


class CompetencyScore(BaseModel):
    """Running score for a single competency dimension during an interview."""

    name: str
    score: float = Field(default=5.0, ge=0.0, le=10.0)
    evidence_count: int = 0


class InterviewState(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    project_name: str
    model_context: str = Field(min_length=1)
    transcript: list[TranscriptTurn] = Field(default_factory=list)
    status: InterviewStatus = InterviewStatus.ACTIVE
    # Enriched state (v0.2)
    rubric: Rubric = Field(default_factory=Rubric)
    current_topic: str = ""
    next_objective: str = ""
    claims_tested: list[str] = Field(default_factory=list)
    competencies: list[CompetencyScore] = Field(default_factory=list)
    turn_count: int = 0
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    def init_competencies_from_rubric(self) -> None:
        """Populate competency running scores from the rubric dimensions.

        Call once after construction when the rubric is known.
        """
        if not self.competencies:
            self.competencies = [
                CompetencyScore(name=d.name) for d in self.rubric.dimensions
            ]
