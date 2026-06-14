# JARVIS — Personal AI OS

> A fully autonomous agentic AI system that controls your entire computer through a floating golden orb UI.

![JARVIS](https://img.shields.io/badge/JARVIS-Personal%20AI%20OS-gold?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python)
![Electron](https://img.shields.io/badge/Electron-31-47848F?style=for-the-badge&logo=electron)
![Groq](https://img.shields.io/badge/Groq-Free%20Tier-F55036?style=for-the-badge)

---

## What Is JARVIS?

JARVIS is a **Personal AI OS Backend** — an autonomous agent system powered by LangGraph and FastAPI. It provides REST API and Socket.IO endpoints for executing complex tasks through specialized AI agents. The backend can control your PC, write code, perform research, and self-heal on errors.

**Demo command via API:**
> POST /command: "Search the top 3 Python frameworks, write a comparison README, save it to a new folder, and open it."

JARVIS processes this autonomously through its multi-agent system.

---

## Tech Stack (100% Free)

| Layer | Technology |
|---|---|
| AI Models | Groq API (llama-3.3-70b, llama-3.2-11b-vision, deepseek-r1-distill, llama-3.1-8b) |
| Voice | OpenAI Whisper (local, offline) |
| Backend | Python 3.11 + FastAPI + LangGraph |
| Real-time | Socket.io |
| PC Control | pyautogui + Pillow + pygetwindow |
| Browser | Playwright |
| Memory | SQLite + ChromaDB |

---

## Quick Start

### Prerequisites
- Python 3.11+
- Git
- A free Groq API key from [console.groq.com](https://console.groq.com)

### Backend Setup & Run

```bash
cd backend
pip install -r requirements.txt
python -m playwright install chromium

# Set your API key
set GROQ_API_KEY=your_key_here

# Start backend (runs on http://localhost:8001)
start_backend.bat
```

Or run manually:
```bash
python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload
```

---

## Documentation

- **[Backend Documentation](backend/README.md)** - API, agents, tools, configuration
- **[Development Guide](DEVELOPMENT.md)** - Development workflows and best practices

---

## Features

### Core Capabilities Across 6 Domains

| # | Feature | Domain |
|---|---|---|
| 1 | Screen vision (Groq Vision) | Computer Control |
| 2 | Mouse & keyboard control (pyautogui) | Computer Control |
| 3 | App launcher & window switcher | Computer Control |
| 4 | Full filesystem operations | Computer Control |
| 5 | Code writer (DeepSeek R1) | Code Agent |
| 6 | Auto-debugger (5 retries) | Code Agent |
| 7 | Git agent (commit/push/branch) | Code Agent |
| 8 | Terminal runner | Code Agent |
| 9 | Web search (DuckDuckGo) | Research |
| 10 | Browser automation (Playwright) | Research |
| 11 | Report writer (Groq synthesis) | Research |
| 12 | Data extractor (BeautifulSoup) | Research |
| 13 | Email agent (Gmail API) | Communication |
| 14 | Calendar (Google Calendar API) | Communication |
| 15 | Chat sender (Slack API) | Communication |
| 16 | Doc creator (Word/PDF/PPT) | Communication |
| 17 | Voice input (Whisper, 100% local) | Voice & Memory |
| 18 | Context memory (ChromaDB + SQLite) | Voice & Memory |
| 19 | Self-healing loop (LangGraph) | AI OS |
| 20 | Approval gate (risk classifier) | AI OS |
| 21 | Task history (SQLite queryable) | AI OS |
| 22 | Parallel execution (LangGraph fan-out) | AI OS |
| 23 | Persistent memory (ChromaDB) | AI OS |

---

## Project Structure

```
d:/AI_OS/
├── backend/                     # FastAPI + LangGraph Server
│   ├── agents/
│   │   ├── orchestrator.py      # llama-3.3-70b task planner
│   │   ├── pc_controller.py     # Vision + pyautogui
│   │   ├── code_agent.py        # DeepSeek R1 code gen + debugger
│   │   ├── research_agent.py    # DuckDuckGo + synthesis
│   │   ├── file_agent.py        # Filesystem operations
│   │   └── verifier.py          # llama-3.1-8b verification
│   ├── tools/
│   │   ├── shell.py             # subprocess wrapper
│   │   ├── screen.py            # PIL screenshots
│   │   ├── voice.py             # Whisper transcription
│   │   ├── browser.py           # Playwright
│   │   ├── approval.py          # Risk classifier + gate
│   │   ├── memory.py            # SQLite + ChromaDB
│   │   └── hotkey.py            # Global hotkey listener
│   ├── graph.py                 # LangGraph state machine
│   ├── main.py                  # FastAPI + Socket.io server
│   ├── config.py                # Configuration
│   ├── requirements.txt         # Python dependencies
│   ├── start_backend.bat        # Backend launcher
│   ├── .env.example             # Environment template
│   └── README.md                # Backend documentation
├── data/                        # SQLite + ChromaDB (auto-created)
├── workspace/                   # JARVIS file workspace
├── start.bat                    # Backend launcher
└── README.md                    # This file
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/command` | Send a command to JARVIS |
| GET | `/status` | Current task status |
| POST | `/approve` | Approve a risky action |
| POST | `/reject` | Reject a risky action |
| GET | `/history` | Task history |
| DELETE | `/history` | Clear history |
| POST | `/voice` | Transcribe voice (5s) |
| GET | `/health` | Health check |

---

## Configuration

Copy the environment template:
```bash
cd backend
copy .env.example .env
```

Or edit `backend/config.py`:
```python
GROQ_API_KEY = "your_key_here"

ORCHESTRATOR_MODEL = "llama-3.3-70b-versatile"
VISION_MODEL       = "llama-3.2-11b-vision-preview"
CODE_MODEL         = "deepseek-r1-distill-llama-70b"
FAST_MODEL         = "llama-3.1-8b-instant"

WHISPER_MODEL_SIZE = "base"
MAX_RETRIES        = 3
CODE_MAX_RETRIES   = 5
APPROVAL_REQUIRED  = True

HOST = "127.0.0.1"
PORT = 8001
```

---

## Architecture

```
    ┌────────────────────────┐
    │   Backend (FastAPI)    │
    │ http://localhost:8001  │
    │  • REST API            │
    │  • Socket.IO Server    │
    │  • LangGraph Agents    │
    │  • Tool Integration    │
    └────────────┬───────────┘
                 │
    ┌────────────▼────────────┐
    │   Agent System          │
    │  • Orchestrator         │
    │  • PC Controller        │
    │  • Code Agent           │
    │  • File Agent           │
    │  • Research Agent       │
    │  • Verifier             │
    └─────────────────────────┘
```

---

## License

MIT — Use freely.

---

## Building a Frontend

JARVIS backend exposes:
- **REST API** - Standard HTTP endpoints (see API Endpoints section)
- **Socket.IO** - Real-time event streaming (see Backend README)

You can build any client (web, desktop, mobile) that connects to these interfaces. The backend is framework-agnostic.

