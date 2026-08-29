"""Git history analyzer for extracting contribution patterns."""

import re
import subprocess
from datetime import datetime
from pathlib import Path

from ingestion.git.models import (
    CommitInfo,
    ContributorStats,
    FileContribution,
    GitHistory,
)


class GitHistoryAnalyzer:
    """Analyze Git repository history to extract contribution patterns."""

    def __init__(self, max_commits: int = 1000):
        """Initialize the analyzer.

        Args:
            max_commits: Maximum number of commits to analyze
        """
        self.max_commits = max_commits

    def analyze_repository(self, repo_path: Path) -> GitHistory:
        """Analyze a Git repository and extract contribution history.

        Args:
            repo_path: Path to the Git repository root

        Returns:
            GitHistory with extracted information

        Raises:
            ValueError: If path is not a Git repository
        """
        if not (repo_path / ".git").exists():
            raise ValueError(f"Not a Git repository: {repo_path}")

        # Get repository URL
        repo_url = self._get_remote_url(repo_path)

        history = GitHistory(repository_url=repo_url)

        # Extract commit history
        commits = self._extract_commits(repo_path)
        history.commits = commits[: self.max_commits]
        history.total_commits = len(history.commits)

        if history.commits:
            history.earliest_commit = min(c.date for c in history.commits)
            history.latest_commit = max(c.date for c in history.commits)

        # Build contributor statistics
        self._build_contributor_stats(history)

        # Build file contribution statistics
        self._build_file_contributions(history)

        return history

    def _get_remote_url(self, repo_path: Path) -> str:
        """Get the remote URL of the repository."""
        try:
            result = subprocess.run(
                ["git", "config", "--get", "remote.origin.url"],
                cwd=repo_path,
                capture_output=True,
                text=True,
                check=False,
                timeout=10,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:  # noqa: S110
            pass
        return ""

    def _extract_commits(self, repo_path: Path) -> list[CommitInfo]:
        """Extract commit history from repository."""
        commits = []

        try:
            # Get commit log with custom format
            # Format: SHA|AUTHOR|EMAIL|DATE|MESSAGE
            result = subprocess.run(
                [
                    "git",
                    "log",
                    f"-{self.max_commits}",
                    "--pretty=format:%H|%an|%ae|%ai|%s",
                    "--numstat",
                ],
                cwd=repo_path,
                capture_output=True,
                text=True,
                check=True,
                timeout=60,
            )

            # Parse output
            current_commit = None
            for line in result.stdout.split("\n"):
                line = line.strip()
                if not line:
                    if current_commit:
                        commits.append(current_commit)
                        current_commit = None
                    continue

                # Check if this is a commit header line
                if "|" in line and line.count("|") >= 4:
                    if current_commit:
                        commits.append(current_commit)

                    parts = line.split("|", 4)
                    sha, author, email, date_str, message = parts

                    # Parse date
                    try:
                        commit_date = datetime.fromisoformat(date_str.replace(" ", "T", 1))
                    except ValueError:
                        commit_date = datetime.now()

                    current_commit = CommitInfo(
                        sha=sha,
                        author=author,
                        author_email=email,
                        date=commit_date,
                        message=message,
                    )
                elif current_commit and "\t" in line:
                    # This is a file stat line: insertions\tdeletions\tfilename
                    parts = line.split("\t")
                    if len(parts) >= 3:
                        insertions_str, deletions_str, filename = parts[0], parts[1], parts[2]

                        # Handle binary files (marked with "-")
                        try:
                            insertions = int(insertions_str) if insertions_str != "-" else 0
                            deletions = int(deletions_str) if deletions_str != "-" else 0
                        except ValueError:
                            insertions, deletions = 0, 0

                        current_commit.insertions += insertions
                        current_commit.deletions += deletions
                        current_commit.files_changed.append(filename)

            # Add last commit
            if current_commit:
                commits.append(current_commit)

        except subprocess.TimeoutExpired:
            # Repository too large, return what we have
            pass
        except subprocess.CalledProcessError:
            # Git command failed, return empty list
            pass
        except Exception:  # noqa: S110
            pass

        return commits

    def _build_contributor_stats(self, history: GitHistory) -> None:
        """Build per-contributor statistics from commits."""
        for commit in history.commits:
            author = commit.author

            if author not in history.contributors:
                history.contributors[author] = ContributorStats(
                    name=author,
                    email=commit.author_email,
                )

            contributor = history.contributors[author]
            contributor.total_commits += 1
            contributor.total_insertions += commit.insertions
            contributor.total_deletions += commit.deletions
            contributor.files_touched.update(commit.files_changed)
            contributor.commit_messages.append(commit.message)

            # Update date range
            if (
                contributor.first_commit_date is None
                or commit.date < contributor.first_commit_date
            ):
                contributor.first_commit_date = commit.date
            if contributor.last_commit_date is None or commit.date > contributor.last_commit_date:
                contributor.last_commit_date = commit.date

    def _build_file_contributions(self, history: GitHistory) -> None:
        """Build per-file contribution statistics."""
        for commit in history.commits:
            for file_path in commit.files_changed:
                if file_path not in history.file_contributions:
                    history.file_contributions[file_path] = FileContribution(file_path=file_path)

                file_contrib = history.file_contributions[file_path]
                file_contrib.total_commits += 1
                file_contrib.total_lines_added += commit.insertions
                file_contrib.total_lines_deleted += commit.deletions

                # Update contributor count for this file
                author = commit.author
                file_contrib.contributors[author] = file_contrib.contributors.get(author, 0) + 1

                # Update date range
                if (
                    file_contrib.first_commit_date is None
                    or commit.date < file_contrib.first_commit_date
                ):
                    file_contrib.first_commit_date = commit.date
                if (
                    file_contrib.last_commit_date is None
                    or commit.date > file_contrib.last_commit_date
                ):
                    file_contrib.last_commit_date = commit.date

    def get_file_blame(self, repo_path: Path, file_path: str) -> dict[str, int]:
        """Get line-by-line blame information for a specific file.

        Args:
            repo_path: Path to Git repository
            file_path: Relative path to file within repository

        Returns:
            Dictionary mapping author names to number of lines they wrote
        """
        blame_stats = {}

        try:
            result = subprocess.run(
                ["git", "blame", "--line-porcelain", file_path],
                cwd=repo_path,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )

            if result.returncode == 0:
                # Parse blame output
                author_pattern = re.compile(r"^author (.+)$", re.MULTILINE)
                authors = author_pattern.findall(result.stdout)

                for author in authors:
                    blame_stats[author] = blame_stats.get(author, 0) + 1

        except Exception:  # noqa: S110
            pass

        return blame_stats

    def analyze_contributor_expertise(
        self, history: GitHistory, contributor_name: str
    ) -> dict[str, list[str]]:
        """Analyze what areas of the codebase a contributor has expertise in.

        Args:
            history: Git history to analyze
            contributor_name: Name of the contributor

        Returns:
            Dictionary mapping directory paths to list of files the contributor worked on
        """
        contributor = history.contributors.get(contributor_name)
        if not contributor:
            return {}

        # Group files by directory
        expertise_map = {}
        for file_path in contributor.files_touched:
            directory = str(Path(file_path).parent) if "/" in file_path else "."
            if directory not in expertise_map:
                expertise_map[directory] = []
            expertise_map[directory].append(file_path)

        # Sort by number of files in each directory
        return dict(sorted(expertise_map.items(), key=lambda x: len(x[1]), reverse=True))
