"""Python AST parser for extracting code structures."""

import ast
from pathlib import Path

from ingestion.code.models import (
    ClassDefinition,
    CodeFile,
    CodeLanguage,
    FunctionSignature,
    ImportStatement,
)


class PythonASTParser:
    """Parse Python source code and extract structured information."""

    def parse_file(self, file_path: Path, content: str) -> CodeFile:
        """Parse a Python file and extract all structures.

        Args:
            file_path: Path to the Python file (for reference)
            content: Python source code as string

        Returns:
            CodeFile with extracted functions, classes, imports
        """
        try:
            tree = ast.parse(content, filename=str(file_path))
        except SyntaxError:
            # Return empty CodeFile for files with syntax errors
            return CodeFile(
                file_path=str(file_path),
                language=CodeLanguage.PYTHON,
                line_count=content.count("\n") + 1,
                size_bytes=len(content.encode("utf-8")),
            )

        code_file = CodeFile(
            file_path=str(file_path),
            language=CodeLanguage.PYTHON,
            line_count=content.count("\n") + 1,
            size_bytes=len(content.encode("utf-8")),
        )

        # Extract module-level imports
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    code_file.imports.append(
                        ImportStatement(
                            module=alias.name,
                            names=[],
                            is_from_import=False,
                            alias=alias.asname or "",
                            line_number=node.lineno,
                        )
                    )
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    code_file.imports.append(
                        ImportStatement(
                            module=node.module,
                            names=[alias.name for alias in node.names],
                            is_from_import=True,
                            line_number=node.lineno,
                        )
                    )

        # Extract top-level functions and classes
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                code_file.functions.append(self._extract_function(node, str(file_path)))
            elif isinstance(node, ast.ClassDef):
                code_file.classes.append(self._extract_class(node, str(file_path)))

        return code_file

    def _extract_function(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef, file_path: str, parent_class: str = ""
    ) -> FunctionSignature:
        """Extract a function signature from an AST node."""
        parameters = []
        for arg in node.args.args:
            param_str = arg.arg
            if arg.annotation:
                param_str += f": {ast.unparse(arg.annotation)}"
            parameters.append(param_str)

        return_type = ""
        if node.returns:
            return_type = ast.unparse(node.returns)

        decorators = [ast.unparse(dec) for dec in node.decorator_list]
        docstring = ast.get_docstring(node) or ""

        return FunctionSignature(
            name=node.name,
            parameters=parameters,
            return_type=return_type,
            is_async=isinstance(node, ast.AsyncFunctionDef),
            is_method=bool(parent_class),
            parent_class=parent_class,
            decorators=decorators,
            docstring=docstring,
            line_number=node.lineno,
            file_path=file_path,
        )

    def _extract_class(self, node: ast.ClassDef, file_path: str) -> ClassDefinition:
        """Extract a class definition from an AST node."""
        base_classes = [ast.unparse(base) for base in node.bases]
        decorators = [ast.unparse(dec) for dec in node.decorator_list]
        docstring = ast.get_docstring(node) or ""

        methods = []
        attributes = []

        for item in node.body:
            if isinstance(item, ast.FunctionDef) or isinstance(item, ast.AsyncFunctionDef):
                methods.append(self._extract_function(item, file_path, parent_class=node.name))
            elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                # Class attribute with type annotation
                attr_str = item.target.id
                if item.annotation:
                    attr_str += f": {ast.unparse(item.annotation)}"
                attributes.append(attr_str)
            elif isinstance(item, ast.Assign):
                # Class attribute without annotation
                for target in item.targets:
                    if isinstance(target, ast.Name):
                        attributes.append(target.id)

        return ClassDefinition(
            name=node.name,
            base_classes=base_classes,
            methods=methods,
            attributes=attributes,
            decorators=decorators,
            docstring=docstring,
            line_number=node.lineno,
            file_path=file_path,
        )

    def extract_dependencies(self, code_file: CodeFile) -> list[str]:
        """Extract module dependencies from import statements.

        Returns:
            List of module names that this file depends on.
        """
        dependencies = []
        for imp in code_file.imports:
            # Split on dots to get top-level package
            top_level = imp.module.split(".")[0]
            if top_level and top_level not in dependencies:
                dependencies.append(top_level)
        return dependencies
