"""Tests for Git history analyzer."""

import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from ingestion.git.analyzer import GitHistoryAnalyzer
from ingestion.git.models import CommitInfo, GitHistory


@pytest.fixture
def temp_git_repo(tmp_path):
    """Create a temporary Git repository for testing."""
    repo_path = tmp_path / "test_repo"
    repo_path.mkdir()

    # Initialize Git repo
    subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )

    # Create and commit a file
    file1 = repo_path / "file1.py"
    file1.write_text("def hello():\n    print('Hello')\n")
    subprocess.run(["git", "add", "file1.py"], cwd=repo_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "Initial commit"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )

    # Create another file
    file2 = repo_path / "file2.py"
    file2.write_text("def world():\n    print('World')\n")
    subprocess.run(["git", "add", "file2.py"], cwd=repo_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "Add file2"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )

    return repo_path


def test_analyze_repository_basic(temp_git_repo):
    """Test basic repository analysis."""
    analyzer = GitHistoryAnalyzer()
    history = analyzer.analyze_repository(temp_git_repo)

    assert history.total_commits == 2
    assert len(history.commits) == 2
    assert history.earliest_commit is not None
    assert history.latest_commit is not None
    assert history.earliest_commit <= history.latest_commit


def test_analyze_repository_not_git_repo(tmp_path):
    """Test that analyzing a non-Git directory raises ValueError."""
    analyzer = GitHistoryAnalyzer()

    with pytest.raises(ValueError, match="Not a Git repository"):
        analyzer.analyze_repository(tmp_path)


def test_commit_extraction(temp_git_repo):
    """Test that commits are extracted with correct information."""
    analyzer = GitHistoryAnalyzer()
    history = analyzer.analyze_repository(temp_git_repo)

    assert len(history.commits) >= 2

    # Check first commit
    first_commit = history.commits[-1]  # Oldest commit is last in list
    assert first_commit.author == "Test User"
    assert first_commit.author_email == "test@example.com"
    assert first_commit.message == "Initial commit"
    assert "file1.py" in first_commit.files_changed


def test_contributor_stats(temp_git_repo):
    """Test contributor statistics are built correctly."""
    analyzer = GitHistoryAnalyzer()
    history = analyzer.analyze_repository(temp_git_repo)

    assert "Test User" in history.contributors

    contributor = history.contributors["Test User"]
    assert contributor.total_commits == 2
    assert contributor.email == "test@example.com"
    assert len(contributor.files_touched) == 2
    assert "file1.py" in contributor.files_touched
    assert "file2.py" in contributor.files_touched


def test_file_contributions(temp_git_repo):
    """Test file contribution tracking."""
    analyzer = GitHistoryAnalyzer()
    history = analyzer.analyze_repository(temp_git_repo)

    assert "file1.py" in history.file_contributions
    assert "file2.py" in history.file_contributions

    file1_contrib = history.file_contributions["file1.py"]
    assert file1_contrib.total_commits == 1
    assert "Test User" in file1_contrib.contributors
    assert file1_contrib.contributors["Test User"] == 1


def test_get_file_primary_author(temp_git_repo):
    """Test identifying primary author of a file."""
    analyzer = GitHistoryAnalyzer()
    history = analyzer.analyze_repository(temp_git_repo)

    primary_author = history.get_file_primary_author("file1.py")
    assert primary_author == "Test User"

    # Non-existent file
    assert history.get_file_primary_author("nonexistent.py") is None


def test_get_contributor_by_email(temp_git_repo):
    """Test finding contributor by email."""
    analyzer = GitHistoryAnalyzer()
    history = analyzer.analyze_repository(temp_git_repo)

    contributor = history.get_contributor_by_email("test@example.com")
    assert contributor is not None
    assert contributor.name == "Test User"

    # Case-insensitive
    contributor2 = history.get_contributor_by_email("TEST@EXAMPLE.COM")
    assert contributor2 is not None

    # Non-existent email
    assert history.get_contributor_by_email("nonexistent@example.com") is None


def test_get_files_by_contributor(temp_git_repo):
    """Test getting files a contributor worked on."""
    analyzer = GitHistoryAnalyzer()
    history = analyzer.analyze_repository(temp_git_repo)

    files = history.get_files_by_contributor("Test User")
    assert len(files) == 2
    assert "file1.py" in files
    assert "file2.py" in files

    # Non-existent contributor
    assert history.get_files_by_contributor("Unknown User") == []


def test_max_commits_limit(temp_git_repo):
    """Test that max_commits limit is respected."""
    # Create more commits
    for i in range(5):
        file = temp_git_repo / f"file_{i}.txt"
        file.write_text(f"Content {i}")
        subprocess.run(
            ["git", "add", f"file_{i}.txt"],
            cwd=temp_git_repo,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "commit", "-m", f"Commit {i}"],
            cwd=temp_git_repo,
            check=True,
            capture_output=True,
        )

    analyzer = GitHistoryAnalyzer(max_commits=3)
    history = analyzer.analyze_repository(temp_git_repo)

    # Should only get 3 most recent commits
    assert history.total_commits == 3
    assert len(history.commits) == 3


def test_multiple_contributors(tmp_path):
    """Test analysis with multiple contributors."""
    repo_path = tmp_path / "multi_repo"
    repo_path.mkdir()

    # Initialize repo
    subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True)

    # First contributor
    subprocess.run(
        ["git", "config", "user.email", "alice@example.com"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Alice"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )

    file1 = repo_path / "alice_file.py"
    file1.write_text("# Alice's code")
    subprocess.run(["git", "add", "alice_file.py"], cwd=repo_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "Alice's commit"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )

    # Second contributor
    subprocess.run(
        ["git", "config", "user.email", "bob@example.com"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Bob"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )

    file2 = repo_path / "bob_file.py"
    file2.write_text("# Bob's code")
    subprocess.run(["git", "add", "bob_file.py"], cwd=repo_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "Bob's commit"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )

    # Analyze
    analyzer = GitHistoryAnalyzer()
    history = analyzer.analyze_repository(repo_path)

    assert len(history.contributors) == 2
    assert "Alice" in history.contributors
    assert "Bob" in history.contributors

    top_contributors = history.get_top_contributors(n=2)
    assert len(top_contributors) == 2


def test_analyze_contributor_expertise(temp_git_repo):
    """Test analyzing contributor expertise by directory."""
    # Add files in subdirectory
    subdir = temp_git_repo / "src"
    subdir.mkdir()

    file3 = subdir / "module.py"
    file3.write_text("# Module code")
    subprocess.run(
        ["git", "add", "src/module.py"],
        cwd=temp_git_repo,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "commit", "-m", "Add module"],
        cwd=temp_git_repo,
        check=True,
        capture_output=True,
    )

    analyzer = GitHistoryAnalyzer()
    history = analyzer.analyze_repository(temp_git_repo)

    expertise = analyzer.analyze_contributor_expertise(history, "Test User")
    assert len(expertise) > 0
    assert "." in expertise  # Root directory files
    assert "src" in expertise  # Subdirectory files
