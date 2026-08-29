"""Factory for creating language-specific code parsers."""

from pathlib import Path

from ingestion.code.javascript_parser import JavaScriptParser
from ingestion.code.models import CodeFile, CodeLanguage
from ingestion.code.python_parser import PythonASTParser


class CodeParserFactory:
    """Factory for creating the appropriate parser based on file extension."""

    LANGUAGE_MAP = {
        ".py": CodeLanguage.PYTHON,
        ".js": CodeLanguage.JAVASCRIPT,
        ".jsx": CodeLanguage.JAVASCRIPT,
        ".ts": CodeLanguage.TYPESCRIPT,
        ".tsx": CodeLanguage.TYPESCRIPT,
        ".java": CodeLanguage.JAVA,
        ".go": CodeLanguage.GO,
        ".rs": CodeLanguage.RUST,
    }

    def __init__(self):
        self.python_parser = PythonASTParser()
        self.javascript_parser = JavaScriptParser()

    def parse_file(self, file_path: Path, content: str) -> CodeFile:
        """Parse a code file using the appropriate language parser.

        Args:
            file_path: Path to the code file
            content: Source code as string

        Returns:
            CodeFile with extracted structures
        """
        language = self.detect_language(file_path)

        if language == CodeLanguage.PYTHON:
            return self.python_parser.parse_file(file_path, content)
        elif language in (CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT):
            return self.javascript_parser.parse_file(file_path, content)
        else:
            # Unsupported language - return basic CodeFile
            return CodeFile(
                file_path=str(file_path),
                language=language,
                line_count=content.count("\n") + 1,
                size_bytes=len(content.encode("utf-8")),
            )

    def detect_language(self, file_path: Path) -> CodeLanguage:
        """Detect programming language from file extension.

        Args:
            file_path: Path to the code file

        Returns:
            Detected CodeLanguage
        """
        suffix = file_path.suffix.lower()
        return self.LANGUAGE_MAP.get(suffix, CodeLanguage.UNKNOWN)

    def is_supported(self, file_path: Path) -> bool:
        """Check if the file extension is supported for parsing.

        Args:
            file_path: Path to check

        Returns:
            True if parser exists for this language
        """
        language = self.detect_language(file_path)
        return language in (CodeLanguage.PYTHON, CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT)

    def extract_dependencies(self, code_file: CodeFile) -> list[str]:
        """Extract dependencies using the appropriate parser.

        Args:
            code_file: Parsed code file

        Returns:
            List of module/package dependencies
        """
        if code_file.language == CodeLanguage.PYTHON:
            return self.python_parser.extract_dependencies(code_file)
        elif code_file.language in (CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT):
            return self.javascript_parser.extract_dependencies(code_file)
        else:
            return []
