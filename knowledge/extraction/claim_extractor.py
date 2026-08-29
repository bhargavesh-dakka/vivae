"""Enhanced claim extraction with detailed provenance tracking."""

import re
from pathlib import Path
from uuid import UUID

from knowledge.project_model.evidence_builder import EvidenceBuilder
from knowledge.project_model.models import Claim, Evidence, SourceType
from ingestion.pdf.enhanced_converter import EnhancedDocumentMetadata, find_line_metadata


class ClaimExtractor:
    """Extract claims from documents with detailed provenance."""

    # Patterns that indicate claims about experience/contributions
    CLAIM_PATTERNS = [
        # Direct claims
        r"\b(I|we)\s+(built|developed|created|designed|implemented|led|managed|architected)\b",
        r"\b(I|we)\s+(am|are|was|were)\s+responsible\s+for\b",
        r"\b(my|our)\s+(role|contribution|work|project)\b",
        
        # Experience statements
        r"\b(worked\s+on|experience\s+with|expertise\s+in)\b",
        r"\b(\d+)\s+(years?|months?)\s+(of\s+)?(experience|working)\b",
        
        # Technical accomplishments
        r"\b(achieved|accomplished|delivered|shipped|launched|deployed)\b",
        r"\b(improved|optimized|reduced|increased|scaled)\b",
        
        # Leadership/collaboration
        r"\b(led\s+(?:a\s+)?team|mentored|supervised|collaborated\s+with)\b",
    ]

    # Keywords that indicate technical content
    TECHNICAL_KEYWORDS = [
        # Languages
        "python", "javascript", "typescript", "java", "go", "rust", "c++",
        # Frameworks
        "react", "django", "flask", "fastapi", "node", "express", "spring",
        # Technologies
        "docker", "kubernetes", "aws", "azure", "gcp", "microservices",
        "api", "rest", "graphql", "database", "sql", "nosql", "redis",
        # Practices
        "ci/cd", "devops", "agile", "scrum", "tdd", "testing",
    ]

    def __init__(self, min_claim_length: int = 20, max_claim_length: int = 500):
        """Initialize claim extractor.

        Args:
            min_claim_length: Minimum characters for a valid claim
            max_claim_length: Maximum characters for a single claim
        """
        self.min_claim_length = min_claim_length
        self.max_claim_length = max_claim_length
        self._claim_regex = re.compile(
            "|".join(f"({pattern})" for pattern in self.CLAIM_PATTERNS),
            re.IGNORECASE,
        )

    def extract_from_document(
        self,
        document_id: UUID,
        markdown_path: Path,
        metadata: EnhancedDocumentMetadata | None,
        source_type: SourceType,
    ) -> tuple[list[Claim], list[Evidence]]:
        """Extract claims and evidence from a document with provenance.

        Args:
            document_id: ID of the source document
            markdown_path: Path to converted markdown file
            metadata: Document metadata with page/slide info
            source_type: Type of source document

        Returns:
            Tuple of (claims_list, evidence_list)
        """
        markdown_text = markdown_path.read_text(encoding="utf-8")
        lines = markdown_text.split("\n")
        
        claims = []
        evidence_list = []
        
        # Extract sentences with claim patterns
        for line_num, line in enumerate(lines, start=1):
            # Skip empty lines and markdown artifacts
            if not line.strip() or line.strip().startswith("<!--"):
                continue
            
            # Check if line contains claim pattern
            if not self._claim_regex.search(line):
                continue
            
            # Extract sentences from the line
            sentences = self._extract_sentences(line)
            
            for sentence in sentences:
                if not self._is_valid_claim(sentence):
                    continue
                
                # Create evidence with provenance
                evidence = self._create_evidence(
                    document_id=document_id,
                    text_snippet=sentence,
                    line_number=line_num,
                    lines=lines,
                    metadata=metadata,
                    source_type=source_type,
                )
                evidence_list.append(evidence)
                
                # Create claim
                claim = self._create_claim(
                    statement=sentence,
                    evidence_id=evidence.id,
                )
                claims.append(claim)
        
        return claims, evidence_list

    def _extract_sentences(self, text: str) -> list[str]:
        """Extract sentences from text.

        Args:
            text: Text to extract sentences from

        Returns:
            List of sentences
        """
        # Simple sentence splitting (can be improved with NLP)
        # Split on . ! ? but not on abbreviations like "Dr." or decimals
        sentences = re.split(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?|\!)\s', text)
        return [s.strip() for s in sentences if s.strip()]

    def _is_valid_claim(self, text: str) -> bool:
        """Check if text is a valid claim.

        Args:
            text: Text to validate

        Returns:
            True if valid claim
        """
        # Check length
        if len(text) < self.min_claim_length or len(text) > self.max_claim_length:
            return False
        
        # Must contain claim pattern
        if not self._claim_regex.search(text):
            return False
        
        # Should have some substantive content (not just pronouns/articles)
        words = text.lower().split()
        content_words = [w for w in words if len(w) > 3]
        if len(content_words) < 2:
            return False
        
        return True

    def _create_evidence(
        self,
        document_id: UUID,
        text_snippet: str,
        line_number: int,
        lines: list[str],
        metadata: EnhancedDocumentMetadata | None,
        source_type: SourceType,
    ) -> Evidence:
        """Create Evidence with detailed provenance.

        Args:
            document_id: Document ID
            text_snippet: Extracted text
            line_number: Line number in markdown
            lines: All lines in document
            metadata: Document metadata
            source_type: Source type

        Returns:
            Evidence with provenance
        """
        # Get context (previous and next lines)
        context_before = ""
        context_after = ""
        if line_number > 1:
            context_before = lines[line_number - 2].strip()
        if line_number < len(lines):
            context_after = lines[line_number].strip()
        
        # Get metadata for this line
        line_meta = {}
        if metadata:
            line_meta = find_line_metadata(Path("dummy"), metadata, line_number)
        
        # Create evidence based on source type
        if source_type == SourceType.PDF:
            return EvidenceBuilder.from_pdf(
                document_id=document_id,
                text_snippet=text_snippet,
                page_number=line_meta.get("page_number", 1),
                page_count=line_meta.get("page_count"),
                section_title=line_meta.get("section_title"),
                context_before=context_before,
                context_after=context_after,
            )
        elif source_type == SourceType.PPTX:
            return EvidenceBuilder.from_pptx(
                document_id=document_id,
                text_snippet=text_snippet,
                slide_number=line_meta.get("slide_number", 1),
                slide_title=line_meta.get("slide_title"),
                slide_count=line_meta.get("slide_count"),
                context_before=context_before,
                context_after=context_after,
            )
        elif source_type == SourceType.DOCX:
            return EvidenceBuilder.from_docx(
                document_id=document_id,
                text_snippet=text_snippet,
                page_number=line_meta.get("page_number"),
                section_title=line_meta.get("section_title"),
                section_level=line_meta.get("section_level"),
                context_before=context_before,
                context_after=context_after,
            )
        else:
            # Fallback for other types
            return EvidenceBuilder.from_markdown(
                document_id=document_id,
                text_snippet=text_snippet,
                file_path=str(document_id),
                line_number=line_number,
                section_title=line_meta.get("section_title"),
                context_before=context_before,
                context_after=context_after,
            )

    def _create_claim(self, statement: str, evidence_id: UUID) -> Claim:
        """Create a Claim with metadata.

        Args:
            statement: Claim statement
            evidence_id: ID of supporting evidence

        Returns:
            Claim with metadata
        """
        # Classify claim type
        claim_type = self._classify_claim(statement)
        
        # Extract keywords
        keywords = self._extract_keywords(statement)
        
        return Claim(
            statement=statement,
            evidence_ids=[evidence_id],
            claim_type=claim_type,
            keywords=keywords,
            confidence=0.8,  # Base confidence, can be adjusted
        )

    def _classify_claim(self, text: str) -> str:
        """Classify the type of claim.

        Args:
            text: Claim text

        Returns:
            Claim type string
        """
        text_lower = text.lower()
        
        if re.search(r"\b(built|developed|created|implemented)\b", text_lower):
            return "project_contribution"
        elif re.search(r"\b(led|managed|mentored|supervised)\b", text_lower):
            return "leadership"
        elif re.search(r"\b(years?|months?)\s+(of\s+)?experience\b", text_lower):
            return "experience_duration"
        elif re.search(r"\b(achieved|improved|optimized|reduced|increased)\b", text_lower):
            return "achievement"
        elif re.search(r"\b(role|position|responsible)\b", text_lower):
            return "role"
        else:
            return "technical_skill"

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract technical keywords from claim text.

        Args:
            text: Claim text

        Returns:
            List of keywords found
        """
        text_lower = text.lower()
        keywords = []
        
        for keyword in self.TECHNICAL_KEYWORDS:
            if keyword in text_lower:
                keywords.append(keyword)
        
        # Also extract capitalized terms (likely proper nouns/technologies)
        capitalized = re.findall(r"\b[A-Z][a-z]*[A-Z]\w*\b", text)
        keywords.extend(capitalized[:5])  # Limit to 5
        
        return keywords[:10]  # Max 10 keywords

    def merge_related_claims(
        self, claims: list[Claim], evidence_list: list[Evidence]
    ) -> tuple[list[Claim], list[Evidence]]:
        """Merge claims that are very similar or related.

        Args:
            claims: List of extracted claims
            evidence_list: List of evidence

        Returns:
            Tuple of (merged_claims, evidence_list)
        """
        if not claims:
            return claims, evidence_list
        
        merged_claims = []
        seen_statements = set()
        
        for claim in claims:
            # Normalize statement for comparison
            normalized = self._normalize_for_comparison(claim.statement)
            
            # Check if we've seen a very similar claim
            if normalized not in seen_statements:
                seen_statements.add(normalized)
                merged_claims.append(claim)
            else:
                # Merge: add evidence to existing claim
                for existing_claim in merged_claims:
                    if self._normalize_for_comparison(existing_claim.statement) == normalized:
                        existing_claim.evidence_ids.extend(claim.evidence_ids)
                        break
        
        return merged_claims, evidence_list

    def _normalize_for_comparison(self, text: str) -> str:
        """Normalize text for similarity comparison.

        Args:
            text: Text to normalize

        Returns:
            Normalized text
        """
        # Convert to lowercase, remove punctuation, collapse whitespace
        normalized = text.lower()
        normalized = re.sub(r"[^\w\s]", "", normalized)
        normalized = re.sub(r"\s+", " ", normalized)
        return normalized.strip()
