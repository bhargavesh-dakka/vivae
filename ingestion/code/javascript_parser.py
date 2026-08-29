"""JavaScript/TypeScript parser for extracting code structures.

Note: This is a regex-based parser for simplicity. For production use,
consider using a full JS parser like esprima via subprocess or a Python binding.
"""

import re
from pathlib import Path

from ingestion.code.models import (
    ClassDefinition,
    CodeFile,
    CodeLanguage,
    FunctionSignature,
    ImportStatement,
)


class JavaScriptParser:
    """Parse JavaScript/TypeScript source code and extract structured information."""

    # Regex patterns for JS/TS code structures
    IMPORT_PATTERN = re.compile(
        r"^\s*import\s+(?:{[^}]+}|[\w*]+)?\s*(?:,\s*{[^}]+})?\s*from\s+['\"]([^'\"]+)['\"]",
        re.MULTILINE,
    )
    REQUIRE_PATTERN = re.compile(
        r"^\s*(?:const|let|var)\s+(?:{[^}]+}|[\w]+)\s*=\s*require\(['\"]([^'\"]+)['\"]\)",
        re.MULTILINE,
    )
    FUNCTION_PATTERN = re.compile(
        r"^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)",
        re.MULTILINE,
    )
    ARROW_FUNCTION_PATTERN = re.compile(
        r"^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>",
        re.MULTILINE,
    )
    CLASS_PATTERN = re.compile(
        r"^\s*(?:export\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?",
        re.MULTILINE,
    )
    METHOD_PATTERN = re.compile(
        r"^\s*(?:async\s+)?(\w+)\s*\(([^)]*)\)(?:\s*:\s*[\w|\[\]<>\s]+)?\s*{",
        re.MULTILINE,
    )

    def parse_file(self, file_path: Path, content: str) -> CodeFile:
        """Parse a JavaScript/TypeScript file and extract structures.

        Args:
            file_path: Path to the JS/TS file
            content: Source code as string

        Returns:
            CodeFile with extracted functions, classes, imports
        """
        # Determine language from extension
        language = CodeLanguage.TYPESCRIPT if file_path.suffix in [".ts", ".tsx"] else CodeLanguage.JAVASCRIPT

        code_file = CodeFile(
            file_path=str(file_path),
            language=language,
            line_count=content.count("\n") + 1,
            size_bytes=len(content.encode("utf-8")),
        )

        # Extract imports
        for match in self.IMPORT_PATTERN.finditer(content):
            module = match.group(1)
            line_number = content[: match.start()].count("\n") + 1
            code_file.imports.append(
                ImportStatement(
                    module=module,
                    names=[],
                    is_from_import=True,
                    line_number=line_number,
                )
            )

        # Extract require statements (CommonJS)
        for match in self.REQUIRE_PATTERN.finditer(content):
            module = match.group(1)
            line_number = content[: match.start()].count("\n") + 1
            code_file.imports.append(
                ImportStatement(
                    module=module,
                    names=[],
                    is_from_import=False,
                    line_number=line_number,
                )
            )

        # Extract regular functions
        for match in self.FUNCTION_PATTERN.finditer(content):
            name = match.group(1)
            params_str = match.group(2)
            line_number = content[: match.start()].count("\n") + 1
            
            parameters = self._parse_parameters(params_str)
            # Check if 'async' appears in the matched text itself (e.g. 'async function fetchData')
            is_async = "async" in match.group(0)
            
            code_file.functions.append(
                FunctionSignature(
                    name=name,
                    parameters=parameters,
                    is_async=is_async,
                    line_number=line_number,
                    file_path=str(file_path),
                )
            )

        # Extract arrow functions
        for match in self.ARROW_FUNCTION_PATTERN.finditer(content):
            name = match.group(1)
            params_str = match.group(2)
            line_number = content[: match.start()].count("\n") + 1
            
            parameters = self._parse_parameters(params_str)
            is_async = "async" in match.group(0)
            
            code_file.functions.append(
                FunctionSignature(
                    name=name,
                    parameters=parameters,
                    is_async=is_async,
                    line_number=line_number,
                    file_path=str(file_path),
                )
            )

        # Extract classes
        for match in self.CLASS_PATTERN.finditer(content):
            name = match.group(1)
            base_class = match.group(2) or ""
            line_number = content[: match.start()].count("\n") + 1
            
            # Extract methods for this class (simplified - just methods between this class and next)
            methods = self._extract_class_methods(content, match.end(), name, str(file_path))
            
            code_file.classes.append(
                ClassDefinition(
                    name=name,
                    base_classes=[base_class] if base_class else [],
                    methods=methods,
                    line_number=line_number,
                    file_path=str(file_path),
                )
            )

        return code_file

    def _parse_parameters(self, params_str: str) -> list[str]:
        """Parse parameter string into list of parameter names."""
        if not params_str.strip():
            return []
        
        params = []
        for param in params_str.split(","):
            param = param.strip()
            if not param:
                continue
            
            # Handle TypeScript types (name: type)
            if ":" in param:
                param = param.split(":")[0].strip()
            
            # Handle default values (name = value)
            if "=" in param:
                param = param.split("=")[0].strip()
            
            # Handle destructuring (simplified)
            if param.startswith("{") or param.startswith("["):
                param = "destructured"
            
            params.append(param)
        
        return params

    def _extract_class_methods(
        self, content: str, class_start: int, class_name: str, file_path: str
    ) -> list[FunctionSignature]:
        """Extract methods from a class definition (simplified approach)."""
        methods = []
        
        # Find the class body (everything until next class or end of file)
        next_class_match = self.CLASS_PATTERN.search(content, class_start)
        class_end = next_class_match.start() if next_class_match else len(content)
        class_body = content[class_start:class_end]
        
        # Extract methods
        for match in self.METHOD_PATTERN.finditer(class_body):
            method_name = match.group(1)
            params_str = match.group(2)
            
            # Skip if this looks like a control flow statement
            if method_name in ["if", "while", "for", "switch", "catch"]:
                continue
            
            line_number = content[:class_start + match.start()].count("\n") + 1
            parameters = self._parse_parameters(params_str)
            is_async = "async" in class_body[max(0, match.start() - 10) : match.end()]
            
            methods.append(
                FunctionSignature(
                    name=method_name,
                    parameters=parameters,
                    is_async=is_async,
                    is_method=True,
                    parent_class=class_name,
                    line_number=line_number,
                    file_path=file_path,
                )
            )
        
        return methods

    def extract_dependencies(self, code_file: CodeFile) -> list[str]:
        """Extract module dependencies from import statements.

        Returns:
            List of module names that this file depends on.
        """
        dependencies = []
        for imp in code_file.imports:
            # Skip relative imports for now
            if imp.module.startswith("."):
                continue
            
            # Extract package name (first part before /)
            if "/" in imp.module:
                package = imp.module.split("/")[0]
            else:
                package = imp.module
            
            if package and package not in dependencies:
                dependencies.append(package)
        
        return dependencies
