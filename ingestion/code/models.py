"""Data models for code analysis and understanding."""

from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class CodeLanguage(StrEnum):
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    GO = "go"
    RUST = "rust"
    UNKNOWN = "unknown"


class FunctionSignature(BaseModel):
    """A function or method signature extracted from code."""

    id: UUID = Field(default_factory=uuid4)
    name: str
    parameters: list[str] = Field(default_factory=list)
    return_type: str = ""
    is_async: bool = False
    is_method: bool = False
    parent_class: str = ""
    decorators: list[str] = Field(default_factory=list)
    docstring: str = ""
    line_number: int = 0
    file_path: str = ""


class ClassDefinition(BaseModel):
    """A class definition extracted from code."""

    id: UUID = Field(default_factory=uuid4)
    name: str
    base_classes: list[str] = Field(default_factory=list)
    methods: list[FunctionSignature] = Field(default_factory=list)
    attributes: list[str] = Field(default_factory=list)
    decorators: list[str] = Field(default_factory=list)
    docstring: str = ""
    line_number: int = 0
    file_path: str = ""


class ImportStatement(BaseModel):
    """An import statement extracted from code."""

    module: str
    names: list[str] = Field(default_factory=list)
    is_from_import: bool = False
    alias: str = ""
    line_number: int = 0


class CodeFile(BaseModel):
    """Analyzed code file with extracted structures."""

    id: UUID = Field(default_factory=uuid4)
    file_path: str
    language: CodeLanguage
    functions: list[FunctionSignature] = Field(default_factory=list)
    classes: list[ClassDefinition] = Field(default_factory=list)
    imports: list[ImportStatement] = Field(default_factory=list)
    line_count: int = 0
    size_bytes: int = 0


class CodebaseStructure(BaseModel):
    """High-level structure of an analyzed codebase."""

    id: UUID = Field(default_factory=uuid4)
    repository_url: str = ""
    total_files: int = 0
    total_lines: int = 0
    languages: dict[str, int] = Field(
        default_factory=dict, description="Language -> file count"
    )
    files: list[CodeFile] = Field(default_factory=list)
    entry_points: list[str] = Field(
        default_factory=list, description="Main files, app.py, main.py, index.js, etc."
    )
    key_modules: list[str] = Field(
        default_factory=list, description="Important module names"
    )
    external_dependencies: list[str] = Field(
        default_factory=list, description="Third-party packages used"
    )


class DependencyGraph(BaseModel):
    """Module-level dependency relationships."""

    nodes: list[str] = Field(default_factory=list, description="Module names")
    edges: list[tuple[str, str]] = Field(
        default_factory=list, description="(from_module, to_module) pairs"
    )

    def add_edge(self, from_module: str, to_module: str) -> None:
        """Add a dependency edge."""
        if from_module not in self.nodes:
            self.nodes.append(from_module)
        if to_module not in self.nodes:
            self.nodes.append(to_module)
        if (from_module, to_module) not in self.edges:
            self.edges.append((from_module, to_module))

    def get_dependencies(self, module: str) -> list[str]:
        """Get all modules that this module depends on."""
        return [to_mod for from_mod, to_mod in self.edges if from_mod == module]

    def get_dependents(self, module: str) -> list[str]:
        """Get all modules that depend on this module."""
        return [from_mod for from_mod, to_mod in self.edges if to_mod == module]
