#!/usr/bin/env python3
"""Verify AST parser imports."""

from ingestion.code.models import (
    CodeFile,
    CodeLanguage,
    FunctionSignature,
    ClassDefinition,
    CodebaseStructure,
)
from ingestion.code.python_parser import PythonASTParser

# Quick smoke test
parser = PythonASTParser()
code = '''
def test_func(x: int) -> int:
    """Test function."""
    return x * 2

class TestClass:
    def method(self):
        pass
'''

result = parser.parse_file(__file__, code)
print(f"✓ Parsed {len(result.functions)} functions")
print(f"✓ Parsed {len(result.classes)} classes")
print(f"✓ Language: {result.language}")
print("\nPython AST parser verified successfully!")
