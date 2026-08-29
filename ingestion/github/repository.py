from io import BytesIO
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

import httpx

from knowledge.project_model.models import Document, SourceType


class RepositoryIngestionError(RuntimeError):
    """Raised when a GitHub repository cannot be safely imported."""


TEXT_SUFFIXES = {
    ".c", ".cpp", ".css", ".go", ".html", ".java", ".js", ".json", ".md",
    ".py", ".rs", ".sql", ".ts", ".tsx", ".txt", ".yaml", ".yml",
}


def parse_github_url(repository_url: str) -> tuple[str, str]:
    parsed = urlparse(repository_url)
    parts = [part for part in parsed.path.split("/") if part]
    if parsed.scheme != "https" or parsed.netloc.lower() != "github.com" or len(parts) != 2:
        raise RepositoryIngestionError("Use a public GitHub URL like https://github.com/owner/repo")
    owner, repository = parts
    repository = repository.removesuffix(".git")
    if not owner or not repository:
        raise RepositoryIngestionError("GitHub owner and repository are required")
    return owner, repository


async def import_repository(
    repository_url: str,
    storage_path: Path,
    max_files: int,
    max_download_bytes: int,
    timeout_seconds: float,
    client: httpx.AsyncClient | None = None,
) -> Document:
    owner, repository = parse_github_url(repository_url)
    archive_url = f"https://github.com/{owner}/{repository}/archive/refs/heads/main.zip"
    owns_client = client is None
    client = client or httpx.AsyncClient(timeout=timeout_seconds, follow_redirects=True)
    try:
        response = await client.get(archive_url)
        if response.status_code == 404:
            archive_url = f"https://github.com/{owner}/{repository}/archive/refs/heads/master.zip"
            response = await client.get(archive_url)
        response.raise_for_status()
        if len(response.content) > max_download_bytes:
            raise RepositoryIngestionError("GitHub archive exceeds the download limit")
        markdown = _archive_to_markdown(response.content, max_files)
    except (httpx.HTTPError, BadZipFile) as exc:
        raise RepositoryIngestionError("GitHub repository download failed") from exc
    finally:
        if owns_client:
            await client.aclose()

    document_id = uuid4()
    storage_path.mkdir(parents=True, exist_ok=True)
    markdown_path = storage_path / f"{document_id}.md"
    markdown_path.write_text(markdown, encoding="utf-8")
    return Document(
        id=document_id,
        filename=f"{owner}-{repository}.github.md",
        markdown_path=str(markdown_path),
        source_type=SourceType.GITHUB,
    )


def _archive_to_markdown(content: bytes, max_files: int) -> str:
    sections: list[str] = []
    with ZipFile(BytesIO(content)) as archive:
        files = [info for info in archive.infolist() if not info.is_dir()]
        selected = [info for info in files if Path(info.filename).suffix.lower() in TEXT_SUFFIXES]
        if len(selected) > max_files:
            raise RepositoryIngestionError("GitHub repository contains too many text files")
        for info in selected:
            relative_path = "/".join(PurePosixPath(info.filename).parts[1:])
            if not relative_path:
                continue
            text = archive.read(info).decode("utf-8", errors="replace")
            sections.append(f"## {relative_path}\n\n```text\n{text}\n```")
    return "# GitHub Repository\n\n" + "\n\n".join(sections)