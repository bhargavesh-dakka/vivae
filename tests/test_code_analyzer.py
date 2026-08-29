"""Tests for codebase analyzer."""

import io
import zipfile
from pathlib import Path

from ingestion.code.analyzer import CodebaseAnalyzer
from ingestion.code.models import CodeLanguage


def test_analyze_simple_zip():
    """Test analyzing a simple ZIP archive with Python files."""
    # Create in-memory ZIP
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        # Add Python files
        zf.writestr(
            "repo-name/main.py",
            """
import requests

def main():
    print("Hello")

if __name__ == "__main__":
    main()
""",
        )
        zf.writestr(
            "repo-name/utils.py",
            """
def helper():
    return 42
""",
        )

    zip_buffer.seek(0)
    analyzer = CodebaseAnalyzer()
    structure = analyzer.analyze_zip_archive(zip_buffer, "https://github.com/test/repo")

    assert structure.repository_url == "https://github.com/test/repo"
    assert structure.total_files == 2
    assert len(structure.files) == 2
    assert "main.py" in structure.entry_points
    assert "requests" in structure.external_dependencies


def test_analyze_mixed_languages():
    """Test analyzing codebase with Python and JavaScript files."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        zf.writestr("repo/app.py", "def app(): pass")
        zf.writestr("repo/index.js", "function main() { return true; }")
        zf.writestr("repo/utils.ts", "export const add = (a: number, b: number) => a + b;")

    zip_buffer.seek(0)
    analyzer = CodebaseAnalyzer()
    structure = analyzer.analyze_zip_archive(zip_buffer)

    assert structure.total_files == 3
    assert "python" in structure.languages
    assert "javascript" in structure.languages
    assert "typescript" in structure.languages


def test_skip_excluded_directories():
    """Test that analyzer skips node_modules, .venv, etc."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        zf.writestr("repo/src/main.py", "def main(): pass")
        zf.writestr("repo/node_modules/package/index.js", "module.exports = {};")
        zf.writestr("repo/.venv/lib/python.py", "import sys")
        zf.writestr("repo/__pycache__/cache.pyc", "binary")

    zip_buffer.seek(0)
    analyzer = CodebaseAnalyzer()
    structure = analyzer.analyze_zip_archive(zip_buffer)

    # Only src/main.py should be included
    assert structure.total_files == 1
    assert len(structure.files) == 1
    assert "main.py" in structure.files[0].file_path


def test_max_files_limit():
    """Test that analyzer respects max_files limit."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        # Create 10 files
        for i in range(10):
            zf.writestr(f"repo/file{i}.py", f"def func{i}(): pass")

    zip_buffer.seek(0)
    analyzer = CodebaseAnalyzer(max_files=5)
    structure = analyzer.analyze_zip_archive(zip_buffer)

    assert structure.total_files == 5
    assert len(structure.files) == 5


def test_dependency_graph_building():
    """Test that dependency graph is built correctly."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        zf.writestr(
            "repo/main.py",
            """
import utils
import requests
from helpers import process
""",
        )
        zf.writestr("repo/utils.py", "import json")
        zf.writestr("repo/helpers.py", "import re")

    zip_buffer.seek(0)
    analyzer = CodebaseAnalyzer()
    structure = analyzer.analyze_zip_archive(zip_buffer)

    # Check external dependencies
    assert "requests" in structure.external_dependencies
    # json and re are stdlib, should be excluded
    assert "json" not in structure.external_dependencies
    assert "re" not in structure.external_dependencies


def test_identify_entry_points():
    """Test identification of entry point files."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        zf.writestr("repo/main.py", "def main(): pass")
        zf.writestr("repo/app.py", "def app(): pass")
        zf.writestr("repo/index.js", "function main() {}")
        zf.writestr("repo/utils.py", "def helper(): pass")

    zip_buffer.seek(0)
    analyzer = CodebaseAnalyzer()
    structure = analyzer.analyze_zip_archive(zip_buffer)

    # main.py, app.py, and index.js should be identified as entry points
    assert "main.py" in structure.entry_points
    assert "app.py" in structure.entry_points
    assert "index.js" in structure.entry_points
    assert "utils.py" not in structure.entry_points


def test_analyze_directory(tmp_path):
    """Test analyzing a local directory."""
    # Create test directory structure
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    
    (src_dir / "main.py").write_text("import flask\n\ndef main(): pass")
    (src_dir / "utils.py").write_text("def helper(): return 42")
    
    # Create node_modules to test exclusion
    node_modules = tmp_path / "node_modules"
    node_modules.mkdir()
    (node_modules / "package.js").write_text("module.exports = {}")

    analyzer = CodebaseAnalyzer()
    structure = analyzer.analyze_directory(tmp_path, "file:///test/repo")

    assert structure.repository_url == "file:///test/repo"
    assert structure.total_files == 2
    # node_modules should be excluded
    assert not any("node_modules" in f.file_path for f in structure.files)
    assert "flask" in structure.external_dependencies


def test_key_modules_identification():
    """Test identification of key modules based on dependents."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        # utils is imported by multiple modules
        zf.writestr("repo/main.py", "import utils")
        zf.writestr("repo/app.py", "import utils")
        zf.writestr("repo/handler.py", "import utils")
        zf.writestr("repo/utils.py", "def helper(): pass")

    zip_buffer.seek(0)
    analyzer = CodebaseAnalyzer()
    structure = analyzer.analyze_zip_archive(zip_buffer)

    # utils should be identified as a key module (most dependents)
    assert "utils" in structure.key_modules


def test_skip_test_files():
    """Test that test files are skipped."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        zf.writestr("repo/main.py", "def main(): pass")
        zf.writestr("repo/test_main.py", "def test_main(): pass")
        zf.writestr("repo/main.test.js", "test('main', () => {});")
        zf.writestr("repo/app.spec.ts", "describe('app', () => {});")

    zip_buffer.seek(0)
    analyzer = CodebaseAnalyzer()
    structure = analyzer.analyze_zip_archive(zip_buffer)

    # Only main.py should be included
    assert structure.total_files == 1
    assert "main.py" in structure.files[0].file_path
