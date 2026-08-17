# MUGEN AI Backend Context

This file is a compact handoff note for future edits so the backend structure can be understood quickly without rereading the whole project.

## Current Backend Entry Points

- `backend/main.py` is a compatibility wrapper used by the desktop launcher. It imports `socket_app` and `app` from `backend/app/main.py`.
- `backend/app/main.py` creates the FastAPI app, registers CORS, includes API routers, and mounts Socket.IO at `/socket.io`.
- Run locally from `MUGEN-AI-OS-main` with:
  - `python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload`

## Configuration

- Main config lives in `backend/app/core/config.py`.
- It loads `backend/.env` with a pure-Python loader before creating `settings`.
- Groq keys are read from `AI_API_KEYS` first, with `GROQ_API_KEY` as fallback.
- Model defaults:
  - fast: `llama-3.1-8b-instant`
  - orchestrator: `llama-3.3-70b-versatile`
  - code: `qwen/qwen-2.5-coder-32b`, fallback `llama-3.3-70b-versatile`
  - vision: `qwen/qwen3.6-27b`, fallback `meta-llama/llama-4-scout-17b-16e-instruct`
- Runtime paths:
  - data: `backend/data`
  - workspace: `backend/workspace`
  - logs: `backend/data/jarvis.log`

## Groq Key Rotation

- Shared rotation logic lives in `backend/app/core/security.py`.
- Shared Groq completion wrapper lives in `backend/app/services/llm_service.py`.
- Behavior:
  - keys are used in circular order;
  - 401/403/auth errors mark a key invalid;
  - 429/rate-limit/quota errors put a key on temporary cooldown and retry another key;
  - if all keys fail or are cooling down, the request raises a configuration/runtime error.

## Service Layout

- `backend/app/api/routes/agent.py`: `/command`, `/status`, `/approve`, `/reject`.
- `backend/app/api/routes/health.py`: health check.
- `backend/app/api/routes/history.py`: history APIs backed by SQLite.
- `backend/app/api/routes/voice.py`: voice endpoint.
- `backend/app/services/agent_service.py`: LangGraph execution flow.
- `backend/app/services/orchestrator.py`: task planning/replanning through Groq.
- `backend/app/services/pc_controller.py`: screenshot analysis and UI actions; uses Groq vision through `execute_groq_completion`.
- `backend/app/services/code_agent.py`: code generation and repair loop through Groq.
- `backend/app/services/research_agent.py`: DuckDuckGo/web fetch plus Groq synthesis.
- `backend/app/services/verifier.py`: Groq verification helpers using the fast model.
- `backend/app/services/memory_service.py`: SQLite/Chroma memory/history.
- `backend/app/utils/`: shell, screen, browser, and hotkey helpers.

## Dependencies

- Backend dependencies are pinned in `backend/requirements.txt`.
- Key packages include FastAPI, Uvicorn, Socket.IO, LangGraph, Groq SDK, Whisper, PyAutoGUI, Playwright, ChromaDB, SQLAlchemy, Requests, and HTTPX.

## Notes / Issues To Watch

- The older `backend/agents/` directory still contains legacy Groq HTTP implementations that import `backend/config.py`; the newer `backend/app/services/` flow is the active FastAPI path.
- The active `backend/app/services/` LLM flows use `execute_groq_completion`, so key rotation and model fallback apply consistently.
- `.env` is ignored in git from the root `.gitignore`; keep real API keys there only.
