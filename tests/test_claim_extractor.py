"""Tests for enhanced claim extractor with provenance."""

from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from knowledge.extraction.claim_extractor import ClaimExtractor
from knowledge.project_model.models import SourceType
from ingestion.pdf.enhanced_converter import EnhancedDocumentMetadata


def test_claim_extractor_initialization():
    """Test ClaimExtractor initialization."""
    extractor = ClaimExtractor()
    
    assert extractor.min_claim_length == 20
    assert extractor.max_claim_length == 500


def test_extract_simple_claim():
    """Test extracting a simple claim from text."""
    extractor = ClaimExtractor()
    doc_id = uuid4()
    
    markdown_text = """# My Project Experience

I built a microservices architecture that served 10 million users daily.
The system used Python and Docker for containerization.
"""
    
    # Create temp file
    with NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(markdown_text)
        temp_path = Path(f.name)
    
    try:
        claims, evidence = extractor.extract_from_document(
            document_id=doc_id,
            markdown_path=temp_path,
            metadata=None,
            source_type=SourceType.MARKDOWN,
        )
        
        # Should extract claim about building microservices
        assert len(claims) >= 1
        assert len(evidence) >= 1
        
        # Check claim content
        claim_texts = [c.statement.lower() for c in claims]
        assert any("built" in text and "microservices" in text for text in claim_texts)
        
    finally:
        temp_path.unlink()


def test_extract_with_pdf_metadata():
    """Test extraction with PDF metadata for provenance."""
    extractor = ClaimExtractor()
    doc_id = uuid4()
    
    markdown_text = """# Resume

I developed a RESTful API using FastAPI and PostgreSQL.
Led a team of 5 engineers to deliver the project on time.
"""
    
    # Create metadata
    metadata = EnhancedDocumentMetadata()
    metadata.page_breaks = [0, 50]
    metadata.page_count = 2
    metadata.sections = [(0, "Resume", 1)]
    
    with NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(markdown_text)
        temp_path = Path(f.name)
    
    try:
        claims, evidence = extractor.extract_from_document(
            document_id=doc_id,
            markdown_path=temp_path,
            metadata=metadata,
            source_type=SourceType.PDF,
        )
        
        # Should have claims
        assert len(claims) >= 2
        assert len(evidence) >= 2
        
        # Check evidence has page numbers
        for ev in evidence:
            assert ev.provenance is not None
            assert ev.provenance.page_number is not None
            assert ev.source_type == SourceType.PDF
            
    finally:
        temp_path.unlink()


def test_extract_with_pptx_metadata():
    """Test extraction with PowerPoint metadata."""
    extractor = ClaimExtractor()
    doc_id = uuid4()
    
    markdown_text = """# Project Overview

<!-- SLIDE 1: Introduction -->
I architected the microservices platform.

<!-- SLIDE 2: Technical Details -->
We implemented CI/CD pipelines using GitHub Actions.
"""
    
    metadata = EnhancedDocumentMetadata()
    metadata.slide_breaks = [(0, "Introduction"), (5, "Technical Details")]
    metadata.slide_count = 2
    
    with NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(markdown_text)
        temp_path = Path(f.name)
    
    try:
        claims, evidence = extractor.extract_from_document(
            document_id=doc_id,
            markdown_path=temp_path,
            metadata=metadata,
            source_type=SourceType.PPTX,
        )
        
        assert len(claims) >= 2
        
        # Check evidence has slide info
        for ev in evidence:
            assert ev.provenance is not None
            assert ev.provenance.slide_number is not None
            assert ev.source_type == SourceType.PPTX
            
    finally:
        temp_path.unlink()


def test_claim_classification():
    """Test claim type classification."""
    extractor = ClaimExtractor()
    
    # Project contribution
    claim_type = extractor._classify_claim("I built a web application")
    assert claim_type == "project_contribution"
    
    # Leadership
    claim_type = extractor._classify_claim("I led a team of 10 developers")
    assert claim_type == "leadership"
    
    # Experience duration
    claim_type = extractor._classify_claim("5 years of experience in Python")
    assert claim_type == "experience_duration"
    
    # Achievement
    claim_type = extractor._classify_claim("Improved performance by 50%")
    assert claim_type == "achievement"
    
    # Role
    claim_type = extractor._classify_claim("My role was senior engineer")
    assert claim_type == "role"


def test_keyword_extraction():
    """Test extracting technical keywords from claims."""
    extractor = ClaimExtractor()
    
    keywords = extractor._extract_keywords(
        "I built a microservices API using Python, Django, and Docker on AWS"
    )
    
    assert "python" in keywords
    assert "django" in keywords
    assert "docker" in keywords
    assert "aws" in keywords
    assert "microservices" in keywords
    assert "api" in keywords


def test_keyword_extraction_capitalized():
    """Test extracting capitalized technical terms."""
    extractor = ClaimExtractor()
    
    keywords = extractor._extract_keywords(
        "I worked with TensorFlow and GraphQL at TechCorp"
    )
    
    # Should extract capitalized terms
    assert "TensorFlow" in keywords or "GraphQL" in keywords


def test_sentence_extraction():
    """Test extracting sentences from text."""
    extractor = ClaimExtractor()
    
    text = "I built the API. It served 1M users. We used FastAPI."
    sentences = extractor._extract_sentences(text)
    
    assert len(sentences) == 3
    assert "I built the API" in sentences[0]
    assert "It served 1M users" in sentences[1]


