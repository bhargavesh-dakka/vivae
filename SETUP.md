# Viva Reviewer v0.3 - Setup and Run Guide

Complete guide for setting up and running Viva Reviewer locally.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [API Documentation](#api-documentation)

## Prerequisites

### Required Software

1. **Python 3.10 or higher**
   - Check version: `python --version`
   - Download: https://www.python.org/downloads/

2. **Node.js 16 or higher** (for frontend)
   - Check version: `node --version`
   - Download: https://nodejs.org/

3. **Git** (for Git analysis features)
   - Check version: `git --version`
   - Download: https://git-scm.com/

### Optional Software

4. **Ollama** (for local LLM - recommended)
   - Download: https://ollama.ai/
   - Install a model: `ollama pull llama3.1`

## Installation

### 1. Clone or Navigate to Project

```powershell
cd "d:\Viva Reviewe"
```

### 2. Backend Setup (Python)

#### Create Virtual Environment (if not exists)

```powershell
python -m venv .venv
```

#### Activate Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If you get an execution policy error:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

#### Install Dependencies

```powershell
# Install all dependencies including agents and dev tools
python -m pip install --upgrade pip
python -m pip install -e ".[agents,dev]"
```

**Dependencies installed:**
- **Core**: FastAPI, Uvicorn, Pydantic, PyJWT, MarkItDown
- **Agents**: DeepAgents, LangChain (Ollama, OpenAI, Google Gemini)
- **Dev**: pytest, pytest-asyncio, httpx, ruff

#### Verify Installation

```powershell
python -c "import fastapi; import deepagents; print('Backend dependencies OK')"
```

### 3. Frontend Setup (React + Vite)

Navigate to the web app directory:

```powershell
cd apps\web
```

#### Install Node Dependencies

```powershell
npm install
```

**Dependencies installed:**
- React (latest)
- Vite (latest)
- Lucide React (icons)

#### Return to Project Root

```powershell
cd ..\..
```

## Configuration

### 1. Create Environment File

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

### 2. Configure Authentication (Required)

Edit `.env` and set authentication credentials:

```env
AUTH_EMAIL=your-email@example.com
AUTH_PASSWORD=your-secure-password
JWT_SECRET=your-long-random-secret-at-least-32-characters-long
JWT_EXPIRE_MINUTES=480
```

**Generate a secure JWT secret:**
```powershell
# PowerShell command to generate random secret
[Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Minimum 0 -Maximum 256 }))
```

### 3. Configure LLM Providers (Choose at least one)

#### Option A: Ollama (Local - Recommended for Development)

```env
LLM_PROVIDER_ORDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1
```

**Start Ollama:**
```powershell
# In a separate terminal
ollama serve

# Pull a model (if not already downloaded)
ollama pull llama3.1
```

#### Option B: Groq (Cloud - Fast)

```env
LLM_PROVIDER_ORDER=groq
GROQ_MODEL=llama-3.1-8b-instant
GROQ_API_KEY=your-groq-api-key
```

Get API key: https://console.groq.com/

#### Option C: OpenRouter (Cloud - Multiple Models)

```env
LLM_PROVIDER_ORDER=openrouter
OPENROUTER_MODEL=openai/gpt-4o-mini
OPENROUTER_API_KEY=your-openrouter-api-key
```

Get API key: https://openrouter.ai/

#### Option D: Google Gemini (Cloud)

```env
LLM_PROVIDER_ORDER=gemini
GEMINI_MODEL=gemini-2.0-flash
GEMINI_API_KEY=your-gemini-api-key
```

Get API key: https://makersuite.google.com/app/apikey

#### Provider Fallback Chain

You can configure multiple providers for automatic fallback:

```env
LLM_PROVIDER_ORDER=ollama,groq,openrouter,gemini
```

Viva Reviewer will try each provider in order until one succeeds.

### 4. Configure Voice (Optional)

For voice interview features, configure ElevenLabs:

```env
ELEVENLABS_API_KEY=your-elevenlabs-api-key
ELEVENLABS_VOICE_ID=your-voice-id
ELEVENLABS_MODEL_ID=eleven_v3
ELEVENLABS_STT_MODEL_ID=scribe_v2
```

Get API key: https://elevenlabs.io/

**Note**: Voice features are optional. Text interviews work without ElevenLabs.

### 5. Storage Configuration

```env
STORAGE_PATH=storage
MAX_UPLOAD_BYTES=26214400
MAX_AUDIO_BYTES=26214400
```

Storage directory will be created automatically on first run.

## Running the Application

### Start Backend (Terminal 1)

From project root with virtual environment activated:

```powershell
# Activate virtual environment if not already active
.\.venv\Scripts\Activate.ps1

# Start FastAPI server with auto-reload
python -m uvicorn apps.api.main:app --reload
```

**Backend will be available at:**
- API: http://127.0.0.1:8000
- Interactive API docs: http://127.0.0.1:8000/docs
- Alternative docs: http://127.0.0.1:8000/redoc

**You should see:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### Start Frontend (Terminal 2)

Open a new terminal and navigate to web app:

```powershell
cd "d:\Viva Reviewe\apps\web"
npm run dev
```

**Frontend will be available at:**
- Web app: http://localhost:5173

**You should see:**
```
  VITE v5.x.x  ready in xxx ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
  ➜  press h + enter to show help
```

### Access the Application

1. Open browser: http://localhost:5173
2. Login with credentials from `.env`:
   - Email: `your-email@example.com`
   - Password: `your-secure-password`

## Testing

### Run All Tests

```powershell
# Ensure virtual environment is activated
.\.venv\Scripts\Activate.ps1

# Run all tests with verbose output
python -m pytest tests/ -v
```

### Run Specific Test Suites

```powershell
# v0.2 tests (20 tests)
python -m pytest tests/test_auth.py -v
python -m pytest tests/test_interviews.py -v
python -m pytest tests/test_evaluator.py -v

# v0.3 tests (119 tests)
python -m pytest tests/test_python_parser.py -v
python -m pytest tests/test_javascript_parser.py -v
python -m pytest tests/test_code_analyzer.py -v
python -m pytest tests/test_git_analyzer.py -v
python -m pytest tests/test_project_ownership.py -v
python -m pytest tests/test_evidence_provenance.py -v
python -m pytest tests/test_evidence_builder.py -v
python -m pytest tests/test_enhanced_converter.py -v
python -m pytest tests/test_claim_extractor.py -v
```

### Test with Coverage

```powershell
python -m pytest tests/ --cov=apps --cov=agents --cov=ingestion --cov=knowledge --cov=evaluation
```

### Expected Results

- **Total tests**: 139
  - v0.2: 20 tests (auth, interviews, agents, voice)
  - v0.3: 119 tests (code parsing, Git analysis, ownership, provenance)
- **All tests should pass** ✅

## Project Structure

```
d:\Viva Reviewe\
├── apps/
│   ├── api/                    # FastAPI backend
│   │   ├── main.py            # API routes
│   │   ├── auth.py            # JWT authentication
│   │   ├── interview_store.py # JSON persistence
│   │   └── settings.py        # Configuration
│   └── web/                   # React frontend
│       ├── src/
│       │   ├── main.jsx       # App entry point
│       │   └── views.jsx      # UI components
│       └── package.json
├── agents/                    # AI agents
│   ├── interviewer/          # Adaptive questioning
│   ├── response_analysis/    # Answer analysis
│   ├── devils_advocate/      # Weak claim detection
│   ├── evaluator/            # Final scoring
│   └── prompts/              # Agent prompts (v0.3 enhanced)
├── ingestion/                # Document & code processing
│   ├── pdf/                  # Document conversion (v0.3 enhanced)
│   ├── code/                 # AST parsing (v0.3 NEW)
│   └── git/                  # Git analysis (v0.3 NEW)
├── knowledge/                # Knowledge representation
│   ├── project_model/        # Data models (v0.3 enhanced)
│   └── extraction/           # Claim extraction (v0.3 NEW)
├── evaluation/               # Evaluation models
├── tests/                    # Test suite (139 tests)
├── docs/                     # Documentation
│   ├── PROJECT_STATUS.md     # Complete system docs
│   └── V03_RELEASE_NOTES.md  # v0.3 features
├── storage/                  # Persisted data (created on first run)
├── .env                      # Configuration (you create this)
├── .env.example             # Configuration template
├── pyproject.toml           # Python dependencies
└── SETUP.md                 # This file
```

## Troubleshooting

### Backend Issues

#### Port 8000 Already in Use

```powershell
# Use a different port
python -m uvicorn apps.api.main:app --reload --port 8001
```

Then update frontend to use http://127.0.0.1:8001

#### Import Errors

```powershell
# Reinstall dependencies
python -m pip install -e ".[agents,dev]" --force-reinstall
```

#### LLM Provider Errors

**Ollama not responding:**
```powershell
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama service
ollama serve
```

**API key errors:**
- Verify API keys in `.env` have no extra spaces
- Check API key is valid at provider's dashboard
- Try a different provider in `LLM_PROVIDER_ORDER`

### Frontend Issues

#### Port 5173 Already in Use

Vite will automatically try the next available port (5174, 5175, etc.)

#### Dependencies Installation Fails

```powershell
# Clear cache and reinstall
Remove-Item -Recurse -Force node_modules
Remove-Item package-lock.json
npm install
```

#### Connection Refused to Backend

1. Verify backend is running on http://127.0.0.1:8000
2. Check browser console for CORS errors
3. Restart both backend and frontend

### Test Issues

#### Git Tests Failing

Git must be installed and available in PATH:
```powershell
git --version
```

#### Pytest Not Found

```powershell
# Ensure virtual environment is activated
.\.venv\Scripts\Activate.ps1

# Reinstall dev dependencies
python -m pip install -e ".[dev]"
```

#### Async Test Warnings

Install pytest-asyncio:
```powershell
python -m pip install pytest-asyncio
```

### General Issues

#### Virtual Environment Not Activating

**PowerShell execution policy:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Use cmd instead:**
```cmd
.venv\Scripts\activate.bat
```

#### Storage Directory Permissions

Ensure write permissions for storage directory:
```powershell
# Check permissions
Get-Acl storage

# Create manually if needed
New-Item -ItemType Directory -Force -Path storage
```

## API Documentation

### Interactive Documentation

Once the backend is running, access:

- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

### Key Endpoints

#### Authentication

- `POST /auth/login` - Login and get JWT token
- `GET /auth/me` - Verify current token

#### Document Processing

- `POST /documents` - Upload single document (PDF/DOCX/PPTX)
- `POST /documents/batch` - Upload multiple documents
- `POST /repositories/github` - Import GitHub repository

#### Interviews

- `POST /interviews` - Create new interview
- `GET /interviews/{id}` - Get interview state
- `POST /interviews/{id}/next` - Get next question
- `POST /interviews/{id}/responses` - Submit text answer
- `POST /interviews/{id}/voice-turn` - Submit voice answer (with STT/TTS)
- `POST /interviews/{id}/evaluate` - Generate final evaluation

#### Code Analysis (v0.3 - Components Ready)

*API endpoints for code analysis will be added in v0.4*

Current usage: Import via Python modules
```python
from ingestion.code.analyzer import CodebaseAnalyzer
from ingestion.git.analyzer import GitHistoryAnalyzer
from knowledge.project_model.ownership import ProjectOwnership
```

## Development Workflow

### Making Changes

1. **Backend changes**: Auto-reload enabled, save files to see changes
2. **Frontend changes**: Vite HMR (Hot Module Replacement) updates instantly
3. **Run tests** after changes: `python -m pytest tests/ -v`

### Code Quality

**Linting:**
```powershell
# Run ruff linter
python -m ruff check .

# Auto-fix issues
python -m ruff check --fix .
```

**Formatting:**
```powershell
python -m ruff format .
```

### Adding New Features

1. Create feature branch
2. Implement feature with tests
3. Run full test suite
4. Update documentation
5. Commit changes

## Quick Start Checklist

- [ ] Python 3.10+ installed
- [ ] Node.js 16+ installed  
- [ ] Git installed
- [ ] Virtual environment created
- [ ] Python dependencies installed: `pip install -e ".[agents,dev]"`
- [ ] Node dependencies installed: `cd apps/web && npm install`
- [ ] `.env` file created from `.env.example`
- [ ] Auth credentials configured in `.env`
- [ ] At least one LLM provider configured
- [ ] JWT secret generated and set
- [ ] Backend started: `python -m uvicorn apps.api.main:app --reload`
- [ ] Frontend started: `cd apps/web && npm run dev`
- [ ] Accessed http://localhost:5173 and logged in successfully
- [ ] Tests pass: `python -m pytest tests/ -v`

## Next Steps

1. **Read the documentation**: `docs/PROJECT_STATUS.md`
2. **Explore v0.3 features**: `docs/V03_RELEASE_NOTES.md`
3. **Try the API**: http://127.0.0.1:8000/docs
4. **Run an interview**: Upload documents and start a viva
5. **Explore code understanding**: Check the test files for usage examples

## Support

For detailed system architecture and features, see:
- `docs/PROJECT_STATUS.md` - Complete documentation
- `docs/V03_RELEASE_NOTES.md` - v0.3 features and examples
- `plan.md` - Project roadmap
- Test files in `tests/` - Usage examples

## License

See LICENSE file for details.

---

**Version**: 0.3.0  
**Last Updated**: August 28, 2026  
**Status**: Production Ready ✅
