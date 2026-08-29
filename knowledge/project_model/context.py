import re
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from knowledge.project_model.models import Claim, Evidence, Project, SourceType
from knowledge.project_model.ownership import ProjectOwnership


class KnowledgeContextRequest(BaseModel):
    project_name: str = Field(min_length=1, max_length=200)
    markdown: str = Field(min_length=1)
    document_id: UUID = Field(default_factory=uuid4)
    # Enhanced v0.3: Optional code and ownership data
    project_ownership: ProjectOwnership | None = None


class KnowledgeContext(BaseModel):
    project: Project
    model_context: str
    sections: list[str]
    uncertainties: list[str]
    # Enhanced v0.3: Code structure summary
    code_summary: str = ""


def build_knowledge_context(request: KnowledgeContextRequest) -> KnowledgeContext:
    sections = _headings(request.markdown)
    summary = _summary(request.markdown)
    evidence = Evidence(
        document_id=request.document_id,
        source_type=SourceType.TEXT,
        location="converted-markdown",
        text_snippet=summary or request.markdown[:500],
    )
    claims = [
        Claim(
            statement=line,
            evidence_ids=[evidence.id],
            confidence=0.5,
        )
        for line in _claim_lines(request.markdown)
    ]
    project = Project(
        name=request.project_name,
        summary=summary,
        claims=claims,
        evidence=[evidence],
    )
    uncertainties = _uncertainties(request.markdown)
    
    # Enhanced v0.3: Build code summary if ownership data available
    code_summary = ""
    if request.project_ownership:
        code_summary = _build_code_summary(request.project_ownership)
    
    model_context = _render_context(
        project, sections, uncertainties, request.markdown, code_summary
    )
    return KnowledgeContext(
        project=project,
        model_context=model_context,
        sections=sections,
        uncertainties=uncertainties,
        code_summary=code_summary,
    )


def _headings(markdown: str) -> list[str]:
    return [match.group(1).strip() for match in re.finditer(r"^#{1,3}\s+(.+)$", markdown, re.MULTILINE)]


def _summary(markdown: str) -> str:
    project_heading = re.search(r"^#\s+(?!GitHub Repository$)(.+)$", markdown, re.MULTILINE)
    if project_heading:
        return project_heading.group(1).strip()[:1000]
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", markdown) if part.strip()]
    for paragraph in paragraphs:
        if not re.match(r"^(?:#|[-*]\s|\d+[.)]\s|```)", paragraph):
            return " ".join(paragraph.split())[:1000]
    return ""


def _claim_lines(markdown: str) -> list[str]:
    claims: list[str] = []
    for line in markdown.splitlines():
        cleaned = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", line).strip()
        if cleaned and (line.lstrip().startswith(('-', '*')) or re.match(r"^\d+[.)]\s", line.lstrip())):
            claims.append(cleaned[:500])
    return claims[:50]


def _uncertainties(markdown: str) -> list[str]:
    patterns = re.compile(r"\b(?:unknown|unclear| TBD|TODO|not specified|assumption)\b", re.IGNORECASE)
    return [
        re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", line).strip()
        for line in markdown.splitlines()
        if patterns.search(line)
    ][:20]


def _render_context(
    project: Project,
    sections: list[str],
    uncertainties: list[str],
    markdown: str,
    code_summary: str = "",
) -> str:
    lines = [f"# Project: {project.name}", f"Summary: {project.summary or 'Not specified'}"]
    if sections:
        lines.append("Sections: " + ", ".join(sections))
    if project.claims:
        lines.append("Claims:\n" + "\n".join(f"- {claim.statement}" for claim in project.claims))
    if uncertainties:
        lines.append("Uncertainties:\n" + "\n".join(f"- {item}" for item in uncertainties))
    
    # Enhanced v0.3: Include code structure summary
    if code_summary:
        lines.append("## Code Structure\n" + code_summary)
    
    lines.append("Source Markdown:\n" + markdown[:12000])
    return "\n\n".join(lines)



def _build_code_summary(ownership: ProjectOwnership) -> str:
    """Build a concise code structure summary for interviewer context.

    Args:
        ownership: ProjectOwnership with codebase and Git data

    Returns:
        Formatted code summary string
    """
    lines = []
    
    if not ownership.codebase:
        return ""
    
    # Repository info
    if ownership.repository_url:
        lines.append(f"Repository: {ownership.repository_url}")
    
    # Language distribution
    if ownership.codebase.languages:
        langs = ", ".join(
            f"{lang}({count})" for lang, count in ownership.codebase.languages.items()
        )
        lines.append(f"Languages: {langs}")
    
    # Key statistics
    lines.append(
        f"Files: {ownership.codebase.total_files}, "
        f"Lines: {ownership.codebase.total_lines:,}"
    )
    
    # Key modules
    if ownership.codebase.key_modules:
        modules = ", ".join(ownership.codebase.key_modules[:5])
        lines.append(f"Key modules: {modules}")
    
    # External dependencies
    if ownership.codebase.external_dependencies:
        deps = ", ".join(ownership.codebase.external_dependencies[:8])
        lines.append(f"Dependencies: {deps}")
    
    # Entry points
    if ownership.codebase.entry_points:
        entry = ", ".join(ownership.codebase.entry_points[:3])
        lines.append(f"Entry points: {entry}")
    
    # Sample functions/classes (max 10 each for context)
    functions = []
    classes = []
    for code_file in ownership.codebase.files[:20]:  # Limit files scanned
        for func in code_file.functions[:5]:
            if len(functions) < 10:
                functions.append(f"{func.name}() in {code_file.file_path}:{func.line_number}")
        for cls in code_file.classes[:5]:
            if len(classes) < 10:
                classes.append(f"{cls.name} in {code_file.file_path}:{cls.line_number}")
    
    if functions:
        lines.append("\nKey functions:")
        lines.extend(f"  - {func}" for func in functions[:10])
    
    if classes:
        lines.append("\nKey classes:")
        lines.extend(f"  - {cls}" for cls in classes[:10])
    
    # Git history summary
    if ownership.git_history:
        lines.append(f"\nTotal commits: {ownership.git_history.total_commits}")
        
        top_contributors = ownership.git_history.get_top_contributors(n=3)
        if top_contributors:
            lines.append("Top contributors:")
            for contrib in top_contributors:
                lines.append(
                    f"  - {contrib.name} ({contrib.email}): "
                    f"{contrib.total_commits} commits, "
                    f"{len(contrib.files_touched)} files"
                )
    
    # Component ownership samples (show a few examples)
    if ownership.component_ownership:
        lines.append("\nSample component ownership:")
        for comp in ownership.component_ownership[:5]:
            lines.append(
                f"  - {comp.component_type} {comp.component_name} "
                f"in {comp.file_path}:{comp.line_number} "
                f"by {comp.primary_author} (confidence: {comp.confidence:.2f})"
            )
    
    return "\n".join(lines)
