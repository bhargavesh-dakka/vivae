"""Service for analyzing codebases and building structured code models."""

import io
import zipfile
from pathlib import Path
from typing import BinaryIO

from ingestion.code.models import CodebaseStructure, DependencyGraph
from ingestion.code.parser_factory import CodeParserFactory


class CodebaseAnalyzer:
    """Analyze a codebase (from ZIP or directory) and build a structured model."""

    # Common entry point filenames
    ENTRY_POINTS = [
        "main.py",
        "app.py",
        "__main__.py",
        "index.js",
        "index.ts",
        "server.js",
        "app.js",
        "main.go",
        "main.rs",
        "Main.java",
    ]

    # Directories to skip during analysis
    SKIP_DIRS = {
        "node_modules",
        ".venv",
        "venv",
        "env",
        ".git",
        "__pycache__",
        ".pytest_cache",
        "dist",
        "build",
        "target",
        ".next",
        "coverage",
        ".idea",
        ".vscode",
    }

    # File patterns to skip
    SKIP_PATTERNS = {
        ".min.js",
        ".bundle.js",
        ".test.js",
        ".spec.js",
        ".test.ts",
        ".spec.ts",
        "_test.py",
        "test_",
    }

    def __init__(self, max_files: int = 200, max_file_size: int = 500_000):
        """Initialize the analyzer.

        Args:
            max_files: Maximum number of code files to analyze
            max_file_size: Maximum size of a single file to parse (bytes)
        """
        self.max_files = max_files
        self.max_file_size = max_file_size
        self.parser_factory = CodeParserFactory()

    def analyze_zip_archive(
        self, zip_content: bytes | BinaryIO, repository_url: str = ""
    ) -> CodebaseStructure:
        """Analyze a GitHub repository ZIP archive.

        Args:
            zip_content: ZIP file content as bytes or file-like object
            repository_url: Optional repository URL for reference

        Returns:
            CodebaseStructure with analyzed code
        """
        structure = CodebaseStructure(repository_url=repository_url)

        with zipfile.ZipFile(io.BytesIO(zip_content) if isinstance(zip_content, bytes) else zip_content) as zf:
            # Get list of code files
            code_files = self._filter_code_files(zf.namelist())
            
            if len(code_files) > self.max_files:
                # Prioritize: entry points first, then alphabetically
                code_files = self._prioritize_files(code_files)[: self.max_files]

            # Parse each file
            for file_path in code_files:
                try:
                    file_info = zf.getinfo(file_path)
                    if file_info.file_size > self.max_file_size:
                        continue

                    content_bytes = zf.read(file_path)
                    content = content_bytes.decode("utf-8", errors="replace")

                    # Remove repo prefix from path (GitHub archives include repo-name/ prefix)
                    clean_path = "/".join(Path(file_path).parts[1:]) if "/" in file_path else file_path
                    parsed = self.parser_factory.parse_file(Path(clean_path), content)

                    structure.files.append(parsed)
                    structure.total_files += 1
                    structure.total_lines += parsed.line_count

                    # Track language distribution
                    lang_str = str(parsed.language)
                    structure.languages[lang_str] = structure.languages.get(lang_str, 0) + 1

                    # Identify entry points
                    if Path(clean_path).name in self.ENTRY_POINTS:
                        structure.entry_points.append(clean_path)

                except Exception:  # noqa: S110
                    # Skip files that fail to parse
                    pass

        # Build dependency graph
        dep_graph = self._build_dependency_graph(structure)
        structure.key_modules = self._identify_key_modules(dep_graph)
        structure.external_dependencies = self._extract_external_dependencies(structure)

        return structure

    def analyze_directory(self, directory: Path, repository_url: str = "") -> CodebaseStructure:
        """Analyze a local directory as a codebase.

        Args:
            directory: Path to the code directory
            repository_url: Optional repository URL for reference

        Returns:
            CodebaseStructure with analyzed code
        """
        structure = CodebaseStructure(repository_url=repository_url)

        # Walk directory tree
        code_files = []
        for file_path in directory.rglob("*"):
            if not file_path.is_file():
                continue
            if any(skip_dir in file_path.parts for skip_dir in self.SKIP_DIRS):
                continue
            if not self.parser_factory.is_supported(file_path):
                continue
            if any(pattern in file_path.name for pattern in self.SKIP_PATTERNS):
                continue
            
            code_files.append(file_path)

        if len(code_files) > self.max_files:
            code_files = sorted(code_files)[: self.max_files]

        # Parse each file
        for file_path in code_files:
            try:
                if file_path.stat().st_size > self.max_file_size:
                    continue

                content = file_path.read_text(encoding="utf-8", errors="replace")
                relative_path = file_path.relative_to(directory)
                parsed = self.parser_factory.parse_file(relative_path, content)

                structure.files.append(parsed)
                structure.total_files += 1
                structure.total_lines += parsed.line_count

                lang_str = str(parsed.language)
                structure.languages[lang_str] = structure.languages.get(lang_str, 0) + 1

                if file_path.name in self.ENTRY_POINTS:
                    structure.entry_points.append(str(relative_path))

            except Exception:  # noqa: S110
                pass

        dep_graph = self._build_dependency_graph(structure)
        structure.key_modules = self._identify_key_modules(dep_graph)
        structure.external_dependencies = self._extract_external_dependencies(structure)

        return structure

    def _filter_code_files(self, file_list: list[str]) -> list[str]:
        """Filter list to only code files we can parse."""
        filtered = []
        for file_path in file_list:
            path = Path(file_path)
            
            # Skip directories
            if file_path.endswith("/"):
                continue
            
            # Skip excluded directories
            if any(skip_dir in path.parts for skip_dir in self.SKIP_DIRS):
                continue
            
            # Skip test files
            if any(pattern in path.name for pattern in self.SKIP_PATTERNS):
                continue
            
            # Only supported extensions
            if self.parser_factory.is_supported(path):
                filtered.append(file_path)
        
        return filtered

    def _prioritize_files(self, file_list: list[str]) -> list[str]:
        """Prioritize entry points, then sort alphabetically."""
        entry_files = [f for f in file_list if Path(f).name in self.ENTRY_POINTS]
        other_files = [f for f in file_list if Path(f).name not in self.ENTRY_POINTS]
        return entry_files + sorted(other_files)

    def _build_dependency_graph(self, structure: CodebaseStructure) -> DependencyGraph:
        """Build a module-level dependency graph."""
        graph = DependencyGraph()

        for code_file in structure.files:
            module_name = Path(code_file.file_path).stem
            dependencies = self.parser_factory.extract_dependencies(code_file)

            for dep in dependencies:
                graph.add_edge(module_name, dep)

        return graph

    def _identify_key_modules(self, dep_graph: DependencyGraph, top_n: int = 10) -> list[str]:
        """Identify the most important modules based on dependents count.

        Args:
            dep_graph: Dependency graph
            top_n: Number of top modules to return

        Returns:
            List of key module names
        """
        # Count how many modules depend on each module
        dependent_counts = {}
        for node in dep_graph.nodes:
            dependents = dep_graph.get_dependents(node)
            dependent_counts[node] = len(dependents)

        # Sort by dependent count and return top N
        sorted_modules = sorted(dependent_counts.items(), key=lambda x: x[1], reverse=True)
        return [module for module, _ in sorted_modules[:top_n]]

    def _extract_external_dependencies(self, structure: CodebaseStructure) -> list[str]:
        """Extract list of external/third-party dependencies.

        Returns:
            Sorted list of unique external package names
        """
        # Common standard library modules to exclude
        STDLIB_MODULES = {
            # Python
            "os",
            "sys",
            "json",
            "re",
            "datetime",
            "time",
            "math",
            "random",
            "pathlib",
            "collections",
            "itertools",
            "functools",
            "typing",
            "enum",
            "uuid",
            "asyncio",
            # JavaScript/Node.js
            "fs",
            "path",
            "http",
            "https",
            "url",
            "util",
            "events",
            "stream",
            "crypto",
            "buffer",
        }

        external_deps = set()
        local_modules = {Path(f.file_path).stem for f in structure.files}

        for code_file in structure.files:
            deps = self.parser_factory.extract_dependencies(code_file)
            for dep in deps:
                # Skip if it's a local module
                if dep in local_modules:
                    continue
                # Skip if it's a standard library module
                if dep in STDLIB_MODULES:
                    continue
                external_deps.add(dep)

        return sorted(external_deps)
