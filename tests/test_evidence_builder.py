"""Tests for EvidenceBuilder helper."""

from uuid import uuid4

from knowledge.project_model.evidence_builder import EvidenceBuilder
from knowledge.project_model.models import SourceType


def test_build_from_pdf():
    """Test building Evidence from PDF."""
    doc_id = uuid4()
    
    evidence = EvidenceBuilder.from_pdf(
        document_id=doc_id,
        text_snippet="I led the development of the microservices platform",
        page_number=5,
        page_count=20,
        section_title="Project Experience",
        context_before="During my time at TechCorp, ",
        context_after=" which served 10M users daily.",
        confidence=0.9,
    )
    
    assert evidence.source_type == SourceType.PDF
    assert evidence.text_snippet == "I led the development of the microservices platform"
    assert evidence.provenance.page_number == 5
    assert evidence.provenance.page_count == 20
    assert evidence.provenance.section_title == "Project Experience"
    assert evidence.context_before == "During my time at TechCorp, "
    assert evidence.confidence == 0.9
    
    reference = evidence.get_reference()
    assert "page 5" in reference
    assert "of 20" in reference


def test_build_from_pptx():
    """Test building Evidence from PowerPoint."""
    doc_id = uuid4()
    
    evidence = EvidenceBuilder.from_pptx(
        document_id=doc_id,
        text_snippet="Three-tier architecture with microservices",
        slide_number=3,
        slide_title="System Architecture",
        slide_count=15,
        confidence=1.0,
    )
    
    assert evidence.source_type == SourceType.PPTX
    assert evidence.provenance.slide_number == 3
    assert evidence.provenance.slide_title == "System Architecture"
    assert evidence.provenance.slide_count == 15
    
    reference = evidence.get_reference()
    assert "slide 3" in reference
    assert "System Architecture" in reference


def test_build_from_code():
    """Test building Evidence from code file."""
    doc_id = uuid4()
    
    evidence = EvidenceBuilder.from_code(
        document_id=doc_id,
        text_snippet="def authenticate(username: str, password: str) -> bool:",
        file_path="src/auth/handler.py",
        line_number=42,
        function_name="authenticate",
        context_before="@validate_input\n",
        context_after='\n    """Authenticate user credentials."""',
    )
    
    assert evidence.source_type == SourceType.CODE
    assert evidence.provenance.file_path == "src/auth/handler.py"
    assert evidence.provenance.line_number == 42
    assert evidence.provenance.function_name == "authenticate"
    
    reference = evidence.get_reference()
    assert "src/auth/handler.py:42" in reference
    assert "authenticate" in reference


def test_build_from_code_multiline():
    """Test building Evidence from multi-line code span."""
    doc_id = uuid4()
    
    evidence = EvidenceBuilder.from_code(
        document_id=doc_id,
        text_snippet="class UserManager:\n    def __init__(self):\n        self.users = {}",
        file_path="models/user.py",
        line_number=10,
        line_end=12,
        class_name="UserManager",
    )
    
    assert evidence.provenance.line_number == 10
    assert evidence.provenance.line_end == 12
    assert evidence.provenance.class_name == "UserManager"
    
    reference = evidence.get_reference()
    assert "models/user.py:10-12" in reference
    assert "class UserManager" in reference


def test_build_from_docx_with_page():
    """Test building Evidence from Word document with page number."""
    doc_id = uuid4()
    
    evidence = EvidenceBuilder.from_docx(
        document_id=doc_id,
        text_snippet="Implemented OAuth 2.0 authentication flow",
        page_number=3,
        section_title="Technical Skills",
        section_level=2,
    )
    
    assert evidence.source_type == SourceType.DOCX
    assert evidence.provenance.page_number == 3
    assert evidence.provenance.section_title == "Technical Skills"
    assert evidence.provenance.section_level == 2
    
    reference = evidence.get_reference()
    assert "page 3" in reference


def test_build_from_docx_section_only():
    """Test building Evidence from Word document with section only."""
    doc_id = uuid4()
    
    evidence = EvidenceBuilder.from_docx(
        document_id=doc_id,
        text_snippet="Led team of 5 engineers",
        section_title="Leadership Experience",
        section_level=1,
    )
    
    assert evidence.provenance.page_number is None
    assert evidence.provenance.section_title == "Leadership Experience"
    assert "section: Leadership Experience" in evidence.location


def test_build_from_markdown():
    """Test building Evidence from Markdown file."""
    doc_id = uuid4()
    
    evidence = EvidenceBuilder.from_markdown(
        document_id=doc_id,
        text_snippet="## Installation\n\nRun `npm install` to set up dependencies.",
        file_path="README.md",
        line_number=25,
        section_title="Installation",
        section_level=2,
    )
    
    assert evidence.source_type == SourceType.MARKDOWN
    assert evidence.provenance.file_path == "README.md"
    assert evidence.provenance.line_number == 25
    assert evidence.provenance.section_title == "Installation"
    
    reference = evidence.get_reference()
    assert "README.md:25" in reference


def test_build_from_markdown_no_line():
    """Test building Evidence from Markdown without line number."""
    doc_id = uuid4()
    
    evidence = EvidenceBuilder.from_markdown(
        document_id=doc_id,
        text_snippet="This project uses Python 3.10+",
        file_path="docs/CONTRIBUTING.md",
        section_title="Requirements",
    )
    
    assert evidence.provenance.line_number is None
    assert evidence.provenance.section_title == "Requirements"
    assert "CONTRIBUTING.md > Requirements" in evidence.location


def test_evidence_confidence_preserved():
    """Test that confidence scores are preserved."""
    doc_id = uuid4()
    
    high_conf = EvidenceBuilder.from_pdf(
        document_id=doc_id,
        text_snippet="Direct quote from document",
        page_number=1,
        confidence=1.0,
    )
    
    low_conf = EvidenceBuilder.from_pdf(
        document_id=doc_id,
        text_snippet="Inferred from context",
        page_number=2,
        confidence=0.5,
    )
    
    assert high_conf.confidence == 1.0
    assert low_conf.confidence == 0.5


def test_context_preservation():
    """Test that context before/after is preserved."""
    doc_id = uuid4()
    
    evidence = EvidenceBuilder.from_code(
        document_id=doc_id,
        text_snippet="return user.authenticate()",
        file_path="app.py",
        line_number=50,
        context_before="if username and password:\n    ",
        context_after="\nelse:\n    return False",
    )
    
    assert "if username and password:" in evidence.context_before
    assert "else:" in evidence.context_after
    assert evidence.text_snippet == "return user.authenticate()"
