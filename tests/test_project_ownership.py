"""Tests for project ownership model."""

from datetime import datetime

from ingestion.code.models import (
    CodebaseStructure,
    CodeFile,
    CodeLanguage,
    FunctionSignature,
    ClassDefinition,
)
from ingestion.git.models import (
    CommitInfo,
    ContributorStats,
    FileContribution,
    GitHistory,
)
from knowledge.project_model.ownership import ProjectOwnership


def test_project_ownership_initialization():
    """Test basic initialization of ProjectOwnership."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    assert ownership.project_name == "Test Project"
    assert ownership.codebase is None
    assert ownership.git_history is None
    assert len(ownership.file_ownership) == 0
    assert len(ownership.component_ownership) == 0


def test_add_codebase():
    """Test adding codebase structure."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    codebase = CodebaseStructure(repository_url="https://github.com/test/repo")
    codebase.files.append(
        CodeFile(
            file_path="main.py",
            language=CodeLanguage.PYTHON,
            line_count=10,
            size_bytes=100,
        )
    )
    
    ownership.add_codebase(codebase)
    
    assert ownership.codebase is not None
    assert ownership.repository_url == "https://github.com/test/repo"
    assert len(ownership.codebase.files) == 1


def test_add_git_history():
    """Test adding Git history and building ownership maps."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    # Create Git history
    git_history = GitHistory(repository_url="https://github.com/test/repo")
    git_history.contributors["Alice"] = ContributorStats(
        name="Alice",
        email="alice@example.com",
        total_commits=5,
    )
    git_history.file_contributions["main.py"] = FileContribution(
        file_path="main.py",
        total_commits=3,
        total_lines_added=50,
        contributors={"Alice": 3},
        last_commit_date=datetime.now(),
    )
    
    ownership.add_git_history(git_history)
    
    assert ownership.git_history is not None
    assert "main.py" in ownership.file_ownership
    assert ownership.file_ownership["main.py"].primary_author == "Alice"


def test_file_ownership_creation():
    """Test file ownership is correctly built from Git history."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    git_history = GitHistory(repository_url="https://github.com/test/repo")
    git_history.contributors["Bob"] = ContributorStats(
        name="Bob",
        email="bob@example.com",
    )
    git_history.file_contributions["utils.py"] = FileContribution(
        file_path="utils.py",
        total_commits=10,
        total_lines_added=200,
        contributors={"Bob": 7, "Alice": 3},
        last_commit_date=datetime.now(),
    )
    
    ownership.add_git_history(git_history)
    
    file_owner = ownership.file_ownership["utils.py"]
    assert file_owner.primary_author == "Bob"
    assert file_owner.primary_author_email == "bob@example.com"
    assert file_owner.commit_count == 10
    assert file_owner.lines_contributed == 200
    assert len(file_owner.all_contributors) == 2


def test_component_ownership_creation():
    """Test component ownership is built from codebase + Git history."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    # Add codebase
    codebase = CodebaseStructure()
    code_file = CodeFile(
        file_path="app.py",
        language=CodeLanguage.PYTHON,
        line_count=50,
        size_bytes=1000,
    )
    code_file.functions.append(
        FunctionSignature(
            name="main",
            parameters=["args"],
            line_number=10,
            file_path="app.py",
        )
    )
    code_file.classes.append(
        ClassDefinition(
            name="Application",
            line_number=20,
            file_path="app.py",
        )
    )
    codebase.files.append(code_file)
    ownership.add_codebase(codebase)
    
    # Add Git history
    git_history = GitHistory()
    git_history.contributors["Charlie"] = ContributorStats(
        name="Charlie",
        email="charlie@example.com",
    )
    git_history.file_contributions["app.py"] = FileContribution(
        file_path="app.py",
        contributors={"Charlie": 5},
    )
    ownership.add_git_history(git_history)
    
    # Check component ownership
    assert len(ownership.component_ownership) == 2
    
    func_ownership = [c for c in ownership.component_ownership if c.component_type == "function"][0]
    assert func_ownership.component_name == "main"
    assert func_ownership.primary_author == "Charlie"
    assert func_ownership.file_path == "app.py"
    
    class_ownership = [c for c in ownership.component_ownership if c.component_type == "class"][0]
    assert class_ownership.component_name == "Application"
    assert class_ownership.primary_author == "Charlie"


def test_ownership_confidence_calculation():
    """Test confidence calculation for ownership attribution."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    git_history = GitHistory()
    git_history.contributors["Dave"] = ContributorStats(name="Dave", email="dave@example.com")
    
    # High confidence: dominant author with many commits
    git_history.file_contributions["high_conf.py"] = FileContribution(
        file_path="high_conf.py",
        total_commits=20,
        contributors={"Dave": 18, "Eve": 2},
    )
    
    # Low confidence: shared ownership with few commits
    git_history.file_contributions["low_conf.py"] = FileContribution(
        file_path="low_conf.py",
        total_commits=3,
        contributors={"Dave": 2, "Eve": 1},
    )
    
    ownership.add_git_history(git_history)
    
    high_conf_owner = ownership.file_ownership["high_conf.py"]
    low_conf_owner = ownership.file_ownership["low_conf.py"]
    
    high_confidence = ownership._calculate_ownership_confidence(high_conf_owner)
    low_confidence = ownership._calculate_ownership_confidence(low_conf_owner)
    
    assert high_confidence > low_confidence
    assert high_confidence > 0.7
    assert low_confidence < 0.7