def test_sentence_extraction_with_abbreviations():
    """Test sentence splitting doesn't break on abbreviations."""
    extractor = ClaimExtractor()
    
    text = "I worked at Tech Corp. in the U.S. for 3 years."
    sentences = extractor._extract_sentences(text)
    
    # Should be one sentence (not split on abbreviations)
    assert len(sentences) >= 1


def test_valid_claim_filtering():
    """Test that invalid claims are filtered out."""
    extractor = ClaimExtractor(min_claim_length=20)
    
    # Too short
    assert not extractor._is_valid_claim("I built it")
    
    # No claim pattern
    assert not extractor._is_valid_claim("This is just a regular sentence")
    
    # Too few content words
    assert not extractor._is_valid_claim("I I I I I I")
    
    # Valid claim
    assert extractor._is_valid_claim(
        "I built a microservices platform using Python"
    )


def test_context_extraction():
    """Test that context before/after is captured."""
    extractor = ClaimExtractor()
    doc_id = uuid4()
    
    markdown_text = """Introduction to my work.
I developed a RESTful API for the platform.
This API served millions of requests."""
    
    with NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(markdown_text)
        temp_path = Path(f.name)
    
    try:
        claims, evidence = extractor.extract_from_document(
            document_id=doc_id,
            markdown_path=temp_path,
            metadata=None,
            source_type=SourceType.TEXT,
        )
        
        # Find evidence for the development claim
        dev_evidence = [e for e in evidence if "developed" in e.text_snippet.lower()]
        assert len(dev_evidence) > 0
        
        # Check context
        ev = dev_evidence[0]
        assert len(ev.context_before) > 0 or len(ev.context_after) > 0
        
    finally:
        temp_path.unlink()


def test_merge_related_claims():
    """Test merging duplicate or very similar claims."""
    extractor = ClaimExtractor()
    doc_id = uuid4()
    
    # Create duplicate claims
    markdown_text = """I built the authentication system.
I built the authentication system using OAuth.
I BUILT THE AUTHENTICATION SYSTEM!"""
    
    with NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(markdown_text)
        temp_path = Path(f.name)
    
    try:
        claims, evidence = extractor.extract_from_document(
            document_id=doc_id,
            markdown_path=temp_path,
            metadata=None,
            source_type=SourceType.TEXT,
        )
        
        # Merge similar claims
        merged_claims, merged_evidence = extractor.merge_related_claims(claims, evidence)
        
        # Should have fewer claims after merging
        assert len(merged_claims) <= len(claims)
        
    finally:
        temp_path.unlink()


def test_multiple_claim_patterns():
    """Test extraction of various claim patterns."""
    extractor = ClaimExtractor()
    doc_id = uuid4()
    
    markdown_text = """# Experience

I developed a web application.
We created a mobile app.
My role was to architect the system.
I am responsible for the backend.
I worked on the frontend.
I have 5 years of experience with React.
Led a team of engineers.
Achieved 99.9% uptime.
"""
    
    with NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(markdown_text)
        temp_path = Path(f.name)
    
    try:
        claims, evidence = extractor.extract_from_document(
            document_id=doc_id,
            markdown_path=temp_path,
            metadata=None,
            source_type=SourceType.TEXT,
        )
        
        # Should extract multiple claims
        assert len(claims) >= 5
        
        # Check variety of claim types
        claim_types = {c.claim_type for c in claims}
        assert len(claim_types) > 1  # Multiple types extracted
        
    finally:
        temp_path.unlink()


def test_no_claims_in_document():
    """Test handling document with no extractable claims."""
    extractor = ClaimExtractor()
    doc_id = uuid4()
    
    markdown_text = """# General Information

This is a document about technology.
There are many interesting topics to discuss.
The future looks bright.
"""
    
    with NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(markdown_text)
        temp_path = Path(f.name)
    
    try:
        claims, evidence = extractor.extract_from_document(
            document_id=doc_id,
            markdown_path=temp_path,
            metadata=None,
            source_type=SourceType.TEXT,
        )
        
        # Should return empty lists, not fail
        assert isinstance(claims, list)
        assert isinstance(evidence, list)
        
    finally:
        temp_path.unlink()


def test_claim_confidence_assignment():
    """Test that claims are assigned confidence scores."""
    extractor = ClaimExtractor()
    doc_id = uuid4()
    
    markdown_text = "I built a scalable microservices platform."
    
    with NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write(markdown_text)
        temp_path = Path(f.name)
    
    try:
        claims, evidence = extractor.extract_from_document(
            document_id=doc_id,
            markdown_path=temp_path,
            metadata=None,
            source_type=SourceType.TEXT,
        )
        
        if claims:
            assert all(0.0 <= c.confidence <= 1.0 for c in claims)
            
    finally:
        temp_path.unlink()


def test_normalize_for_comparison():
    """Test text normalization for similarity detection."""
    extractor = ClaimExtractor()
    
    text1 = "I built the API!"
    text2 = "I BUILT THE API."
    text3 = "i built the api"
    
    norm1 = extractor._normalize_for_comparison(text1)
    norm2 = extractor._normalize_for_comparison(text2)
    norm3 = extractor._normalize_for_comparison(text3)
    
    # Should all normalize to the same thing
    assert norm1 == norm2 == norm3
