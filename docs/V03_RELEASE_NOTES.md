# Viva Reviewer v0.3 Release Notes

**Release Date**: August 28, 2026

## Overview

Version 0.3 introduces **code understanding and ownership verification** capabilities, transforming Viva Reviewer into a powerful tool for validating technical project claims with precision. This release adds AST parsing, Git history analysis, detailed evidence provenance, and presentation mode support.

## 🎯 Key Features

### 1. Code Understanding (AST Parsing)

Parse and analyze source code to extract structured information:

- **Python AST Parser** (`ingestion/code/python_parser.py`)
  - Extracts functions, classes, imports, decorators, docstrings
  - Captures line numbers for precise referencing
  - Uses Python's built-in `ast` module (zero external dependencies)

- **JavaScript/TypeScript Parser** (`ingestion/code/javascript_parser.py`)
  - Regex-based extraction of functions (regular + arrow)
  - Class definitions and methods
  - ES6 and CommonJS import detection
  - Supports .js, .jsx, .ts, .tsx files

- **Codebase Analyzer** (`ingestion/code/analyzer.py`)
  - Analyzes entire codebases from ZIP archives or directories
  - Builds dependency graphs
  - Identifies key modules and entry points
  - Extracts external dependencies
  - Configurable limits (max 200 files, 500KB per file)
  - Smart filtering (skips node_modules, .venv, __pycache__, etc.)

**Models**: `CodeFile`, `FunctionSignature`, `ClassDefinition`, `ImportStatement`, `CodebaseStructure`, `DependencyGraph`

**Tests**: 25 tests covering Python/JS parsing and codebase analysis

### 2. Git History Analysis

Analyze Git repositories to extract contribution patterns:

- **Git History Analyzer** (`ingestion/git/analyzer.py`)
  - Extracts commit history via `git log` with numstat
  - Per-contributor statistics (commits, insertions, deletions, files touched)
  - Per-file contribution tracking (primary author, commit breakdown)
  - Line-level attribution via `git blame`
  - Directory-based expertise mapping
  - Configurable max commits limit (default 1000)

**Models**: `CommitInfo`, `FileContribution`, `ContributorStats`, `GitHistory`

**Tests**: 13 tests covering repository analysis and contributor tracking

### 3. Project Ownership Verification

Combine code structure and Git history for ownership validation:

- **ProjectOwnership Model** (`knowledge/project_model/ownership.py`)
  - Integrates `CodebaseStructure` + `GitHistory`
  - File-level ownership (primary author, confidence scoring)
  - Component-level ownership (functions/classes with attribution)
  - Claim verification: match "I built X" claims against actual Git history
  - Fuzzy name matching (handles email variations, case differences)
  - Confidence calculation based on commit dominance

**Verification Statuses**:
- ✅ `verified`: Claim matches Git history
- ⚠️ `partially_verified`: Mixed evidence
- ❌ `contradicted`: Git history shows different author
- ❓ `unknown`: Insufficient data

**Models**: `ProjectOwnership`, `FileOwnership`, `ComponentOwnership`, `OwnershipClaim`

**Tests**: 12 tests covering ownership integration and claim verification

### 4. Enhanced Evidence with Provenance

Precise source tracking for all extracted evidence:

- **Provenance Model** (`knowledge/project_model/models.py`)
  - **PDF/DOCX**: page_number, page_count, section_title
  - **PPTX**: slide_number, slide_title, slide_count
  - **Code**: file_path, line_number, line_end, function_name, class_name
  - **All types**: section_title, section_level, char_offset, char_length

- **Human-Readable References**
  - "page 5 of 20"
  - "slide 3: Architecture Overview (of 15)"
  - "auth.py:42 in function authenticate"

- **Enhanced Evidence Model**
  - `provenance: Provenance` field for detailed location data
  - `context_before` / `context_after` for surrounding text
  - `extracted_at` timestamp
  - `get_reference()` method for formatted display

- **EvidenceBuilder** helper class
  - `from_pdf()`, `from_pptx()`, `from_code()`, `from_docx()`, `from_markdown()`
  - Automatic provenance creation
  - Context extraction

**Tests**: 33 tests covering provenance tracking and evidence building

### 5. Document Metadata Preservation

Enhanced document conversion that preserves structural information:

- **convert_with_metadata()** (`ingestion/pdf/enhanced_converter.py`)
  - Returns both `Document` and `EnhancedDocumentMetadata`
  - Tracks page breaks, slide breaks (with titles), section headings
  - Inserts HTML comment markers for later reference

- **Metadata Processors**:
  - **PDF**: Explicit page markers + heading tracking + estimated breaks (50 lines/page)
  - **PPTX**: Slide headings (H1/H2) + horizontal rules → slide breaks
  - **DOCX**: Heading extraction + page estimation (~40 lines/page)

- **find_line_metadata()** helper
  - Look up page/slide/section for any line number
  - Used during claim extraction for precise provenance

**Tests**: 18 tests covering metadata preservation and lookup

### 6. Structured Claim Extraction

Intelligent extraction of project claims with full provenance:

- **ClaimExtractor** (`knowledge/extraction/claim_extractor.py`)
  - 15+ regex patterns: "I built", "I led", "experience with", achievements
  - 50+ technical keywords: languages, frameworks, cloud platforms, practices
  - Line-by-line processing with provenance tracking
  - Automatic claim classification:
    - `project_contribution`
    - `leadership`
    - `experience_duration`
    - `achievement`
    - `role`
    - `technical_skill`
  - Keyword extraction (technical terms + capitalized nouns)
  - Duplicate claim merging via normalization

**Tests**: 18 tests covering extraction, classification, and merging

### 7. Agent Enhancements

All interview agents updated to leverage code understanding:

- **Interviewer Agent**
  - Code-specific questioning guidelines
  - Ask about specific implementations (function/class names)
  - Probe design decisions and technical trade-offs
  - Reference line numbers and file paths
  - Test ownership via implementation details
  - Examples: "Walk me through the `authenticate()` function in auth.py"

- **Devil's Advocate Agent**
  - Code-level inconsistency detection:
    - **Ownership contradictions**: Claim vs Git history mismatch
    - **Implementation mismatches**: Claimed tech vs actual codebase
    - **Technical depth gaps**: Vague claims about complex components
    - **Timeline inconsistencies**: "Recently worked on" vs old commits
  - Added `inconsistency_type` field to `WeakClaim` model
  - Examples: "You claim you built auth.py, but Git shows Alice as primary author (47 of 52 commits)"

- **Response Analysis Agent**
  - Presentation mode support:
    - Tracks slides mentioned in answers
    - Tracks code components referenced
    - Flags vague answers when specific references available
    - `specific_provenance` boolean (precise vs vague)
  - Added optional `source_references` field to output

- **Context Builder**
  - Accepts `project_ownership: ProjectOwnership` parameter
  - Generates code summary for interviewer:
    - Language distribution
    - Key modules and dependencies
    - Sample functions/classes (max 10 each)
    - Top contributors with stats
    - Component ownership samples

## 📊 Test Coverage

**v0.3 adds 119 new tests**:
- `test_python_parser.py`: 7 tests
- `test_javascript_parser.py`: 8 tests
- `test_code_analyzer.py`: 10 tests
- `test_git_analyzer.py`: 13 tests
- `test_project_ownership.py`: 12 tests
- `test_evidence_provenance.py`: 20 tests
- `test_evidence_builder.py`: 13 tests
- `test_enhanced_converter.py`: 18 tests
- `test_claim_extractor.py`: 18 tests

**Total test suite**: 139 tests (20 from v0.2 + 119 new)

## 🏗️ Architecture

### New Modules

```
ingestion/
  code/           # AST parsing and codebase analysis
    models.py
    python_parser.py
    javascript_parser.py
    parser_factory.py
    analyzer.py
  git/            # Git history and contribution analysis
    models.py
    analyzer.py
  pdf/
    enhanced_converter.py  # Metadata-preserving conversion

knowledge/
  extraction/     # Structured claim extraction
    claim_extractor.py
  project_model/
    ownership.py          # Ownership verification
    evidence_builder.py   # Provenance helpers
    context.py           # Enhanced with code summary

tests/
  test_*_parser.py
  test_code_analyzer.py
  test_git_analyzer.py
  test_project_ownership.py
  test_evidence_*.py
  test_enhanced_converter.py
  test_claim_extractor.py
```

### Integration Pattern