def test_verify_ownership_claim_verified():
    """Test verifying a correct ownership claim."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    # Setup codebase
    codebase = CodebaseStructure()
    code_file = CodeFile(file_path="auth.py", language=CodeLanguage.PYTHON, line_count=100, size_bytes=2000)
    code_file.functions.append(
        FunctionSignature(name="authenticate", parameters=["username", "password"], line_number=10, file_path="auth.py")
    )
    codebase.files.append(code_file)
    ownership.add_codebase(codebase)
    
    # Setup Git history
    git_history = GitHistory()
    git_history.contributors["Frank"] = ContributorStats(name="Frank", email="frank@example.com")
    git_history.file_contributions["auth.py"] = FileContribution(
        file_path="auth.py",
        contributors={"Frank": 10},
    )
    ownership.add_git_history(git_history)
    
    # Verify claim
    claim = ownership.verify_ownership_claim(
        claim_text="I built the authentication function",
        claimed_author="Frank",
        component_name="authenticate",
    )
    
    assert claim.verification_status == "verified"
    assert claim.confidence > 0.0
    assert len(claim.evidence) > 0


def test_verify_ownership_claim_contradicted():
    """Test verifying an incorrect ownership claim."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    # Setup codebase
    codebase = CodebaseStructure()
    code_file = CodeFile(file_path="utils.py", language=CodeLanguage.PYTHON, line_count=50, size_bytes=1000)
    code_file.functions.append(
        FunctionSignature(name="helper", parameters=[], line_number=5, file_path="utils.py")
    )
    codebase.files.append(code_file)
    ownership.add_codebase(codebase)
    
    # Setup Git history (Grace is the actual author)
    git_history = GitHistory()
    git_history.contributors["Grace"] = ContributorStats(name="Grace", email="grace@example.com")
    git_history.file_contributions["utils.py"] = FileContribution(
        file_path="utils.py",
        contributors={"Grace": 5},
    )
    ownership.add_git_history(git_history)
    
    # Verify claim (Henry claims it but Grace wrote it)
    claim = ownership.verify_ownership_claim(
        claim_text="I built the helper function",
        claimed_author="Henry",
        component_name="helper",
    )
    
    assert claim.verification_status == "contradicted"
    assert claim.confidence == 0.0


def test_names_match():
    """Test name matching logic."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    # Exact match
    assert ownership._names_match("Alice", "Alice")
    
    # Case insensitive
    assert ownership._names_match("Alice", "alice")
    
    # Email matching
    assert ownership._names_match("alice@example.com", "Alice")
    assert ownership._names_match("Alice", "alice@example.com")
    
    # Substring matching
    assert ownership._names_match("Alice", "Alice Smith")
    
    # Non-matching
    assert not ownership._names_match("Alice", "Bob")


def test_get_author_contributions():
    """Test getting all contributions by a specific author."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    # Setup codebase
    codebase = CodebaseStructure()
    file1 = CodeFile(file_path="module1.py", language=CodeLanguage.PYTHON, line_count=100, size_bytes=2000)
    file1.functions.append(FunctionSignature(name="func1", parameters=[], line_number=10, file_path="module1.py"))
    file1.classes.append(ClassDefinition(name="Class1", line_number=20, file_path="module1.py"))
    codebase.files.append(file1)
    ownership.add_codebase(codebase)
    
    # Setup Git history
    git_history = GitHistory()
    git_history.contributors["Ivan"] = ContributorStats(name="Ivan", email="ivan@example.com")
    git_history.file_contributions["module1.py"] = FileContribution(
        file_path="module1.py",
        contributors={"Ivan": 10},
    )
    ownership.add_git_history(git_history)
    
    # Get contributions
    contributions = ownership.get_author_contributions("Ivan")
    
    assert len(contributions["functions"]) == 1
    assert "func1" in contributions["functions"][0]
    assert len(contributions["classes"]) == 1
    assert "Class1" in contributions["classes"][0]
    assert len(contributions["files"]) == 1


def test_get_ownership_summary():
    """Test getting ownership summary statistics."""
    ownership = ProjectOwnership(project_name="Test Project")
    
    # Setup Git history with multiple contributors
    git_history = GitHistory()
    git_history.contributors["Alice"] = ContributorStats(
        name="Alice",
        email="alice@example.com",
        total_commits=20,
        files_touched={"file1.py", "file2.py"},
    )
    git_history.contributors["Bob"] = ContributorStats(
        name="Bob",
        email="bob@example.com",
        total_commits=10,
        files_touched={"file3.py"},
    )
    git_history.file_contributions["file1.py"] = FileContribution(
        file_path="file1.py",
        contributors={"Alice": 15},
    )
    git_history.file_contributions["file2.py"] = FileContribution(
        file_path="file2.py",
        contributors={"Alice": 5},
    )
    ownership.add_git_history(git_history)
    
    # Add some verified claims
    ownership.verified_claims.append(
        type("Claim", (), {
            "verification_status": "verified",
        })()
    )
    
    summary = ownership.get_ownership_summary()
    
    assert summary["total_files"] == 2
    assert summary["total_contributors"] == 2
    assert len(summary["top_contributors"]) == 2
    assert summary["top_contributors"][0]["name"] == "Alice"
    assert summary["verified_claims"] == 1
