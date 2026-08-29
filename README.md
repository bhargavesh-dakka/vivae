# Viva Reviewer

An AI-powered viva examiner that reads your project documents first, then conducts a structured, evidence-backed oral examination. Designed for students in any academic discipline -- software engineering, science, business, or engineering -- who want to practice or be assessed on their project work.

The system studies your uploaded documents, builds a knowledge graph of claims and evidence, and then interviews you using adaptive questions grounded in what you actually submitted. Answers are transcribed, analysed in real time, and scored at the end with per-competency breakdowns.

---

## Screenshots

### Sign in / Landing
![Landing page](UI%20Screenshots/landing.png)

### Upload Sources
![Knowledge ingestion](UI%20Screenshots/knowledge%20ingestion.png)

### Interview Plan
![Interview plan](UI%20Screenshots/plan.png)

### Live Viva — Questions
![Questions page](UI%20Screenshots/questions%20page.png)

### Transcript
![Transcript](UI%20Screenshots/transcript.png)

### Evaluation Report
![Evaluation](UI%20Screenshots/eval.png)

---

## Table of Contents

- [How It Works](#how-it-works)
- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [Usage](#usage)
- [API Reference](#api-reference)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)

---

## How It Works

1. **Upload sources** -- Submit your project report, slides, code repository, or any combination of PDF, PPTX, DOCX, TXT, and Markdown files. A GitHub repository URL is accepted for software projects.
2. **Knowledge preparation** -- The system parses all documents, extracts claims, maps evidence provenance, and builds a structured knowledge context.
3. **Live viva** -- An AI interviewer asks adaptive questions based on the knowledge context. Questions follow the thread of your answers and probe claims found in your documents.
4. **Real-time analysis** -- Each answer is transcribed and analysed against the knowledge graph. Competency signals are accumulated across the session.
5. **Evaluation** -- After the session the evaluator agent produces a structured score report with per-competency scores, confidence levels, supporting evidence, and identified weaknesses.

Scores are subject to a coverage cap enforced server-side: a candidate who answers only one or two questions cannot score above a defined ceiling regardless of answer quality, because the examiner cannot assess the full range of competencies.

---

## Features

**Document ingestion**
- PDF, DOCX, PPTX, TXT, and Markdown files
- GitHub repository import with AST-level code parsing
- Python and JavaScript/TypeScript function and class extraction
- Git history analysis for project ownership verification

**AI agents**
- Interviewer agent with adaptive question selection and topic tracking
- Response analysis agent that scores competency signals per answer
- Devil's Advocate agent that challenges weak or unverified claims every third turn
- Evaluator agent that produces a structured JSON score report

**Voice support** (optional)
- Speech-to-text via ElevenLabs Scribe for voice answers
- Text-to-speech via ElevenLabs for spoken questions
- Full voice turn handled in a single API call

**Domain adaptability**
- Software Engineering, Mechanical/Civil/Electrical Engineering, Science/Research, Business/Management presets
- Competency rubrics adapt automatically to the selected domain
- Non-code projects are handled without requiring a GitHub repository

**Scoring integrity**
- Server-side coverage cap: 1 answer max 4.0, 2 answers max 5.5, 3 answers max 6.5, 4 answers max 7.5, 5 or more answers uncapped
- Untested competency dimensions are capped at 3.0 with LOW confidence
- LLM scores are validated and clamped in Python regardless of model output

**LLM provider flexibility**
- Ollama (local, no API key required)
- Groq (cloud, fast inference)
- OpenRouter (cloud, access to many models)
- Google Gemini (cloud)
- Automatic fallback chain: configure multiple providers and the system tries each in order

---

## Architecture

```
viva-reviewer/
├── apps/
│   ├── api/          FastAPI backend (REST + JWT auth)
│   └── web/          React + Vite frontend (single-page, no framework router)
├── agents/
│   ├── interviewer/        Adaptive question generation
│   ├── response_analysis/  Per-turn competency scoring
│   ├── devils_advocate/    Weak claim detection
│   ├── evaluator/          Final structured evaluation
│   └── prompts/            Markdown prompt files for all agents
├── ingestion/
│   ├── pdf/          Document conversion via MarkItDown
│   ├── code/         Python and JavaScript AST parsers
│   ├── git/          Git log and authorship analysis
│   └── github/       GitHub repository import
├── knowledge/
│   ├── project_model/  Pydantic data models
│   └── extraction/     Claim extraction from documents
├── evaluation/         Rubric and scoring models
├── voice/
│   ├── stt/          Speech-to-text (ElevenLabs Scribe)
│   └── tts/          Text-to-speech (ElevenLabs)
└── tests/            122 unit and integration tests
```

The backend is a stateless FastAPI application. Interview state is persisted as JSON files under `storage/`. The frontend communicates entirely through the REST API using JWT bearer tokens.

---

## Prerequisites

| Requirement | Minimum version | Notes |
|---|---|---|
| Python | 3.10 | Required |
| Node.js | 18 | Required for frontend |
| Git | any | Required for Git analysis features |
| Ollama | any | Optional, recommended for local development |

At least one LLM provider must be configured. Ollama with `llama3.1` works offline and requires no API key.

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-org/viva-reviewer.git
cd viva-reviewer
```

### 2. Create and activate a Python virtual environment

**Linux / macOS**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell)**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation due to execution policy:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Windows (cmd)**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

### 3. Install Python dependencies

```bash
pip install --upgrade pip
pip install -e ".[agents,dev]"
```

This installs:
- **Core**: FastAPI, Uvicorn, Pydantic v2, PyJWT, MarkItDown (PDF/PPTX/DOCX)
- **Agents**: DeepAgents, LangChain with Ollama, OpenAI-compatible, and Google Gemini adapters
- **Dev**: pytest, pytest-asyncio, httpx, ruff

### 4. Install frontend dependencies

```bash
cd apps/web
npm install
cd ../..
```

---

## Configuration

### 1. Create the environment file

```bash
cp .env.example .env
```

On Windows:
```powershell
Copy-Item .env.example .env
```

### 2. Configure authentication (required)

Edit `.env` and set your login credentials and a secure JWT secret:

```env
AUTH_EMAIL=you@example.com
AUTH_PASSWORD=a-strong-password
JWT_SECRET=replace-with-a-long-random-string
JWT_EXPIRE_MINUTES=480
```

Generate a secure JWT secret:

```bash
# Linux / macOS
openssl rand -base64 32

# Python (any platform)
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3. Configure an LLM provider (at least one required)

#### Ollama (local, no API key)

Install Ollama from https://ollama.ai then pull a model:

```bash
ollama pull llama3.1
```

Set in `.env`:
```env
LLM_PROVIDER_ORDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1
```

#### Groq (cloud, fast)

Get a free API key at https://console.groq.com

```env
LLM_PROVIDER_ORDER=groq
GROQ_MODEL=llama-3.1-8b-instant
GROQ_API_KEY=your-key-here
```

#### OpenRouter (cloud, many models)

Get an API key at https://openrouter.ai

```env
LLM_PROVIDER_ORDER=openrouter
OPENROUTER_MODEL=openai/gpt-4o-mini
OPENROUTER_API_KEY=your-key-here
```

#### Google Gemini (cloud)

Get an API key at https://makersuite.google.com/app/apikey

```env
LLM_PROVIDER_ORDER=gemini
GEMINI_MODEL=gemini-2.0-flash
GEMINI_API_KEY=your-key-here
```

#### Provider fallback chain

Configure multiple providers separated by commas. The system tries each in order until one responds successfully:

```env
LLM_PROVIDER_ORDER=ollama,groq,gemini
```

### 4. Configure voice features (optional)

Voice answers and spoken questions require an ElevenLabs account. Get an API key at https://elevenlabs.io and find your voice ID in the ElevenLabs dashboard.

```env
ELEVENLABS_API_KEY=your-key-here
ELEVENLABS_VOICE_ID=your-voice-id
ELEVENLABS_MODEL_ID=eleven_v3
ELEVENLABS_STT_MODEL_ID=scribe_v2
```

Voice features are entirely optional. The system falls back to text-only mode when ElevenLabs keys are absent.

### 5. Storage and upload limits

```env
STORAGE_PATH=storage
MAX_UPLOAD_BYTES=26214400
MAX_AUDIO_BYTES=26214400
```

The `storage/` directory is created automatically on first run.

---

## Running the Application

Two terminals are required: one for the backend and one for the frontend.

### Terminal 1 -- Backend

```bash
# Activate virtual environment
source .venv/bin/activate   # Linux / macOS
# or
.\.venv\Scripts\Activate.ps1  # Windows PowerShell

# Start the API server with auto-reload
python -m uvicorn apps.api.main:app --reload
```

The backend will be available at:
- API root: http://127.0.0.1:8000
- Interactive API docs (Swagger): http://127.0.0.1:8000/docs
- Alternative docs (ReDoc): http://127.0.0.1:8000/redoc

### Terminal 2 -- Frontend

```bash
cd apps/web
npm run dev
```

The frontend will be available at http://localhost:5173.

---

## Usage

### Step 01 -- Upload sources

Log in with the credentials set in `.env`. On the Sources page:

- Paste a GitHub repository URL for software projects (optional for other domains)
- Drag and drop documents or click to browse -- PDF, PPTX, DOCX, TXT, MD are accepted
- Select a domain from the dropdown: Software Engineering, Engineering, Science, or Business
- Click "Prepare knowledge" to process your sources

### Step 02 -- Preparation

The system parses your documents, extracts claims, and builds a knowledge context. Once preparation is complete, review the interview plan and click "Start viva".

### Step 03 -- Live viva

The AI examiner asks questions grounded in your project materials. A 20-minute countdown timer is displayed. You can:

- Click "Answer by voice" to record a spoken response (requires ElevenLabs configuration)
- Click the skip button to move to the next question without answering
- Click "End session and evaluate" at any time to stop early

When the timer reaches zero the session is automatically submitted.

### Step 04 -- Transcript

Review the full conversation transcript after the session ends.

### Step 05 -- Evaluation

View your scored evaluation:

- Overall score out of 10
- Per-competency breakdown with confidence levels (HIGH / MEDIUM / LOW)
- Evidence highlights from the transcript
- Identified gaps and weaknesses
- A coverage cap warning if the session was cut short

---

## API Reference

Full interactive documentation is available at http://127.0.0.1:8000/docs when the backend is running.

### Authentication

| Method | Path | Description |
|---|---|---|
| POST | /auth/login | Exchange credentials for a JWT bearer token |
| GET | /auth/me | Verify the current token and return the user email |

### Document processing

| Method | Path | Description |
|---|---|---|
| POST | /documents | Upload a single document |
| POST | /documents/batch | Upload multiple documents |
| POST | /repositories/github | Import a GitHub repository |
| GET | /documents/{id}/markdown | Retrieve the converted Markdown for a document |

### Knowledge

| Method | Path | Description |
|---|---|---|
| POST | /knowledge/context | Build a knowledge context from uploaded documents |

### Interviews

| Method | Path | Description |
|---|---|---|
| POST | /interviews | Create a new interview session |
| GET | /interviews/{id} | Retrieve current interview state |
| POST | /interviews/{id}/next | Get the next interviewer question |
| POST | /interviews/{id}/responses | Submit a text answer |
| POST | /interviews/{id}/voice-turn | Submit a voice answer (STT + question + TTS in one call) |
| POST | /interviews/{id}/evaluate | Generate the final evaluation report |

All endpoints except `/auth/login` and `/health` require a `Bearer` token in the `Authorization` header.

---

## Testing

```bash
# Run the full test suite
python -m pytest tests/ -v

# Run a specific module
python -m pytest tests/test_interviews.py -v

# Run with coverage
python -m pytest tests/ --cov=apps --cov=agents --cov=ingestion --cov=knowledge --cov=evaluation
```

The test suite covers:

| Module | Tests |
|---|---|
| Authentication and JWT | test_auth.py |
| Interview state and API | test_interviews.py |
| Evaluator agent | test_evaluator.py |
| Python AST parser | test_python_parser.py |
| JavaScript/TypeScript parser | test_javascript_parser.py |
| Code analyzer | test_code_analyzer.py |
| Git history analyzer | test_git_analyzer.py |
| Project ownership | test_project_ownership.py |
| Evidence provenance | test_evidence_provenance.py |
| Evidence builder | test_evidence_builder.py |
| Document converter | test_enhanced_converter.py |
| Claim extractor | test_claim_extractor.py |

All 122 tests should pass on a clean install.

---

## Project Structure

```
viva-reviewer/
├── apps/
│   ├── api/
│   │   ├── main.py             REST API routes, agent orchestration
│   │   ├── auth.py             JWT issuance and verification
│   │   ├── interview_store.py  JSON file persistence for interview state
│   │   └── settings.py         Pydantic settings, reads from .env
│   └── web/
│       ├── src/
│       │   ├── main.jsx        App state, routing, API client
│       │   ├── views.jsx       All page components (Login, Sources, Viva, etc.)
│       │   ├── styles.css      Design system tokens and component styles
│       │   ├── fit.css         Viewport-locked layout rules
│       │   ├── scale.css       Fluid width scaling with clamp()
│       │   └── viewport.css    Compact overrides for various screen sizes
│       └── package.json
├── agents/
│   ├── interviewer/            Adaptive question generation agent
│   ├── response_analysis/      Per-turn competency signal extraction
│   ├── devils_advocate/        Weak claim detection (runs every 3 turns)
│   ├── evaluator/              Final structured evaluation agent
│   ├── model_provider.py       Provider abstraction (Ollama, Groq, OpenRouter, Gemini)
│   └── prompts/
│       ├── interviewer.md      Interviewer agent system prompt
│       ├── response_analysis.md  Response analyser system prompt
│       ├── evaluator.md        Evaluator system prompt with scoring rules
│       └── devils_advocate.md  Devil's Advocate system prompt
├── ingestion/
│   ├── pdf/                    MarkItDown-based document converter
│   ├── code/                   Python and JavaScript/TypeScript AST parsers
│   ├── git/                    Git log parsing and authorship analysis
│   └── github/                 GitHub repository import
├── knowledge/
│   ├── project_model/          Pydantic models (InterviewState, Evidence, Claim, etc.)
│   └── extraction/             Claim extraction from parsed documents
├── evaluation/
│   └── models.py               Rubric, EvaluationResult, EvaluationReport models
├── voice/
│   ├── stt/                    ElevenLabs Scribe speech-to-text
│   └── tts/                    ElevenLabs text-to-speech
├── tests/                      122 unit and integration tests
├── storage/                    Runtime document and interview storage (git-ignored)
├── .env.example                Environment variable template
├── pyproject.toml              Python package and dependency definitions
└── SETUP.md                    Detailed developer setup notes
```

---

## Troubleshooting

**Port 8000 already in use**

```bash
python -m uvicorn apps.api.main:app --reload --port 8001
```

**Ollama not responding**

```bash
# Check if the service is running
curl http://localhost:11434/api/tags

# Start the service
ollama serve
```

**Import errors after install**

```bash
pip install -e ".[agents,dev]" --force-reinstall
```

**Frontend cannot reach the backend**

- Confirm the backend is running on http://127.0.0.1:8000
- The CORS policy allows only `http://localhost:5173` and `http://127.0.0.1:5173` by default
- Check the browser console for CORS or network errors

**PowerShell script execution blocked**

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Node modules installation fails**

```bash
rm -rf node_modules package-lock.json
npm install
```

---

## Contributing

Contributions are welcome. Please follow these steps:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Make your changes with tests covering new behaviour
4. Run the full test suite: `python -m pytest tests/ -v`
5. Run the linter: `python -m ruff check .`
6. Commit your changes with a clear message
7. Open a pull request against `main`

**Code style**

- Python: formatted with `ruff`, line length 100, target Python 3.10
- JavaScript: plain React with no additional framework dependencies

**Agent prompts**

Prompt files live in `agents/prompts/`. Changes to prompts should include corresponding test assertions to verify the agent's output structure has not regressed.

---

## License

This project is released under the MIT License. See `LICENSE` for the full text.
