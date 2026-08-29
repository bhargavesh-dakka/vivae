from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID, uuid4

from markitdown import MarkItDown

from knowledge.project_model.models import Document, SourceType


class DocumentConversionError(RuntimeError):
    """Raised when MarkItDown cannot convert an uploaded document."""


def convert_to_markdown(
    content: bytes,
    filename: str,
    storage_path: Path,
    document_id: UUID | None = None,
) -> Document:
    suffix = Path(filename).suffix.lower()
    source_type = {
        ".pdf": SourceType.PDF,
        ".docx": SourceType.DOCX,
        ".pptx": SourceType.PPTX,
        ".txt": SourceType.TEXT,
        ".md": SourceType.TEXT,
    }.get(suffix)
    if source_type is None:
        raise DocumentConversionError(f"Unsupported document type: {suffix or 'none'}")

    document_id = document_id or uuid4()
    storage_path.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(suffix=suffix, dir=storage_path, delete=False) as source_file:
        source_file.write(content)
        source_path = Path(source_file.name)

    markdown_path = storage_path / f"{document_id}.md"
    try:
        result = MarkItDown().convert_local(str(source_path))
        markdown_path.write_text(result.text_content, encoding="utf-8")
    except Exception as exc:
        raise DocumentConversionError("Document conversion failed") from exc
    finally:
        source_path.unlink(missing_ok=True)

    return Document(
        id=document_id,
        filename=filename,
        markdown_path=str(markdown_path),
        source_type=source_type,
    )
