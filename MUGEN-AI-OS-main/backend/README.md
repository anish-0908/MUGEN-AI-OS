# JARVIS Backend

FastAPI + Socket.IO backend server for the JARVIS Personal AI OS.

## Features

- 🤖 Multi-agent orchestration using LangGraph
- 🔌 Real-time communication via Socket.IO
- 🧠 Memory and task history with SQLite
- 🎤 Voice input via Whisper
- 🖥️ PC automation and control
- 🌐 Web research and browsing
- 📝 File operations and code generation

## Prerequisites

- Python 3.11 or higher
- GROQ API key for LLM access

## Installation

1. Install dependencies:
```bash
cd backend
pip install -r requirements.txt
```

2. Set up your API key:
```bash
# Windows
set GROQ_API_KEY=your_api_key_here

# Linux/Mac
export GROQ_API_KEY=your_api_key_here
```

Or edit `config.py` to set it directly.

## Running the Backend

### Development Mode (with auto-reload):
```bash
python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload
```

### Production Mode:
```bash
python -m uvicorn backend.main:socket_app --host 0.0.0.0 --port 8001
```

### Or use the included script:
```bash
python main.py
```

## API Endpoints

- `POST /command` - Submit a command to JARVIS
- `GET /status` - Get current task status
- `POST /approve` - Approve pending action
- `POST /reject` - Reject pending action
- `GET /history` - Retrieve task history
- `DELETE /history` - Clear task history
- `POST /voice` - Record and transcribe voice input
- `GET /health` - Health check endpoint

## Socket.IO Events

**Server → Client:**
- `agent_start` - Agent begins processing
- `agent_progress` - Agent progress update
- `agent_complete` - Agent completes task
- `approval_needed` - Action requires approval
- `task_complete` - Full task completion
- `error` - Error occurred

## Configuration

Edit `backend/config.py` to customize:
- API keys
- Host and port settings
- Model selection
- Tool configurations

## Project Structure

```
backend/
├── agents/              # Agent implementations
│   ├── orchestrator.py  # Main orchestration agent
│   ├── code_agent.py    # Code generation
│   ├── file_agent.py    # File operations
│   ├── pc_controller.py # PC automation
│   ├── research_agent.py# Web research
│   └── verifier.py      # Action verification
├── tools/               # Agent tools
│   ├── approval.py      # User approval system
│   ├── browser.py       # Web browsing
│   ├── hotkey.py        # Keyboard automation
│   ├── memory.py        # Task history/memory
│   ├── screen.py        # Screenshot capabilities
│   ├── shell.py         # Command execution
│   └── voice.py         # Voice input
├── config.py            # Configuration
├── graph.py             # LangGraph setup
└── main.py              # FastAPI entry point
```

## Database

Task history is stored in `../data/jarvis.db` (SQLite).

## Development

The backend is designed to work independently. It exposes REST API endpoints and Socket.IO for real-time communication. Any client that can make HTTP requests and connect via Socket.IO can interact with it.

## CORS

CORS is configured to allow all origins in development. For production, update the CORS settings in `main.py`.
