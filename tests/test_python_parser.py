"""Tests for Python AST parser."""

from pathlib import Path

from ingestion.code.models import CodeLanguage
from ingestion.code.python_parser import PythonASTParser


def test_parse_simple_function():
    code = """
def greet(name: str) -> str:
    '''Say hello to someone.'''
    return f"Hello, {name}!"
"""
    parser = PythonASTParser()
    result = parser.parse_file(Path("example.py"), code)

    assert result.language == CodeLanguage.PYTHON
    assert len(result.functions) == 1
    func = result.functions[0]
    assert func.name == "greet"
    assert len(func.parameters) == 1
    assert "name" in func.parameters[0]
    assert func.return_type == "str"
    assert "Say hello" in func.docstring
    assert func.line_number == 2


def test_parse_class_with_methods():
    code = """
class Calculator:
    '''A simple calculator.'''

    def __init__(self, precision: int = 2):
        self.precision = precision

    def add(self, a: float, b: float) -> float:
        return a + b

    async def async_multiply(self, x: float, y: float) -> float:
        return x * y
"""
    parser = PythonASTParser()
    result = parser.parse_file(Path("calculator.py"), code)

    assert len(result.classes) == 1
    cls = result.classes[0]
    assert cls.name == "Calculator"
    assert "simple calculator" in cls.docstring.lower()
    assert len(cls.methods) == 3
    assert cls.methods[0].name == "__init__"
    assert cls.methods[1].name == "add"
    assert cls.methods[2].name == "async_multiply"
    assert cls.methods[2].is_async


def test_parse_imports():
    code = """
import os
import sys
from pathlib import Path
from typing import Any, Optional
from ..parent import utils
"""
    parser = PythonASTParser()
    result = parser.parse_file(Path("imports.py"), code)

    assert len(result.imports) >= 4
    modules = [imp.module for imp in result.imports]
    assert "os" in modules
    assert "sys" in modules
    assert "pathlib" in modules
    assert "typing" in modules


def test_extract_dependencies():
    code = """
import json
from pathlib import Path
from my.nested.module import something
"""
    parser = PythonASTParser()
    result = parser.parse_file(Path("deps.py"), code)
    dependencies = parser.extract_dependencies(result)

    assert "json" in dependencies
    assert "pathlib" in dependencies
    assert "my" in dependencies  # Top-level package


def test_parse_decorators():
    code = """
@staticmethod
def static_func():
    pass

@app.route('/api')
@require_auth
def api_handler():
    pass
"""
    parser = PythonASTParser()
    result = parser.parse_file(Path("decorators.py"), code)

    assert len(result.functions) == 2
    assert "staticmethod" in result.functions[0].decorators
    assert len(result.functions[1].decorators) == 2


def test_parse_syntax_error_gracefully():
    code = """
def broken(
    # Missing closing paren
"""
    parser = PythonASTParser()
    result = parser.parse_file(Path("broken.py"), code)

    # Should return empty CodeFile rather than raising
    assert result.language == CodeLanguage.PYTHON
    assert len(result.functions) == 0
    assert len(result.classes) == 0
