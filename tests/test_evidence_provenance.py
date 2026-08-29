"""Tests for enhanced Evidence model with provenance."""

from uuid import uuid4

from knowledge.project_model.models import Evidence, Provenance, SourceType, Claim


def test_provenance_page_reference():
    """Test page-based provenance (PDF, DOCX)."""
    prov = Provenance(
        page_number=5,
        page_count=20,
        section_title="Introduction",
    )
    
    reference = prov.to_human_readable()
    assert "page 5" in reference
    assert "of 20" in reference


def test_provenance_slide_reference():
    """Test slide-based provenance (PPTX)."""
    prov = Provenance(
        slide_number=3,
        slide_title="Architecture Overview",
        slide_count=15,
    )
    
    reference = prov.to_human_readable()
    assert "slide 3" in reference
    assert "Architecture Overview" in reference
    assert "(of 15)" in reference


def test_provenance_code_reference():
    """Test code-based provenance."""
    prov = Provenance(
        file_path="src/auth.py",
        line_number=42,
        function_name="authenticate",
    )
    
    reference = prov.to_human_readable()
    assert "src/auth.py:42" in reference
    assert "function authenticate" in reference


def test_provenance_code_multiline():
    """Test code provenance with line range."""
    prov = Provenance(
        file_path="src/utils.py",
        line_number=10,
        line_end=25,
        class_name="Helper",
    )
    
    reference = prov.to_human_readable()
    assert "src/utils.py:10-25" in reference
    assert "class Helper" in reference


def test_provenance_section_only():
    """Test section-only provenance."""
    prov = Provenance(
        section_title="Technical Background",
        section_level=2,
    )
    
    reference = prov.to_human_readable()
    assert "section: Technical Background" in reference


def test_provenance_empty():
    """Test empty provenance."""
    prov = Provenance()
    
    reference = prov.to_human_readable()
    assert reference == "unknown location"


def test_evidence_with_provenance_page():
    """Test Evidence with page-based provenance."""
    doc_id = uuid4()
    
    evidence = Evidence(
        document_id=doc_id,
        source_type=SourceType.PDF,
        location="page 5",  # Legacy
        text_snippet="The system uses microservices architecture",
        provenance=Provenance(
            page_number=5,
            page_count=20,
        ),
    )
    
    assert evidence.source_type == SourceType.PDF
    assert evidence.provenance.page_number == 5
    reference = evidence.get_reference()
    assert "page 5" in reference


def test_evidence_with_provenance_slide():
    """Test Evidence with slide-based provenance."""
    doc_id = uuid4()
    
    evidence = Evidence(
        document_id=doc_id,
        source_type=SourceType.PPTX,
        location="slide 3",
        text_snippet="Three-tier architecture design",
        provenance=Provenance(
            slide_number=3,
            slide_title="System Architecture",
        ),
    )
    
    reference = evidence.get_reference()
    assert "slide 3" in reference
    assert "System Architecture" in reference


def test_evidence_with_provenance_code():
    """Test Evidence with code-based provenance."""
    doc_id = uuid4()
    
    evidence = Evidence(
        document_id=doc_id,
        source_type=SourceType.CODE,
        location="auth.py:42",
        text_snippet="def authenticate(username, password):",
        provenance=Provenance(
            file_path="src/auth.py",
            line_number=42,
            function_name="authenticate",
        ),
    )
    
    reference = evidence.get_reference()
    assert "src/auth.py:42" in reference
    assert "authenticate" in reference


def test_evidence_without_provenance_fallback():
    """Test Evidence without provenance falls back to location."""
    doc_id = uuid4()
    
    evidence = Evidence(
        document_id=doc_id,
        source_type=SourceType.TEXT,
        location="converted-markdown",  # Old format
        text_snippet="Some text",
    )
    
    reference = evidence.get_reference()
    assert reference == "converted-markdown"


def test_evidence_context():
    """Test Evidence with context before/after."""
    doc_id = uuid4()
    
    evidence = Evidence(
        document_id=doc_id,
        source_type=SourceType.PDF,
        location="page 10",
        text_snippet="implemented the authentication system",
        context_before="In Q3 2023, I ",
        context_after=" using OAuth 2.0 and JWT tokens.",
        provenance=Provenance(page_number=10),
    )
    
    assert evidence.context_before == "In Q3 2023, I "
    assert evidence.context_after == " using OAuth 2.0 and JWT tokens."
    assert evidence.text_snippet == "implemented the authentication system"


def test_claim_with_evidence_type():
    """Test Claim with enhanced metadata."""
    claim = Claim(
        statement="Led development of microservices architecture",
        claim_type="project_contribution",
        keywords=["microservices", "architecture", "leadership"],
        confidence=0.85,
    )
    
    assert claim.claim_type == "project_contribution"
    assert len(claim.keywords) == 3
    assert "microservices" in claim.keywords


def test_claim_get_evidence_summary():
    """Test getting evidence summary for a claim."""
    doc_id = uuid4()
    
    # Create evidence with provenance
    evidence1 = Evidence(
        document_id=doc_id,
        source_type=SourceType.PDF,
        location="page 5",
        text_snippet="Text 1",
        provenance=Provenance(page_number=5),
    )
    
    evidence2 = Evidence(
        document_id=doc_id,
        source_type=SourceType.PPTX,
        location="slide 3",
        text_snippet="Text 2",
        provenance=Provenance(slide_number=3, slide_title="Architecture"),
    )
    
    evidence3 = Evidence(
        document_id=doc_id,
        source_type=SourceType.CODE,
        location="auth.py:42",
        text_snippet="Text 3",
        provenance=Provenance(file_path="auth.py", line_number=42),
    )
    
    # Create claim linked to evidence
    claim = Claim(
        statement="I built the auth system",
        evidence_ids=[evidence1.id, evidence2.id, evidence3.id],
    )
    
    summary = claim.get_evidence_summary([evidence1, evidence2, evidence3])
    
    assert "page 5" in summary
    assert "slide 3" in summary
    assert "auth.py:42" in summary


def test_claim_evidence_summary_no_evidence():
    """Test evidence summary when no evidence exists."""
    claim = Claim(
        statement="I built something",
        evidence_ids=[],
    )
    
    summary = claim.get_evidence_summary([])
    assert summary == "No evidence"


def test_claim_evidence_summary_limit():
    """Test evidence summary limits to first 3 sources."""
    doc_id = uuid4()
    
    # Create 5 evidence items
    evidence_list = []
    for i in range(5):
        evidence = Evidence(
            document_id=doc_id,
            source_type=SourceType.PDF,
            location=f"page {i+1}",
            text_snippet=f"Text {i+1}",
            provenance=Provenance(page_number=i + 1),
        )
        evidence_list.append(evidence)
    
    claim = Claim(
        statement="Test claim",
        evidence_ids=[e.id for e in evidence_list],
    )
    
    summary = claim.get_evidence_summary(evidence_list)
    
    # Should only show first 3
    assert summary.count("page") == 3
    assert "page 1" in summary
    assert "page 2" in summary
    assert "page 3" in summary


def test_source_type_code():
    """Test new CODE source type."""
    evidence = Evidence(
        document_id=uuid4(),
        source_type=SourceType.CODE,
        location="main.py:1",
        text_snippet="import sys",
    )
    
    assert evidence.source_type == SourceType.CODE


def test_source_type_markdown():
    """Test new MARKDOWN source type."""
    evidence = Evidence(
        document_id=uuid4(),
        source_type=SourceType.MARKDOWN,
        location="README.md:10",
        text_snippet="## Installation",
    )
    
    assert evidence.source_type == SourceType.MARKDOWN
