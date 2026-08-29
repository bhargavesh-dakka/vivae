"""Project ownership model combining code structure and Git history."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from ingestion.code.models import CodebaseStructure, CodeFile, FunctionSignature
from ingestion.git.models import GitHistory


@dataclass
class FileOwnership:
    """Ownership information for a single file."""

    file_path: str
    primary_author: str
    primary_author_email: str = ""
    commit_count: int = 0
    lines_contributed: int = 0
    last_modified: datetime | None = None
    all_contributors: dict[str, int] = field(default_factory=dict)  # author -> commit count


@dataclass
class ComponentOwnership:
    """Ownership information for a specific code component (function, class, module)."""

    component_type: str  # "function", "class", "module"
    component_name: str
    file_path: str
    line_number: int
    primary_author: str | None = None
    confidence: float = 0.0  # 0.0-1.0, based on how definitively we can attribute


@dataclass
class OwnershipClaim:
    """A verifiable claim about project ownership."""

    claim_text: str
    claimed_author: str
    component_type: str  # "file", "function", "class", "module", "feature"
    component_name: str
    verification_status: str  # "verified", "partially_verified", "contradicted", "unknown"
    confidence: float = 0.0
    evidence: list[str] = field(default_factory=list)


class ProjectOwnership(BaseModel):
    """Complete ownership model for a project, combining code and Git data."""

    project_id: UUID = Field(default_factory=uuid4)
    project_name: str
    repository_url: str = ""
    
    # Code structure
    codebase: CodebaseStructure | None = None
    
    # Git history
    git_history: GitHistory | None = None
    
    # Ownership mappings
    file_ownership: dict[str, FileOwnership] = Field(default_factory=dict)
    component_ownership: list[ComponentOwnership] = Field(default_factory=list)
    
    # Verification data
    verified_claims: list[OwnershipClaim] = Field(default_factory=list)
    
    # Metadata
    analyzed_at: datetime = Field(default_factory=datetime.now)

    class Config:
        arbitrary_types_allowed = True

    def add_codebase(self, codebase: CodebaseStructure) -> None:
        """Add code structure information to the ownership model.

        Args:
            codebase: Analyzed codebase structure
        """
        self.codebase = codebase
        if codebase.repository_url:
            self.repository_url = codebase.repository_url

    def add_git_history(self, git_history: GitHistory) -> None:
        """Add Git history information to the ownership model.

        Args:
            git_history: Analyzed Git history
        """
        self.git_history = git_history
        if git_history.repository_url and not self.repository_url:
            self.repository_url = git_history.repository_url
        
        # Build file ownership from Git history
        self._build_file_ownership()
        
        # Build component ownership by combining code structure + Git history
        self._build_component_ownership()

    def _build_file_ownership(self) -> None:
        """Build file-level ownership information from Git history."""
        if not self.git_history:
            return
        
        for file_path, file_contrib in self.git_history.file_contributions.items():
            primary_author = self.git_history.get_file_primary_author(file_path)
            if not primary_author:
                continue
            
            contributor = self.git_history.contributors.get(primary_author)
            email = contributor.email if contributor else ""
            
            self.file_ownership[file_path] = FileOwnership(
                file_path=file_path,
                primary_author=primary_author,
                primary_author_email=email,
                commit_count=file_contrib.total_commits,
                lines_contributed=file_contrib.total_lines_added,
                last_modified=file_contrib.last_commit_date,
                all_contributors=file_contrib.contributors.copy(),
            )

    def _build_component_ownership(self) -> None:
        """Build component-level ownership by matching code structure with Git blame."""
        if not self.codebase or not self.git_history:
            return
        
        for code_file in self.codebase.files:
            # Get file-level primary author
            file_owner = self.file_ownership.get(code_file.file_path)
            if not file_owner:
                continue
            
            # Add function ownership
            for func in code_file.functions:
                self.component_ownership.append(
                    ComponentOwnership(
                        component_type="function",
                        component_name=func.name,
                        file_path=code_file.file_path,
                        line_number=func.line_number,
                        primary_author=file_owner.primary_author,
                        confidence=self._calculate_ownership_confidence(file_owner),
                    )
                )
            
            # Add class ownership
            for cls in code_file.classes:
                self.component_ownership.append(
                    ComponentOwnership(
                        component_type="class",
                        component_name=cls.name,
                        file_path=code_file.file_path,
                        line_number=cls.line_number,
                        primary_author=file_owner.primary_author,
                        confidence=self._calculate_ownership_confidence(file_owner),
                    )
                )

    def _calculate_ownership_confidence(self, file_owner: FileOwnership) -> float:
        """Calculate confidence score for ownership attribution.

        High confidence if:
        - One author has dominant commit count
        - Recent modifications
        - Many commits to the file

        Args:
            file_owner: File ownership information

        Returns:
            Confidence score 0.0-1.0
        """
        if not file_owner.all_contributors:
            return 0.0
        
        total_commits = sum(file_owner.all_contributors.values())
        if total_commits == 0:
            return 0.0
        
        # Primary author's commit percentage
        primary_commits = file_owner.all_contributors.get(file_owner.primary_author, 0)
        ownership_ratio = primary_commits / total_commits
        
        # Boost confidence if there are many commits (more data)
        commit_factor = min(1.0, file_owner.commit_count / 10.0)
        
        # Combine factors
        confidence = (ownership_ratio * 0.7) + (commit_factor * 0.3)
        
        return min(1.0, confidence)

    def verify_ownership_claim(
        self,
        claim_text: str,
        claimed_author: str,
        component_name: str,
        component_type: str = "auto",
    ) -> OwnershipClaim:
        """Verify a claim about who built a specific component.

        Args:
            claim_text: The claim being made (e.g., "I built the authentication system")
            claimed_author: Name or email of the person claiming ownership
            component_name: Name of the component (function, class, or module name)
            component_type: Type of component or "auto" to detect

        Returns:
            OwnershipClaim with verification status and evidence
        """
        claim = OwnershipClaim(
            claim_text=claim_text,
            claimed_author=claimed_author,
            component_type=component_type,
            component_name=component_name,
            verification_status="unknown",
        )
        
        # Find matching components
        matches = [
            comp
            for comp in self.component_ownership
            if component_name.lower() in comp.component_name.lower()
            or comp.component_name.lower() in component_name.lower()
        ]
        
        if not matches:
            claim.verification_status = "unknown"
            claim.evidence.append(f"No component found matching '{component_name}'")
            return claim
        
        # Check if claimed author matches
        verified_count = 0
        contradicted_count = 0
        
        for match in matches:
            if not match.primary_author:
                continue
            
            # Check if names match (fuzzy matching)
            if self._names_match(claimed_author, match.primary_author):
                verified_count += 1
                claim.evidence.append(
                    f"✓ {match.component_type} '{match.component_name}' in {match.file_path} "
                    f"(confidence: {match.confidence:.2f})"
                )
            else:
                contradicted_count += 1
                claim.evidence.append(
                    f"✗ {match.component_type} '{match.component_name}' in {match.file_path} "
                    f"attributed to {match.primary_author}"
                )
        
        # Determine verification status
        if verified_count > 0 and contradicted_count == 0:
            claim.verification_status = "verified"
            claim.confidence = sum(m.confidence for m in matches) / len(matches)
        elif verified_count > contradicted_count:
            claim.verification_status = "partially_verified"
            claim.confidence = verified_count / (verified_count + contradicted_count)
        elif contradicted_count > 0:
            claim.verification_status = "contradicted"
            claim.confidence = 0.0
        else:
            claim.verification_status = "unknown"
        
        self.verified_claims.append(claim)
        return claim

    def _names_match(self, name1: str, name2: str) -> bool:
        """Check if two names likely refer to the same person.

        Handles cases like:
        - "John Doe" vs "john.doe@example.com"
        - "John Doe" vs "jdoe"
        - Case variations

        Args:
            name1: First name or email
            name2: Second name or email

        Returns:
            True if names likely match
        """
        name1_lower = name1.lower()
        name2_lower = name2.lower()
        
        # Exact match
        if name1_lower == name2_lower:
            return True
        
        # Email match
        if "@" in name1_lower and name1_lower in name2_lower:
            return True
        if "@" in name2_lower and name2_lower in name1_lower:
            return True
        
        # Extract username from email
        email_parts1 = name1_lower.split("@")[0] if "@" in name1_lower else name1_lower
        email_parts2 = name2_lower.split("@")[0] if "@" in name2_lower else name2_lower
        
        if email_parts1 == email_parts2:
            return True
        
        # Check if one is substring of other (for partial matches)
        if len(name1_lower) > 3 and name1_lower in name2_lower:
            return True
        if len(name2_lower) > 3 and name2_lower in name1_lower:
            return True
        
        return False

    def get_author_contributions(self, author_name: str) -> dict[str, list[str]]:
        """Get all components a specific author contributed to.

        Args:
            author_name: Name or email of the author

        Returns:
            Dictionary mapping component types to lists of component names
        """
        contributions = {"functions": [], "classes": [], "files": []}
        
        # Get component-level contributions
        for comp in self.component_ownership:
            if comp.primary_author and self._names_match(author_name, comp.primary_author):
                if comp.component_type == "function":
                    contributions["functions"].append(f"{comp.component_name} ({comp.file_path})")
                elif comp.component_type == "class":
                    contributions["classes"].append(f"{comp.component_name} ({comp.file_path})")
        
        # Get file-level contributions
        for file_path, owner in self.file_ownership.items():
            if self._names_match(author_name, owner.primary_author):
                contributions["files"].append(file_path)
        
        return contributions

    def get_ownership_summary(self) -> dict[str, any]:
        """Get a summary of project ownership statistics.

        Returns:
            Dictionary with ownership statistics
        """
        if not self.git_history:
            return {}
        
        return {
            "total_files": len(self.file_ownership),
            "total_components": len(self.component_ownership),
            "total_contributors": len(self.git_history.contributors),
            "top_contributors": [
                {
                    "name": c.name,
                    "email": c.email,
                    "commits": c.total_commits,
                    "files": len(c.files_touched),
                }
                for c in self.git_history.get_top_contributors(n=5)
            ],
            "verified_claims": len(self.verified_claims),
            "claim_breakdown": {
                "verified": sum(
                    1 for c in self.verified_claims if c.verification_status == "verified"
                ),
                "partially_verified": sum(
                    1
                    for c in self.verified_claims
                    if c.verification_status == "partially_verified"
                ),
                "contradicted": sum(
                    1 for c in self.verified_claims if c.verification_status == "contradicted"
                ),
                "unknown": sum(
                    1 for c in self.verified_claims if c.verification_status == "unknown"
                ),
            },
        }
