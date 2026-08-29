"""Tests for enhanced document converter with metadata."""

from pathlib import Path

import pytest

from ingestion.pdf.enhanced_converter import (
    _process_pdf_metadata,
    _process_pptx_metadata,
    _process_docx_metadata,
    find_line_metadata,
    EnhancedDocumentMetadata,
)


def test_process_pdf_with_explicit_markers():
    """Test PDF processing with explicit page markers."""
    markdown = """# Document Title

--- Page 1 ---
This is page one content.

--- Page 2 ---
This is page two content.

--- Page 3 ---
This is page three content.
"""
    
    processed, metadata = _process_pdf_metadata(markdown)
    
    assert metadata.page_count == 3
    assert len(metadata.page_breaks) == 3
    assert "<!-- PAGE 1 -->" in processed
    assert "<!-- PAGE 2 -->" in processed


def test_process_pdf_with_headings():
    """Test PDF processing tracks section headings."""
    markdown = """# Introduction

This is the introduction.

## Background

Some background information.

### Technical Details

Detailed technical content.
"""
    
    processed, metadata = _process_pdf_metadata(markdown)
    
    assert len(metadata.sections) == 3
    assert metadata.sections[0][1] == "Introduction"
    assert metadata.sections[0][2] == 1  # H1
    assert metadata.sections[1][1] == "Background"
    assert metadata.sections[1][2] == 2  # H2
    assert metadata.sections[2][1] == "Technical Details"
    assert metadata.sections[2][2] == 3  # H3


def test_process_pdf_estimated_pages():
    """Test PDF page estimation when no explicit markers."""
    # Create long document (> 50 lines)
    lines = ["Line content"] * 120
    markdown = "\n".join(lines)
    
    processed, metadata = _process_pdf_metadata(markdown)
    
    # Should estimate page breaks
    assert metadata.page_count > 0
    assert len(metadata.page_breaks) > 1


def test_process_pptx_with_headings():
    """Test PowerPoint processing with slide headings."""
    markdown = """# Introduction Slide

Welcome to the presentation.

## Architecture Overview

System architecture diagram.

---

# Implementation Details

Technical implementation.
"""
    
    processed, metadata = _process_pptx_metadata(markdown)
    
    assert metadata.slide_count >= 2
    assert len(metadata.slide_breaks) >= 2
    assert "<!-- SLIDE 1: Introduction Slide -->" in processed
    assert any("Architecture Overview" in title for _, title in metadata.slide_breaks)


def test_process_pptx_with_separators():
    """Test PowerPoint processing with horizontal rule separators."""
    markdown = """Content of first slide.

---

Content of second slide.

---

Content of third slide.
"""
    
    processed, metadata = _process_pptx_metadata(markdown)
    
    assert metadata.slide_count == 3
    assert len(metadata.slide_breaks) == 3


def test_process_docx_with_sections():
    """Test Word document processing with sections."""
    markdown = """# Executive Summary

This is the summary.

## Technical Background

Technical details here.

### Implementation

Implementation specifics.

## Results

Results section.
"""
    
    processed, metadata = _process_docx_metadata(markdown)
    
    assert len(metadata.sections) == 4
    assert metadata.sections[0][1] == "Executive Summary"
    assert metadata.sections[3][1] == "Results"


def test_process_docx_page_estimation():
    """Test Word document page estimation."""
    # Create document with ~100 lines
    lines = ["Content line"] * 100
    markdown = "\n".join(lines)
    
    processed, metadata = _process_docx_metadata(markdown)
    
    # Should estimate ~2-3 pages (40 lines per page)
    assert metadata.page_count >= 2
    assert len(metadata.page_breaks) >= 2


def test_find_line_metadata_page():
    """Test finding page number for a line."""
    metadata = EnhancedDocumentMetadata()
    metadata.page_breaks = [0, 50, 100]
    metadata.page_count = 3
    
    # Line 25 should be on page 1
    result = find_line_metadata(Path("test.md"), metadata, 25)
    assert result["page_number"] == 1
    
    # Line 75 should be on page 2
    result = find_line_metadata(Path("test.md"), metadata, 75)
    assert result["page_number"] == 2
    
    # Line 125 should be on page 3
    result = find_line_metadata(Path("test.md"), metadata, 125)
    assert result["page_number"] == 3


def test_find_line_metadata_slide():
    """Test finding slide number for a line."""
    metadata = EnhancedDocumentMetadata()
    metadata.slide_breaks = [
        (0, "Introduction"),
        (20, "Architecture"),
        (40, "Implementation"),
    ]
    metadata.slide_count = 3
    
    # Line 5 should be on slide 1
    result = find_line_metadata(Path("test.md"), metadata, 5)
    assert result["slide_number"] == 1
    assert result["slide_title"] == "Introduction"
    
    # Line 35 should be on slide 2
    result = find_line_metadata(Path("test.md"), metadata, 35)
    assert result["slide_number"] == 2
    assert result["slide_title"] == "Architecture"


def test_find_line_metadata_section():
    """Test finding section for a line."""
    metadata = EnhancedDocumentMetadata()
    metadata.sections = [
        (0, "Introduction", 1),
        (20, "Background", 2),
        (50, "Methods", 2),
    ]
    
    # Line 10 should be in Introduction
    result = find_line_metadata(Path("test.md"), metadata, 10)
    assert result["section_title"] == "Introduction"
    assert result["section_level"] == 1
    
    # Line 35 should be in Background
    result = find_line_metadata(Path("test.md"), metadata, 35)
    assert result["section_title"] == "Background"
    assert result["section_level"] == 2
    
    # Line 60 should be in Methods
    result = find_line_metadata(Path("test.md"), metadata, 60)
    assert result["section_title"] == "Methods"


def test_find_line_metadata_combined():
    """Test finding multiple metadata types for a line."""
    metadata = EnhancedDocumentMetadata()
    metadata.page_breaks = [0, 50, 100]
    metadata.page_count = 3
    metadata.sections = [
        (0, "Chapter 1", 1),
        (40, "Chapter 2", 1),
    ]
    
    result = find_line_metadata(Path("test.md"), metadata, 60)
    
    # Should find both page and section
    assert result["page_number"] == 2
    assert result["section_title"] == "Chapter 2"


def test_enhanced_metadata_initialization():
    """Test EnhancedDocumentMetadata initialization."""
    metadata = EnhancedDocumentMetadata()
    
    assert metadata.page_breaks == []
    assert metadata.page_count == 0
    assert metadata.slide_breaks == []
    assert metadata.slide_count == 0
    assert metadata.sections == []
    assert metadata.total_lines == 0


def test_pptx_slide_title_extraction():
    """Test that slide titles are properly extracted."""
    markdown = """# Microservices Architecture

Our system uses a microservices approach.

## Key Benefits

- Scalability
- Maintainability
"""
    
    processed, metadata = _process_pptx_metadata(markdown)
    
    # Should extract slide titles from headings
    titles = [title for _, title in metadata.slide_breaks]
    assert "Microservices Architecture" in titles
    assert any("Benefits" in title for title in titles)


def test_empty_document():
    """Test processing empty document."""
    markdown = ""
    
    processed, metadata = _process_pdf_metadata(markdown)
    
    assert metadata.total_lines == 0 or metadata.total_lines == 1
    assert processed == ""


def test_single_line_document():
    """Test processing single-line document."""
    markdown = "Single line of text"
    
    processed, metadata = _process_pdf_metadata(markdown)
    
    assert processed == markdown
    assert metadata.page_count >= 0
