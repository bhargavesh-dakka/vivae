"""Enhanced document converter that preserves page/slide/line metadata."""

import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID, uuid4

from markitdown import MarkItDown

from knowledge.project_model.models import Document, SourceType


class DocumentConversionError(RuntimeError):
    """Raised when document conversion fails."""


class EnhancedDocumentMetadata:
    """Metadata extracted during document conversion."""

    def __init__(self):
        self.page_breaks: list[int] = []  # Line numbers where pages break
        self.page_count: int = 0
        self.slide_breaks: list[tuple[int, str]] = []  # (line_number, slide_title)
        self.slide_count: int = 0
        self.sections: list[tuple[int, str, int]] = []  # (line_number, title, level)
        self.total_lines: int = 0


def convert_with_metadata(
    content: bytes,
    filename: str,
    storage_path: Path,
    document_id: UUID | None = None,
) -> tuple[Document, EnhancedDocumentMetadata]:
    """Convert document to markdown while preserving structural metadata.

    Args:
        content: Document content as bytes
        filename: Original filename
        storage_path: Path to store converted markdown
        document_id: Optional document ID

    Returns:
        Tuple of (Document, EnhancedDocumentMetadata)

    Raises:
        DocumentConversionError: If conversion fails
    """
    suffix = Path(filename).suffix.lower()
    source_type = {
        ".pdf": SourceType.PDF,
        ".docx": SourceType.DOCX,
        ".pptx": SourceType.PPTX,
        ".txt": SourceType.TEXT,
        ".md": SourceType.MARKDOWN,
    }.get(suffix)
    
    if source_type is None:
        raise DocumentConversionError(f"Unsupported document type: {suffix or 'none'}")

    document_id = document_id or uuid4()
    storage_path.mkdir(parents=True, exist_ok=True)
    
    # Write temporary file
    with NamedTemporaryFile(suffix=suffix, dir=storage_path, delete=False) as source_file:
        source_file.write(content)
        source_path = Path(source_file.name)

    markdown_path = storage_path / f"{document_id}.md"
    metadata = EnhancedDocumentMetadata()
    
    try:
        # Convert using MarkItDown
        result = MarkItDown().convert_local(str(source_path))
        markdown_text = result.text_content
        
        # Post-process to extract metadata
        if source_type == SourceType.PDF:
            markdown_text, metadata = _process_pdf_metadata(markdown_text)
        elif source_type == SourceType.PPTX:
            markdown_text, metadata = _process_pptx_metadata(markdown_text)
        elif source_type == SourceType.DOCX:
            markdown_text, metadata = _process_docx_metadata(markdown_text)
        
        metadata.total_lines = markdown_text.count("\n") + 1
        
        # Write markdown with metadata markers
        markdown_path.write_text(markdown_text, encoding="utf-8")
        
    except Exception as exc:
        raise DocumentConversionError("Document conversion failed") from exc
    finally:
        source_path.unlink(missing_ok=True)

    return (
        Document(
            id=document_id,
            filename=filename,
            markdown_path=str(markdown_path),
            source_type=source_type,
        ),
        metadata,
    )


def _process_pdf_metadata(markdown_text: str) -> tuple[str, EnhancedDocumentMetadata]:
    """Extract page breaks and structure from PDF markdown.

    MarkItDown doesn't preserve page breaks explicitly, so we use heuristics:
    - Look for page markers if present
    - Track section headings as structural markers
    
    Args:
        markdown_text: Converted markdown

    Returns:
        Tuple of (processed_markdown, metadata)
    """
    metadata = EnhancedDocumentMetadata()
    lines = markdown_text.split("\n")
    processed_lines = []
    current_line = 0
    
    # Pattern to detect explicit page markers (if MarkItDown adds them)
    page_marker_pattern = re.compile(r"^---\s*Page\s+(\d+)\s*---$", re.IGNORECASE)
    
    # Track headings as section markers
    heading_pattern = re.compile(r"^(#{1,6})\s+(.+)$")
    
    for i, line in enumerate(lines):
        # Check for page markers
        page_match = page_marker_pattern.match(line)
        if page_match:
            page_num = int(page_match.group(1))
            metadata.page_breaks.append(current_line)
            metadata.page_count = max(metadata.page_count, page_num)
            # Add invisible marker for later reference
            processed_lines.append(f"<!-- PAGE {page_num} -->")
            current_line += 1
            continue
        
        # Check for section headings
        heading_match = heading_pattern.match(line)
        if heading_match:
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()
            metadata.sections.append((current_line, title, level))
        
        processed_lines.append(line)
        current_line += 1
    
    # If no explicit page markers found, estimate page breaks
    # (approximately every 50 lines, adjust based on typical page density)
    if not metadata.page_breaks:
        estimated_page_length = 50
        for i in range(0, len(processed_lines), estimated_page_length):
            metadata.page_breaks.append(i)
        metadata.page_count = len(metadata.page_breaks)
    
    return "\n".join(processed_lines), metadata


