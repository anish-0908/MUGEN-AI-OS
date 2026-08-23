# MUGEN AI - Backend Foundation

FastAPI + Socket.IO restructured backend server for the MUGEN AI Personal OS.

## Re-Architected Features

- 📁 **Modular Clean Architecture**: Organized codebase under `app/` split into `core`, `api`, `services`, `schemas`, and `utils`.
- 🔄 **Circular API Key Rotation**: Concurrency-safe key manager rotating multiple keys automatically on Rate-Limit/Quota transient failures, with invalid key blacklisting.
- 🐳 **Docker Ready**: Production-friendly Dockerfile and .dockerignore for lightweight containerized deployment.
- 🛡️ **Centralized Configuration & Security**: Pure-Python environment variables loader parsing `.env` dynamically; strict prevention of logging/exposing sensitive tokens.
- 🤖 **State-Machine Orchestration**: Robust multi-agent task execution built on LangGraph.

## Project Structure

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # Main ASGI/FastAPI/Socket.io setup
│   │
│   ├── api/                 # Endpoint Routers & Dependencies
│   │   ├── __init__.py
│   │   ├── dependencies.py
│   │   └── routes/
│   │       ├── health.py    # Health check GET /health
│   │       ├── agent.py     # Command POST /command, GET /status, POST /approve, POST /reject
│   │       ├── history.py   # Task SQLite query GET /history, DELETE /history
│   │       └── voice.py     # Speech-to-text POST /voice
│   │
│   ├── core/                # System Level Logic
│   │   ├── __init__.py
│   │   ├── config.py        # Centralized Pydantic-like settings
│   │   ├── logging.py       # Centralized logger
│   │   ├── security.py      # Circular API Key Rotation Manager
│   │   └── socket.py        # Singleton Socket.io Server instance
│   │
│   ├── services/            # Core Business Logic / Agents / Services
│   │   ├── __init__.py
│   │   ├── agent_service.py # StateGraph compilation and runner
│   │   ├── llm_service.py   # Key-rotated Groq client completions
│   │   ├── orchestrator.py  # Orchestrator planning & replanning
│   │   ├── pc_controller.py # pyautogui computer control actions
│   │   ├── code_agent.py    # Coding task self-repair loop
│   │   ├── research_agent.py# Web scraping and report synthesis
│   │   ├── file_agent.py    # Native system files operations
│   │   ├── verifier.py      # Result verification
│   │   ├── approval_service.py
│   │   ├── memory_service.py# SQLite & ChromaDB logger
│   │   └── voice_service.py # Speech-to-text audio recording
│   │
│   └── utils/               # Native Tool Functions
│       ├── __init__.py
│       ├── screen.py        # Screenshots and base64 encoders
│       ├── shell.py         # Subprocess command executors
│       ├── browser.py       # Playwright browser automation
│       └── hotkey.py        # Optional system hotkey triggers
│
├── requirements.txt         # Pinned packages
├── Dockerfile               # Multi-stage production container
├── .dockerignore
├── .env.example             # Configuration variables blueprint
└── README.md                # System documentation
```

## Installation & Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables**:
   Create a `.env` file under the `backend/` directory by copying `backend/.env.example`:
   ```bash
   cp .env.example .env
   ```
   Define your API keys:
   ```env
   # Comma-separated list for circular rotation
   AI_API_KEYS=gsk_key1,gsk_key2,gsk_key3
   ```

## Running the Backend

### Running Locally:
```bash
python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload
```

### Running with Docker:
1. **Build the container**:
   ```bash
   docker build -t mugen-ai-backend -f backend/Dockerfile backend/
   ```
2. **Run the container**:
   ```bash
   docker run -d -p 8001:8001 --env-file backend/.env --name mugen-backend mugen-ai-backend
   ```

## Interactive API Documentation

Exposed automatically on boot:
- Swagger UI: [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)
- ReDoc UI: [http://127.0.0.1:8001/redoc](http://127.0.0.1:8001/redoc)
- OpenAPI Specs: `http://127.0.0.1:8001/openapi.json`
