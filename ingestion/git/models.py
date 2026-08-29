"""Data models for Git history analysis."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class CommitInfo:
    """Information about a single Git commit."""

    sha: str
    author: str
    author_email: str
    date: datetime
    message: str
    files_changed: list[str] = field(default_factory=list)
    insertions: int = 0
    deletions: int = 0


@dataclass
class FileContribution:
    """Contribution statistics for a single file."""

    file_path: str
    total_commits: int = 0
    total_lines_added: int = 0
    total_lines_deleted: int = 0
    contributors: dict[str, int] = field(default_factory=dict)  # author -> commit count
    first_commit_date: datetime | None = None
    last_commit_date: datetime | None = None


@dataclass
class ContributorStats:
    """Statistics for a single contributor across the repository."""

    name: str
    email: str
    total_commits: int = 0
    total_insertions: int = 0
    total_deletions: int = 0
    files_touched: set[str] = field(default_factory=set)
    first_commit_date: datetime | None = None
    last_commit_date: datetime | None = None
    commit_messages: list[str] = field(default_factory=list)


@dataclass
class GitHistory:
    """Complete Git history analysis for a repository."""

    repository_url: str = ""
    total_commits: int = 0
    commits: list[CommitInfo] = field(default_factory=list)
    file_contributions: dict[str, FileContribution] = field(default_factory=dict)
    contributors: dict[str, ContributorStats] = field(default_factory=dict)
    earliest_commit: datetime | None = None
    latest_commit: datetime | None = None

    def get_file_primary_author(self, file_path: str) -> str | None:
        """Get the primary author (most commits) for a specific file.

        Args:
            file_path: Path to the file

        Returns:
            Author name with most commits to this file, or None if file not found
        """
        file_contrib = self.file_contributions.get(file_path)
        if not file_contrib or not file_contrib.contributors:
            return None

        # Return author with most commits
        return max(file_contrib.contributors.items(), key=lambda x: x[1])[0]

    def get_contributor_by_email(self, email: str) -> ContributorStats | None:
        """Get contributor statistics by email address.

        Args:
            email: Email address to look up

        Returns:
            ContributorStats if found, None otherwise
        """
        for contributor in self.contributors.values():
            if contributor.email.lower() == email.lower():
                return contributor
        return None

    def get_files_by_contributor(self, author_name: str) -> list[str]:
        """Get list of files a contributor has worked on.

        Args:
            author_name: Name of the contributor

        Returns:
            List of file paths the contributor has committed to
        """
        contributor = self.contributors.get(author_name)
        if not contributor:
            return []
        return sorted(contributor.files_touched)

    def get_top_contributors(self, n: int = 10) -> list[ContributorStats]:
        """Get top N contributors by commit count.

        Args:
            n: Number of top contributors to return

        Returns:
            List of ContributorStats, sorted by commit count descending
        """
        return sorted(
            self.contributors.values(),
            key=lambda c: c.total_commits,
            reverse=True,
        )[:n]