def _process_pptx_metadata(markdown_text: str) -> tuple[str, EnhancedDocumentMetadata]:
    """Extract slide breaks and titles from PowerPoint markdown.

    MarkItDown typically converts each slide to a section with heading.
    
    Args:
        markdown_text: Converted markdown

    Returns:
        Tuple of (processed_markdown, metadata)
    """
    metadata = EnhancedDocumentMetadata()
    lines = markdown_text.split("\n")
    processed_lines = []
    current_line = 0
    current_slide = 0

    # Pattern for slide headings (usually H1 or H2)
    slide_heading_pattern = re.compile(r"^(#{1,2})\s+(.+)$")
    # Pattern for slide separator (often horizontal rule)
    slide_separator_pattern = re.compile(r"^-{3,}$")

    # If the document starts with plain content (not a heading), treat it as slide 1
    # so that separator-delimited decks count correctly (3 sections = 3 slides).
    first_non_blank = next(
        (line for line in lines if line.strip()),
        None,
    )
    starts_with_plain_content = first_non_blank is not None and not slide_heading_pattern.match(
        first_non_blank
    ) and not slide_separator_pattern.match(first_non_blank)

    if starts_with_plain_content:
        current_slide = 1
        metadata.slide_breaks.append((0, "Slide 1"))
        metadata.slide_count = 1

    for i, line in enumerate(lines):
        # Check for slide heading
        heading_match = slide_heading_pattern.match(line)
        if heading_match and heading_match.group(1) in ("#", "##"):
            current_slide += 1
            title = heading_match.group(2).strip()
            metadata.slide_breaks.append((current_line, title))
            metadata.slide_count = current_slide
            # Add slide marker
            processed_lines.append(f"<!-- SLIDE {current_slide}: {title} -->")
            processed_lines.append(line)
            current_line += 2
            continue

        # Check for slide separator
        if slide_separator_pattern.match(line):
            if not metadata.slide_breaks or metadata.slide_breaks[-1][0] != current_line:
                current_slide += 1
                metadata.slide_breaks.append((current_line, f"Slide {current_slide}"))
                metadata.slide_count = current_slide
                processed_lines.append(f"<!-- SLIDE {current_slide} -->")
            processed_lines.append(line)
            current_line += 2
            continue

        processed_lines.append(line)
        current_line += 1

    return "\n".join(processed_lines), metadata


def _process_docx_metadata(markdown_text: str) -> tuple[str, EnhancedDocumentMetadata]:
    """Extract section structure from Word document markdown.

    Args:
        markdown_text: Converted markdown

    Returns:
        Tuple of (processed_markdown, metadata)
    """
    metadata = EnhancedDocumentMetadata()
    lines = markdown_text.split("\n")
    
    # Track headings
    heading_pattern = re.compile(r"^(#{1,6})\s+(.+)$")
    
    for i, line in enumerate(lines):
        heading_match = heading_pattern.match(line)
        if heading_match:
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()
            metadata.sections.append((i, title, level))
    
    # Estimate page breaks (Word documents)
    # Approximately 40 lines per page
    estimated_page_length = 40
    for i in range(0, len(lines), estimated_page_length):
        metadata.page_breaks.append(i)
    metadata.page_count = len(metadata.page_breaks)
    
    return markdown_text, metadata


def find_line_metadata(
    markdown_path: Path,
    metadata: EnhancedDocumentMetadata,
    line_number: int,
) -> dict[str, any]:
    """Find metadata for a specific line in the document.

    Args:
        markdown_path: Path to markdown file
        metadata: Document metadata
        line_number: Line number to look up (1-indexed)

    Returns:
        Dictionary with page_number, slide_number, section_title, etc.
    """
    result = {}
    
    # Find page number
    if metadata.page_breaks:
        page_num = 1
        for i, break_line in enumerate(metadata.page_breaks):
            if line_number > break_line:
                page_num = i + 1
        result["page_number"] = min(page_num, metadata.page_count)
        result["page_count"] = metadata.page_count
    
    # Find slide number
    if metadata.slide_breaks:
        slide_num = None
        slide_title = None
        for i, (break_line, title) in enumerate(metadata.slide_breaks):
            if line_number >= break_line:
                slide_num = i + 1
                slide_title = title
        if slide_num:
            result["slide_number"] = slide_num
            result["slide_title"] = slide_title
            result["slide_count"] = metadata.slide_count
    
    # Find section
    if metadata.sections:
        current_section = None
        for section_line, title, level in metadata.sections:
            if line_number >= section_line:
                current_section = (title, level)
        if current_section:
            result["section_title"] = current_section[0]
            result["section_level"] = current_section[1]
    
    return result
