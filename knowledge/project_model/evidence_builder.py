"""Helper functions for building Evidence with provenance from various sources."""

from uuid import UUID

from knowledge.project_model.models import Evidence, Provenance, SourceType


class EvidenceBuilder:
    """Builder for creating Evidence with proper provenance."""

    @staticmethod
    def from_pdf(
        document_id: UUID,
        text_snippet: str,
        page_number: int,
        page_count: int | None = None,
        section_title: str | None = None,
        context_before: str = "",
        context_after: str = "",
        confidence: float = 1.0,
    ) -> Evidence:
        """Create Evidence from PDF with page provenance.

        Args:
            document_id: ID of source document
            text_snippet: Extracted text
            page_number: Page number (1-indexed)
            page_count: Total pages in PDF
            section_title: Section/heading title if available
            context_before: Text immediately before snippet
            context_after: Text immediately after snippet
            confidence: Confidence score 0.0-1.0

        Returns:
            Evidence with PDF provenance
        """
        return Evidence(
            document_id=document_id,
            source_type=SourceType.PDF,
            location=f"page {page_number}",
            text_snippet=text_snippet,
            provenance=Provenance(
                page_number=page_number,
                page_count=page_count,
                section_title=section_title,
            ),
            context_before=context_before,
            context_after=context_after,
            confidence=confidence,
        )

    @staticmethod
    def from_pptx(
        document_id: UUID,
        text_snippet: str,
        slide_number: int,
        slide_title: str | None = None,
        slide_count: int | None = None,
        context_before: str = "",
        context_after: str = "",
        confidence: float = 1.0,
    ) -> Evidence:
        """Create Evidence from PowerPoint with slide provenance.

        Args:
            document_id: ID of source document
            text_snippet: Extracted text
            slide_number: Slide number (1-indexed)
            slide_title: Title of the slide
            slide_count: Total slides in presentation
            context_before: Text immediately before snippet
            context_after: Text immediately after snippet
            confidence: Confidence score 0.0-1.0

        Returns:
            Evidence with PPTX provenance
        """
        location = f"slide {slide_number}"
        if slide_title:
            location += f": {slide_title}"

        return Evidence(
            document_id=document_id,
            source_type=SourceType.PPTX,
            location=location,
            text_snippet=text_snippet,
            provenance=Provenance(
                slide_number=slide_number,
                slide_title=slide_title,
                slide_count=slide_count,
            ),
            context_before=context_before,
            context_after=context_after,
            confidence=confidence,
        )

    @staticmethod
    def from_code(
        document_id: UUID,
        text_snippet: str,
        file_path: str,
        line_number: int,
        line_end: int | None = None,
        function_name: str | None = None,
        class_name: str | None = None,
        context_before: str = "",
        context_after: str = "",
        confidence: float = 1.0,
    ) -> Evidence:
        """Create Evidence from code file with line provenance.

        Args:
            document_id: ID of source document
            text_snippet: Code snippet
            file_path: Path to source file
            line_number: Starting line number (1-indexed)
            line_end: Ending line number for multi-line spans
            function_name: Name of containing function
            class_name: Name of containing class
            context_before: Code immediately before snippet
            context_after: Code immediately after snippet
            confidence: Confidence score 0.0-1.0

        Returns:
            Evidence with code provenance
        """
        location = f"{file_path}:{line_number}"
        if line_end and line_end != line_number:
            location += f"-{line_end}"

        return Evidence(
            document_id=document_id,
            source_type=SourceType.CODE,
            location=location,
            text_snippet=text_snippet,
            provenance=Provenance(
                file_path=file_path,
                line_number=line_number,
                line_end=line_end,
                function_name=function_name,
                class_name=class_name,
            ),
            context_before=context_before,
            context_after=context_after,
            confidence=confidence,
        )

    @staticmethod
    def from_docx(
        document_id: UUID,
        text_snippet: str,
        page_number: int | None = None,
        section_title: str | None = None,
        section_level: int | None = None,
        context_before: str = "",
        context_after: str = "",
        confidence: float = 1.0,
    ) -> Evidence:
        """Create Evidence from Word document.

        Args:
            document_id: ID of source document
            text_snippet: Extracted text
            page_number: Page number if available
            section_title: Section heading
            section_level: Heading level (1-6)
            context_before: Text immediately before snippet
            context_after: Text immediately after snippet
            confidence: Confidence score 0.0-1.0

        Returns:
            Evidence with DOCX provenance
        """
        location = "document"
        if page_number:
            location = f"page {page_number}"
        elif section_title:
            location = f"section: {section_title}"

        return Evidence(
            document_id=document_id,
            source_type=SourceType.DOCX,
            location=location,
            text_snippet=text_snippet,
            provenance=Provenance(
                page_number=page_number,
                section_title=section_title,
                section_level=section_level,
            ),
            context_before=context_before,
            context_after=context_after,
            confidence=confidence,
        )

    @staticmethod
    def from_markdown(
        document_id: UUID,
        text_snippet: str,
        file_path: str,
        line_number: int | None = None,
        section_title: str | None = None,
        section_level: int | None = None,
        context_before: str = "",
        context_after: str = "",
        confidence: float = 1.0,
    ) -> Evidence:
        """Create Evidence from Markdown file.

        Args:
            document_id: ID of source document
            text_snippet: Extracted text
            file_path: Path to markdown file
            line_number: Line number if available
            section_title: Section heading
            section_level: Heading level (1-6)
            context_before: Text immediately before snippet
            context_after: Text immediately after snippet
            confidence: Confidence score 0.0-1.0

        Returns:
            Evidence with Markdown provenance
        """
        location = file_path
        if line_number:
            location += f":{line_number}"
        elif section_title:
            location += f" > {section_title}"

        return Evidence(
            document_id=document_id,
            source_type=SourceType.MARKDOWN,
            location=location,
            text_snippet=text_snippet,
            provenance=Provenance(
                file_path=file_path,
                line_number=line_number,
                section_title=section_title,
                section_level=section_level,
            ),
            context_before=context_before,
            context_after=context_after,
            confidence=confidence,
        )