```python
# 1. Convert documents with metadata
document, metadata = convert_with_metadata(content, filename, storage_path)

# 2. Analyze codebase
codebase = CodebaseAnalyzer().analyze_zip_archive(zip_content, repo_url)

# 3. Analyze Git history
git_history = GitHistoryAnalyzer().analyze_repository(repo_path)

# 4. Build ownership model
ownership = ProjectOwnership(project_name="MyProject")
ownership.add_codebase(codebase)
ownership.add_git_history(git_history)

# 5. Extract claims with provenance
extractor = ClaimExtractor()
claims, evidence = extractor.extract_from_document(
    document_id, markdown_path, metadata, source_type
)

# 6. Build context for interviewer
context = build_knowledge_context(
    KnowledgeContextRequest(
        project_name="MyProject",
        markdown=markdown_text,
        project_ownership=ownership
    )
)
```

## 🔄 Breaking Changes

None. All v0.3 features are additive and backward compatible.

### Deprecations

- **Legacy Evidence location**: The generic `location="converted-markdown"` format still works but is deprecated. New code should use the `provenance` field for detailed location tracking.

## 📝 API Changes

No new API endpoints in v0.3. All components are built as standalone modules ready for future integration.

### Planned for v0.4

- `POST /code/analyze` - Upload code archive for analysis
- `POST /git/analyze` - Analyze Git repository
- `POST /ownership/verify` - Verify ownership claims
- Integration into existing `/interviews` flow

## 🐛 Bug Fixes

- Fixed: Evidence now properly tracks source type and location
- Fixed: Claim extraction handles multi-line statements correctly
- Fixed: Git analyzer handles binary files gracefully

## ⚡ Performance

- AST parsing limited to 200 files, 500KB per file
- Git history limited to 1000 commits by default
- Code analysis skips common directories (node_modules, .venv, etc.)
- Estimated page/slide breaks prevent full document parsing

## 🔒 Security

No new security considerations. Existing JWT authentication applies.

## 📚 Documentation

- Updated `PROJECT_STATUS.md` with v0.3 features
- Added detailed v0.3 section with all phases
- Updated test count and coverage information
- Added v0.4 roadmap

## 🎓 Use Cases

### Code Project Viva

Upload candidate's resume + GitHub repository:
- System extracts "I built the authentication system"
- Git analysis shows Alice is primary author
- Interviewer asks: "The Git history shows Alice wrote most of auth.py. What was your specific contribution?"

### Presentation Mode

Upload PowerPoint presentation:
- System tracks slide numbers during extraction
- Candidate answers vaguely
- Interviewer follows up: "On slide 3, you showed a microservices diagram. Walk me through how those services communicate."

### Ownership Verification

Candidate claims: "I architected the payment processing module"
- System finds `PaymentProcessor` class in `billing/payment.py:127`
- Git history shows candidate has 2 commits, Bob has 45 commits
- Devil's Advocate flags this as `ownership` inconsistency
- Interviewer probes for clarification

## 🚀 Migration Guide

No migration required. v0.3 is fully backward compatible with v0.2.

### Adopting New Features

To use code understanding in your interview flow:

```python
# Option 1: Use enhanced converter
from ingestion.pdf import convert_with_metadata

document, metadata = convert_with_metadata(content, filename, storage_path)

# Option 2: Analyze code
from ingestion.code.analyzer import CodebaseAnalyzer

analyzer = CodebaseAnalyzer()
codebase = analyzer.analyze_zip_archive(zip_content, repo_url)

# Option 3: Build ownership model
from knowledge.project_model.ownership import ProjectOwnership

ownership = ProjectOwnership(project_name="Project")
ownership.add_codebase(codebase)
ownership.add_git_history(git_history)

# Option 4: Verify claims
claim_result = ownership.verify_ownership_claim(
    claim_text="I built the auth system",
    claimed_author="john.doe@example.com",
    component_name="authenticate"
)
```

## 🙏 Acknowledgments

v0.3 represents a major step forward in evidence-based technical interviews, enabling precise verification of project ownership and technical contributions.

## 📞 Support

For questions or issues, refer to:
- `PROJECT_STATUS.md` - Complete system documentation
- `plan.md` - Project roadmap
- Test files - Usage examples for all features

---

**Next Release**: v0.4 will focus on API integration and real-time ownership verification during interviews.
