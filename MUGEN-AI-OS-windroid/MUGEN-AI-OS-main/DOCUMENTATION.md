# JARVIS Personal AI OS - Complete Technical Documentation

**Version:** 1.0.0  
**Last Updated:** 2024  
**Architecture:** Multi-Agent LangGraph System with FastAPI Backend

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Installation & Setup](#installation--setup)
4. [Configuration](#configuration)
5. [API Reference](#api-reference)
6. [Agent System](#agent-system)
7. [Tools Reference](#tools-reference)
8. [LangGraph State Machine](#langgraph-state-machine)
9. [Database Schema](#database-schema)
10. [Security & Risk Management](#security--risk-management)
11. [Development Guide](#development-guide)
12. [Troubleshooting](#troubleshooting)
13. [Performance Optimization](#performance-optimization)
14. [Deployment](#deployment)
15. [Examples & Use Cases](#examples--use-cases)

---

## System Overview

### What is JARVIS?

JARVIS (Just A Rather Very Intelligent System) is an autonomous AI-powered backend system that executes complex tasks through specialized AI agents. Built on LangGraph and FastAPI, it provides a robust API for task orchestration, PC automation, code generation, web research, and file operations.

### Key Features


- **Multi-Agent Architecture**: 6 specialized agents working in coordination
- **LangGraph State Machine**: Deterministic task execution with retry logic
- **Risk-Based Approval System**: Automatic classification and user approval for high-risk actions
- **Self-Healing Code**: Automatic code debugging with up to 3 retry attempts
- **Web Research**: DuckDuckGo search integration with content synthesis
- **PC Automation**: Vision-based screen interaction using Groq Vision
- **Persistent Memory**: SQLite + ChromaDB for semantic task recall
- **Real-Time Communication**: WebSocket support via Socket.IO
- **Voice Input**: Offline transcription using OpenAI Whisper

### Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **AI Models** | Groq API | LLM inference (llama-3.3-70b, llama-3.2-11b-vision, deepseek-r1-distill) |
| **Local Models** | Ollama | Alternative local LLM runtime |
| **Voice** | OpenAI Whisper | Offline speech-to-text |
| **Orchestration** | LangGraph | Agent workflow state machine |
| **Backend** | FastAPI | REST API and async request handling |
| **Real-Time** | Socket.IO | WebSocket communication |
| **Database** | SQLite | Task history and preferences |
| **Vector DB** | ChromaDB | Semantic memory and recall |
| **Browser** | Playwright | Web automation |
| **PC Control** | PyAutoGUI | Mouse and keyboard control |
| **Screen** | Pillow | Screenshot capture |


---

## Architecture

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     Client Layer                             │
│  (Any HTTP/WebSocket client - Web, Mobile, CLI, etc.)       │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │ HTTP REST + WebSocket (Socket.IO)
                         │
┌────────────────────────▼────────────────────────────────────┐
│                   FastAPI Backend                            │
│  ┌────────────────────────────────────────────────────┐    │
│  │  Main API (main.py)                                 │    │
│  │  • POST /command - Submit user commands             │    │
│  │  • GET  /status  - Check execution status           │    │
│  │  • POST /approve - Approve high-risk actions        │    │
│  │  • POST /reject  - Reject high-risk actions         │    │
│  │  • GET  /history - Retrieve task history            │    │
│  │  • POST /voice   - Voice transcription              │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │  Socket.IO Server                                   │    │
│  │  • agent_start      - Agent begins task             │    │
│  │  • agent_progress   - Progress updates              │    │
│  │  • agent_complete   - Agent completes               │    │
│  │  • approval_needed  - User approval required        │    │
│  │  • task_complete    - Full task done                │    │
│  │  • error            - Error occurred                │    │
│  └────────────────────────────────────────────────────┘    │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │
┌────────────────────────▼────────────────────────────────────┐
│              LangGraph State Machine (graph.py)             │
│                                                              │
│  ┌──────────┐    ┌────────┐    ┌──────────────┐           │
│  │  START   │───▶│Orchestr│───▶│     Route    │           │
│  └──────────┘    │  ator  │    │    (Next     │           │
│                   └────────┘    │     Task)    │           │
│                                  └──────┬───────┘           │
│                                         │                   │
│                     ┌───────────────────┴────────┐          │
│                     │                            │          │
│              ┌──────▼──────┐            ┌───────▼──────┐   │
│              │   High      │            │   Low Risk   │   │
│              │   Risk?     │            │   Execute    │   │
│              └──────┬──────┘            │   Directly   │   │
│                     │                   └──────┬───────┘   │
│              ┌──────▼──────┐                   │           │
│              │  Approval   │                   │           │
│              │    Gate     │                   │           │
│              └──────┬──────┘                   │           │
│                     │                          │           │
│         ┌───────────┴──────────────────────────┘           │
│         │                                                   │
│  ┌──────▼──────────────────────────────────────────┐       │
│  │           Agent Execution Layer                 │       │
│  │  ┌──────────────┬──────────────┬──────────┐    │       │
│  │  │ PC Control   │ Code Agent   │ Research │    │       │
│  │  │              │              │  Agent   │    │       │
│  │  └──────┬───────┴──────┬───────┴────┬─────┘    │       │
│  │         └──────────────┬─────────────┘          │       │
│  │                  ┌─────▼──────┐                 │       │
│  │                  │File Agent  │                 │       │
│  │                  └─────┬──────┘                 │       │
│  └────────────────────────┼────────────────────────┘       │
│                            │                               │
│                    ┌───────▼────────┐                       │
│                    │    Verifier    │                       │
│                    │   (Success?)   │                       │
│                    └───┬────────┬───┘                       │
│                        │        │                           │
│                    Success   Failed                         │
│                        │        │                           │
│                        │    ┌───▼────┐                      │
│                        │    │ Retry? │                      │
│                        │    │ (Max 3)│                      │
│                        │    └───┬────┘                      │
│                        │        │                           │
│                   ┌────▼────────▼───┐                       │
│                   │   More Tasks?   │                       │
│                   └────┬────────┬───┘                       │
│                     Yes│        │No                         │
│                 ┌──────┘        └──────┐                    │
│                 │                      │                    │
│          ┌──────▼──────┐        ┌─────▼─────┐              │
│          │    Route    │        │ Summarize │              │
│          │  Next Task  │        └─────┬─────┘              │
│          └─────────────┘              │                    │
│                                  ┌────▼────┐               │
│                                  │   END   │               │
│                                  └─────────┘               │
└──────────────────────────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                    Storage Layer                             │
│  ┌──────────────┐  ┌────────────┐  ┌──────────────┐        │
│  │   SQLite     │  │  ChromaDB  │  │  Workspace   │        │
│  │  (Tasks,     │  │ (Semantic  │  │  (Files)     │        │
│  │   Actions,   │  │  Memory)   │  │              │        │
│  │   Prefs)     │  │            │  │              │        │
│  └──────────────┘  └────────────┘  └──────────────┘        │
└─────────────────────────────────────────────────────────────┘
```


### Data Flow

1. **Client → Backend**: User sends command via POST /command
2. **Backend → LangGraph**: Command enters state machine at START node
3. **Orchestrator Agent**: Breaks command into atomic tasks with dependencies
4. **Route Node**: Selects next executable task (dependencies satisfied)
5. **Risk Assessment**: Classifies task as low/high risk
6. **Approval Gate** (if high-risk): Emits approval_needed event, waits for user response
7. **Agent Execution**: Routes to appropriate specialist agent
8. **Verifier**: Validates results, decides retry or proceed
9. **Loop**: Continues until all tasks complete or max retries reached
10. **Summarize**: Generates final summary using LLM
11. **Storage**: Logs to SQLite, stores in ChromaDB
12. **Client ← Backend**: Emits task_complete event with summary

---

## Installation & Setup

### System Requirements

- **Operating System**: Windows 10/11, macOS 10.15+, Linux (Ubuntu 20.04+)
- **Python**: 3.11 or higher
- **RAM**: Minimum 4GB, Recommended 8GB
- **Disk Space**: 2GB for dependencies + models
- **Network**: Internet connection for API calls (Groq)

### Prerequisites

```bash
# Python 3.11+
python --version

# pip package manager
pip --version

# Git (for cloning)
git --version
```

### Installation Steps


#### 1. Clone Repository

```bash
git clone https://github.com/yourusername/jarvis-ai-os.git
cd jarvis-ai-os
```

#### 2. Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
```

**Dependencies Installed:**
- fastapi==0.111.0 - Web framework
- uvicorn==0.30.1 - ASGI server
- python-socketio==5.11.2 - WebSocket support
- langgraph==0.1.19 - Agent orchestration
- groq==0.9.0 - Groq API client
- openai-whisper==20231117 - Voice transcription
- playwright==1.44.0 - Browser automation
- duckduckgo-search==6.1.9 - Web search
- chromadb==0.5.0 - Vector database
- pyautogui==0.9.54 - PC control
- (See requirements.txt for complete list)

#### 3. Install Playwright Browsers

```bash
python -m playwright install chromium
```

#### 4. Configure API Keys

**Option A: Environment Variable (Recommended)**

```bash
# Windows
set GROQ_API_KEY=your_groq_api_key_here

# Linux/Mac
export GROQ_API_KEY=your_groq_api_key_here
```

**Option B: Configuration File**

Edit `backend/config.py`:

```python
GROQ_API_KEY = "your_groq_api_key_here"
```

**Getting a Groq API Key:**
1. Visit [console.groq.com](https://console.groq.com)
2. Sign up for free account
3. Navigate to API Keys section
4. Create new API key
5. Copy and save securely

#### 5. Start the Backend

```bash
# From backend directory
python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload
```

Or use the convenience script:

```bash
# From project root
start.bat  # Windows
./start.sh # Linux/Mac
```

#### 6. Verify Installation

```bash
# Test health endpoint
curl http://localhost:8001/health

# Expected response:
# {"status":"ok","service":"JARVIS Backend","version":"1.0.0"}
```

### Optional: Ollama Setup (Local Models)

JARVIS can use Ollama for local LLM inference instead of Groq API:

```bash
# Install Ollama from https://ollama.ai

# Pull required models
ollama pull llama3.1:8b
ollama pull qwen2.5-coder:7b
ollama pull llama3.2:3b
```


Update `backend/config.py`:

```python
OLLAMA_BASE_URL = "http://localhost:11434"
ORCHESTRATOR_MODEL = "llama3.1:8b"
CODE_MODEL = "qwen2.5-coder:7b"
FAST_MODEL = "llama3.2:3b"
```

---

## Configuration

### Configuration File: backend/config.py

```python
import os
from pathlib import Path

# ══════════════════════════════════════════════
# API KEYS
# ══════════════════════════════════════════════

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "your_groq_key_here")

# ══════════════════════════════════════════════
# MODEL CONFIGURATION
# ══════════════════════════════════════════════

# Ollama Models (Local)
ORCHESTRATOR_MODEL = "llama3.1:8b"        # Task planning
CODE_MODEL = "qwen2.5-coder:7b"           # Code generation
FAST_MODEL = "llama3.2:3b"                # Quick verification
OLLAMA_BASE_URL = "http://localhost:11434"

# Groq Models (Cloud)
VISION_MODEL = "llama-3.2-11b-vision-preview"  # Screen analysis

# ══════════════════════════════════════════════
# EXECUTION PARAMETERS
# ══════════════════════════════════════════════

MAX_RETRIES = 3                  # Max retry attempts per task
SCREENSHOT_INTERVAL = 1.0        # Seconds between screenshots
APPROVAL_REQUIRED = True         # Enable approval gate
VOICE_DURATION = 5               # Voice recording duration (seconds)
WHISPER_MODEL_SIZE = "base"      # tiny, base, small, medium, large

# ══════════════════════════════════════════════
# PATHS
# ══════════════════════════════════════════════

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
WORKSPACE_DIR = BASE_DIR / "workspace"
DB_PATH = DATA_DIR / "jarvis.db"
CHROMA_PATH = str(DATA_DIR / "chroma")
LOG_PATH = DATA_DIR / "jarvis.log"

# Auto-create directories
DATA_DIR.mkdir(parents=True, exist_ok=True)
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

# ══════════════════════════════════════════════
# SERVER CONFIGURATION
# ══════════════════════════════════════════════

HOST = "127.0.0.1"              # Bind address
PORT = 8001                      # Server port

# ══════════════════════════════════════════════
# RISK CLASSIFICATION
# ══════════════════════════════════════════════

HIGH_RISK_PATTERNS = [
    "delete", "remove", "rm ", "rmdir", "shutil.rmtree",
    "send", "smtp", "email", "git push", "deploy", "publish",
    "format", "wipe", "overwrite", "purchase", "payment",
    "password", "credential", "token", "secret",
]

# ══════════════════════════════════════════════
# UI CONFIGURATION (for frontend clients)
# ══════════════════════════════════════════════

AGENT_COLORS = {
    "orchestrator":   "#8b5cf6",
    "pc_controller":  "#14b8a6",
    "code_agent":     "#f59e0b",
    "research_agent": "#3b82f6",
    "file_agent":     "#22c55e",
    "verifier":       "#9ca3af",
    "system":         "#c8820a",
}
```


### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `GROQ_API_KEY` | Groq API authentication key | None | Yes (for Groq) |
| `OLLAMA_BASE_URL` | Ollama server URL | http://localhost:11434 | No |
| `HOST` | Backend bind address | 127.0.0.1 | No |
| `PORT` | Backend port | 8001 | No |
| `PYTHONPATH` | Python module path | . | No |

### Directory Structure

```
d:/AI_OS/
├── backend/
│   ├── agents/              # Agent implementations
│   │   ├── orchestrator.py  # Task planning and coordination
│   │   ├── code_agent.py    # Code generation and debugging
│   │   ├── file_agent.py    # File system operations
│   │   ├── pc_controller.py # Screen automation
│   │   ├── research_agent.py # Web research
│   │   └── verifier.py      # Result verification
│   ├── tools/               # Utility tools
│   │   ├── approval.py      # Risk-based approval system
│   │   ├── browser.py       # Playwright browser automation
│   │   ├── hotkey.py        # Global hotkey listener
│   │   ├── memory.py        # SQLite + ChromaDB
│   │   ├── screen.py        # Screenshot capture
│   │   ├── shell.py         # Command execution
│   │   └── voice.py         # Whisper transcription
│   ├── config.py            # Configuration
│   ├── graph.py             # LangGraph state machine
│   ├── main.py              # FastAPI server
│   └── requirements.txt     # Python dependencies
├── data/                    # Auto-generated
│   ├── jarvis.db           # SQLite database
│   └── chroma/             # ChromaDB vector store
├── workspace/               # Agent workspace
└── start.bat               # Launcher script
```


---

## API Reference

### REST API Endpoints

#### POST /command

Submit a command for execution by the agent system.

**Request:**

```http
POST /command HTTP/1.1
Host: localhost:8001
Content-Type: application/json

{
  "command": "Search for Python web frameworks and create a comparison report"
}
```

**Request Body:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| command | string | Yes | Natural language command to execute |

**Response:**

```json
{
  "task_id": "123"
}
```

**Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| task_id | string | Unique identifier for tracking execution |

**Status Codes:**
- `200 OK` - Command accepted
- `400 Bad Request` - Invalid command format
- `500 Internal Server Error` - Server error

**Example:**

```bash
curl -X POST http://localhost:8001/command \
  -H "Content-Type: application/json" \
  -d '{"command": "Create a hello world Python script"}'
```


---

#### GET /status

Retrieve the current execution status and active tasks.

**Request:**

```http
GET /status HTTP/1.1
Host: localhost:8001
```

**Response:**

```json
{
  "active": true,
  "current_tasks": ["123", "124"],
  "completed": 15
}
```

**Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| active | boolean | Whether any tasks are currently running |
| current_tasks | array | List of active task IDs |
| completed | integer | Number of completed tasks since server start |

**Example:**

```bash
curl http://localhost:8001/status
```

---

#### POST /approve

Approve a pending high-risk action.

**Request:**

```http
POST /approve HTTP/1.1
Host: localhost:8001
```

**Response:**

```json
{
  "status": "approved"
}
```

**Example:**

```bash
curl -X POST http://localhost:8001/approve
```

---

#### POST /reject

Reject a pending high-risk action.

**Request:**

```http
POST /reject HTTP/1.1
Host: localhost:8001
```

**Response:**

```json
{
  "status": "rejected"
}
```

**Example:**

```bash
curl -X POST http://localhost:8001/reject
```

---

#### GET /history

Retrieve task execution history.

**Request:**

```http
GET /history HTTP/1.1
Host: localhost:8001
```

**Response:**

```json
{
  "history": [
    {
      "id": 123,
      "timestamp": "2024-01-15T10:30:00",
      "user_command": "Create a Python script",
      "task_plan": "[{...}]",
      "duration": 5.2,
      "success": 1
    }
  ]
}
```

**Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| history | array | List of historical tasks (max 20) |
| └─ id | integer | Task database ID |
| └─ timestamp | string | ISO 8601 timestamp |
| └─ user_command | string | Original command |
| └─ task_plan | string | JSON-encoded task plan |
| └─ duration | float | Execution time in seconds |
| └─ success | integer | 1 if successful, 0 if failed |

**Example:**

```bash
curl http://localhost:8001/history
```

---

#### DELETE /history

Clear all task history from the database.

**Request:**

```http
DELETE /history HTTP/1.1
Host: localhost:8001
```

**Response:**

```json
{
  "status": "cleared"
}
```

**Example:**

```bash
curl -X DELETE http://localhost:8001/history
```

---

#### POST /voice

Record and transcribe voice input using Whisper.

**Request:**

```http
POST /voice HTTP/1.1
Host: localhost:8001
Content-Type: application/json

{
  "duration": 5.0
}
```

**Request Body:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| duration | float | No | Recording duration in seconds (default: 5.0) |

**Response:**

```json
{
  "text": "Create a Python script that prints hello world"
}
```

**Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| text | string | Transcribed text from audio |

**Status Codes:**
- `200 OK` - Transcription successful
- `400 Bad Request` - Microphone not accessible
- `500 Internal Server Error` - Transcription failed

**Example:**

```bash
curl -X POST http://localhost:8001/voice \
  -H "Content-Type: application/json" \
  -d '{"duration": 5.0}'
```

---

#### GET /health

Health check endpoint for monitoring.

**Request:**

```http
GET /health HTTP/1.1
Host: localhost:8001
```

**Response:**

```json
{
  "status": "ok",
  "service": "JARVIS Backend",
  "version": "1.0.0"
}
```

**Example:**

```bash
curl http://localhost:8001/health
```

---

### Socket.IO Events

JARVIS uses Socket.IO for real-time bidirectional communication between backend and clients.

#### Server → Client Events

##### connect

Fired when client successfully connects to server.

**Data:** None

**Example:**

```javascript
socket.on('connect', () => {
  console.log('Connected to JARVIS');
});
```

---

##### disconnect

Fired when client disconnects from server.

**Data:** None

**Example:**

```javascript
socket.on('disconnect', () => {
  console.log('Disconnected from JARVIS');
});
```

---

##### agent_start

Emitted when an agent begins processing a task.

**Data:**

```json
{
  "agent": "code_agent",
  "message": "Starting code generation...",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| agent | string | Agent name (orchestrator, code_agent, etc.) |
| message | string | Human-readable status message |
| timestamp | string | ISO 8601 timestamp |

**Example:**

```javascript
socket.on('agent_start', (data) => {
  console.log(`${data.agent}: ${data.message}`);
});
```

---

##### agent_progress

Emitted during task execution to provide progress updates.

**Data:**

```json
{
  "agent": "research_agent",
  "message": "Fetching page 2/3...",
  "timestamp": "2024-01-15T10:30:05.000Z"
}
```

**Fields:** Same as agent_start

**Example:**

```javascript
socket.on('agent_progress', (data) => {
  updateProgressBar(data.agent, data.message);
});
```

---

##### agent_complete

Emitted when an agent completes its task.

**Data:**

```json
{
  "agent": "file_agent",
  "message": "File saved successfully",
  "timestamp": "2024-01-15T10:30:10.000Z"
}
```

**Fields:** Same as agent_start

---

##### approval_needed

Emitted when a high-risk action requires user approval.

**Data:**

```json
{
  "action": "Delete all files in workspace",
  "risk": "high",
  "context": {
    "id": 3,
    "agent": "file_agent",
    "task": "Remove workspace files",
    "depends_on": [],
    "risk": "high"
  },
  "timestamp": "2024-01-15T10:30:15.000Z"
}
```

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| action | string | Description of action requiring approval |
| risk | string | Risk level (always "high" for this event) |
| context | object | Full task object for context |
| timestamp | string | ISO 8601 timestamp |

**Client Response Required:**

User must respond with either:
- POST /approve - Allow action to proceed
- POST /reject - Cancel action

**Timeout:** 60 seconds (automatic rejection after timeout)

---

##### task_complete

Emitted when all tasks in a command have finished execution.

**Data:**

```json
{
  "summary": "Successfully created Python script. File saved to workspace/hello.py",
  "duration": 8.5,
  "timestamp": "2024-01-15T10:30:30.000Z"
}
```

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| summary | string | Human-readable execution summary |
| duration | float | Total execution time in seconds |
| timestamp | string | ISO 8601 timestamp |

---

##### error

Emitted when an error occurs during execution.

**Data:**

```json
{
  "agent": "code_agent",
  "error": "Syntax error in generated code",
  "retry": 1,
  "timestamp": "2024-01-15T10:30:20.000Z"
}
```

**Fields:**

| Field | Type | Description |
|-------|------|-------------|
| agent | string | Agent where error occurred |
| error | string | Error message |
| retry | integer | Current retry attempt number |
| timestamp | string | ISO 8601 timestamp |

---

### Socket.IO Connection Example

**JavaScript Client:**

```javascript
import { io } from 'socket.io-client';

const socket = io('http://localhost:8001', {
  transports: ['websocket', 'polling']
});

// Connection handlers
socket.on('connect', () => {
  console.log('Connected to JARVIS');
});

socket.on('disconnect', () => {
  console.log('Disconnected from JARVIS');
});

// Event handlers
socket.on('agent_start', (data) => {
  console.log(`[${data.agent}] ${data.message}`);
});

socket.on('agent_progress', (data) => {
  console.log(`[${data.agent}] ${data.message}`);
});

socket.on('agent_complete', (data) => {
  console.log(`[${data.agent}] Completed`);
});

socket.on('approval_needed', async (data) => {
  console.log(`Approval Required: ${data.action}`);
  const approved = confirm(`Allow action: ${data.action}?`);
  
  const response = await fetch(
    `http://localhost:8001/${approved ? 'approve' : 'reject'}`,
    { method: 'POST' }
  );
});

socket.on('task_complete', (data) => {
  console.log(`Task Complete: ${data.summary}`);
  console.log(`Duration: ${data.duration}s`);
});

socket.on('error', (data) => {
  console.error(`Error in ${data.agent}: ${data.error}`);
});
```

**Python Client:**

```python
import socketio

sio = socketio.Client()

@sio.on('connect')
def on_connect():
    print('Connected to JARVIS')

@sio.on('agent_progress')
def on_progress(data):
    print(f"[{data['agent']}] {data['message']}")

@sio.on('task_complete')
def on_complete(data):
    print(f"Complete: {data['summary']}")

sio.connect('http://localhost:8001')
sio.wait()
```

---


## Agent System

### Agent Overview

JARVIS uses a multi-agent architecture where specialized agents handle different types of tasks. All agents follow a common pattern:

1. Receive task description
2. Execute task using specialized tools
3. Return structured result
4. Result validated by verifier agent

### Agent Hierarchy

```
┌──────────────────────────────────────────┐
│          Orchestrator Agent              │
│  • Task planning                         │
│  • Dependency resolution                 │
│  • Summary generation                    │
│  • Replanning after failures             │
└──────────────┬───────────────────────────┘
               │
     ┌─────────┴──────────┐
     │                    │
┌────▼─────┐      ┌───────▼────────┐
│  Router  │      │   Verifier     │
│  (Logic) │      │  • Validate    │
└────┬─────┘      │  • Retry logic │
     │            └────────────────┘
     │
┌────┴──────────────────────────────┐
│                                   │
│  ┌────────────┐  ┌──────────────┐ │
│  │PC Controller│  │  Code Agent  │ │
│  └────────────┘  └──────────────┘ │
│  ┌────────────┐  ┌──────────────┐ │
│  │Research Ag.│  │  File Agent  │ │
│  └────────────┘  └──────────────┘ │
└───────────────────────────────────┘
         Specialist Agents
```

---

### Orchestrator Agent

**File:** `backend/agents/orchestrator.py`

**Model:** Ollama llama3.1:8b (or Groq equivalent)

**Purpose:** Breaks user commands into atomic, executable tasks with dependency tracking.

**Functions:**

#### plan_tasks(command: str, context: List = []) → List[Dict]

Generates task plan from natural language command.

**Input:**
- command: User's natural language request
- context: Optional list of previous task results

**Output:** List of task objects

```json
[
  {
    "id": 1,
    "agent": "research_agent",
    "task": "Search for Python web frameworks",
    "depends_on": [],
    "risk": "low"
  },
  {
    "id": 2,
    "agent": "file_agent",
    "task": "Create report.md with research findings",
    "depends_on": [1],
    "risk": "low"
  }
]
```

**Task Object Fields:**

| Field | Type | Description |
|-------|------|-------------|
| id | integer | Unique task identifier |
| agent | string | Target agent name |
| task | string | Task description |
| depends_on | array | List of task IDs that must complete first |
| risk | string | "low" or "high" risk classification |

**Example:**

```python
from backend.agents.orchestrator import plan_tasks

tasks = await plan_tasks("Create a Python script that reads CSV files")
# Returns list of atomic tasks to accomplish the goal
```

---

#### generate_summary(completed: list, failed: list) → str

Generates human-readable summary of execution results.

**Input:**
- completed: List of successfully completed task objects
- failed: List of failed task objects

**Output:** Markdown-formatted summary string

**Example:**

```python
from backend.agents.orchestrator import generate_summary

summary = await generate_summary(
    completed=[{"id": 1, "task": "Search web", "result": {...}}],
    failed=[]
)
# Returns: "Successfully searched web and found 5 results. All tasks completed."
```

---

#### replan_after_failure(original_plan: list, failed_task: dict, error: str) → list

Generates alternative approach after task failure.

**Input:**
- original_plan: Original task list
- failed_task: Task that failed
- error: Error message

**Output:** Updated task list with alternative approach

**Example:**

```python
new_plan = await replan_after_failure(
    original_plan=[...],
    failed_task={"id": 2, "task": "Delete file", ...},
    error="Permission denied"
)
# Returns modified plan with alternative approach
```

---

### PC Controller Agent

**File:** `backend/agents/pc_controller.py`

**Model:** Groq llama-3.2-11b-vision-preview

**Purpose:** Automates PC interactions using vision and pyautogui.

**Capabilities:**
- Screenshot analysis
- Click detection
- Text input
- App launching
- Scrolling
- Hotkey combinations

**Functions:**

#### execute_pc_task(task: str, emit_log) → Dict

Executes PC control task using vision-guided automation.

**Input:**
- task: Natural language description of PC action
- emit_log: Callback for progress logging

**Output:**

```json
{
  "success": true,
  "reason": "Successfully clicked target element",
  "action_taken": "click",
  "target": "Chrome browser icon"
}
```

**Workflow:**
1. Capture screenshot
2. Send to Groq Vision model with task description
3. Model returns action JSON (click/type/scroll/etc)
4. Execute action via pyautogui
5. Capture verification screenshot
6. Model confirms success

**Supported Actions:**

| Action | Parameters | Example |
|--------|-----------|---------|
| click | x, y coordinates | Click (500, 300) |
| type | text string | Type "hello world" |
| open_app | app path/name | Open "notepad.exe" |
| scroll | x, y, amount | Scroll (500, 500, -100) |
| hotkey | comma-separated keys | Hotkey "ctrl,c" |

**Example:**

```python
from backend.agents.pc_controller import execute_pc_task

async def my_emit(event, data):
    print(f"{event}: {data}")

result = await execute_pc_task(
    "Click the Chrome icon on the taskbar",
    emit_log=my_emit
)
```

---

### Code Agent

**File:** `backend/agents/code_agent.py`

**Model:** Ollama qwen2.5-coder:7b (or similar)

**Purpose:** Generates, executes, and debugs code automatically.

**Capabilities:**
- Multi-file code generation
- Automatic execution
- Error detection
- Self-healing (up to 3 retries)
- Support for Python primarily

**Functions:**

#### execute_code_task(task: str, workspace: str, emit_log) → Dict

Generates and executes code with automatic debugging.

**Input:**
- task: Description of coding task
- workspace: Directory for generated files
- emit_log: Progress callback

**Output:**

```json
{
  "success": true,
  "files_created": ["main.py", "utils.py"],
  "output": "Hello, World!\n",
  "error": null
}
```

**Workflow:**
1. Generate code plan (files + entrypoint)
2. Write files to workspace
3. Execute entrypoint
4. If error: analyze traceback
5. Fix code and retry (max 3 times)
6. Return final result

**Example:**

```python
from backend.agents.code_agent import execute_code_task

result = await execute_code_task(
    "Create a script that reads data.csv and prints row count",
    workspace="/path/to/workspace",
    emit_log=my_emit_callback
)
```

**File Plan Format:**

```json
{
  "files": {
    "main.py": "import pandas as pd\n\ndf = pd.read_csv('data.csv')\nprint(len(df))",
    "utils.py": "def helper(): pass"
  },
  "entrypoint": "main.py"
}
```

---

### Research Agent

**File:** `backend/agents/research_agent.py`

**Model:** Ollama llama3.1:8b for synthesis

**Purpose:** Web research with search and content synthesis.

**Capabilities:**
- DuckDuckGo search (API + HTML fallback)
- Web page fetching and parsing
- Content synthesis into markdown reports
- Source citation

**Functions:**

#### execute_research_task(task: str, emit_log) → Dict

Performs web research and generates summary report.

**Input:**
- task: Research query
- emit_log: Progress callback

**Output:**

```json
{
  "success": true,
  "summary": "# Python Web Frameworks\n\n## Django\n...",
  "sources": [
    "https://www.djangoproject.com",
    "https://flask.palletsprojects.com"
  ]
}
```

**Workflow:**
1. Search DuckDuckGo for query
2. Fetch top 3 result pages
3. Extract text content
4. Send to LLM for synthesis
5. Return markdown report with sources

**Example:**

```python
from backend.agents.research_agent import execute_research_task

result = await execute_research_task(
    "What are the best Python web frameworks in 2024?",
    emit_log=my_emit_callback
)

print(result['summary'])  # Markdown report
print(result['sources'])  # List of URLs
```

**Helper Functions:**

#### search_web(query: str, max_results: int = 5) → List[Dict]

```python
results = search_web("Python frameworks", max_results=5)
# Returns: [{"title": "...", "url": "...", "snippet": "..."}, ...]
```

#### fetch_page(url: str, max_chars: int = 2000) → str

```python
content = fetch_page("https://example.com")
# Returns: Plain text content (HTML stripped)
```

---

### File Agent

**File:** `backend/agents/file_agent.py`

**Model:** None (pure Python logic)

**Purpose:** File system operations and document parsing.

**Capabilities:**
- Read/write/append/delete files
- Directory creation and listing
- File move/copy operations
- Content search (grep-like)
- PDF parsing (pdfplumber)
- CSV parsing
- JSON parsing support

**Functions:**

#### execute_file_task(task: str, emit_log) → Dict

Parses and executes file operation from natural language or JSON.

**Input:**
- task: Natural language or JSON-encoded operation
- emit_log: Progress callback

**Output:**

```json
{
  "success": true,
  "content": "File content here",
  "path": "/workspace/file.txt"
}
```

**Supported Operations:**

| Operation | JSON Format | Natural Language |
|-----------|-------------|------------------|
| Read | `{"operation": "read", "path": "file.txt"}` | "Read file.txt" |
| Write | `{"operation": "write", "path": "file.txt", "content": "..."}` | "Write hello to file.txt" |
| Append | `{"operation": "append", "path": "file.txt", "content": "..."}` | "Append text to file.txt" |
| Delete | `{"operation": "delete", "path": "file.txt"}` | "Delete file.txt" |
| Move | `{"operation": "move", "src": "a.txt", "dst": "b.txt"}` | "Move a.txt to b.txt" |
| Copy | `{"operation": "copy", "src": "a.txt", "dst": "b.txt"}` | "Copy a.txt to b.txt" |
| List | `{"operation": "list", "path": "."}` | "List workspace directory" |
| Create Dir | `{"operation": "create_dir", "path": "folder"}` | "Create folder called output" |
| Search | `{"operation": "search", "directory": ".", "query": "text"}` | "Search for 'text' in files" |
| Parse PDF | `{"operation": "parse_pdf", "path": "doc.pdf"}` | "Read PDF doc.pdf" |
| Parse CSV | `{"operation": "parse_csv", "path": "data.csv"}` | "Parse data.csv" |

**Example (JSON format):**

```python
result = await execute_file_task(
    '{"operation": "write", "path": "output.txt", "content": "Hello World"}',
    emit_log=my_emit
)
```

**Example (Natural language):**

```python
result = await execute_file_task(
    "Create a file called report.md with the research summary",
    emit_log=my_emit
)
```

**Direct Function Calls:**

```python
from backend.agents.file_agent import read_file, write_file, list_directory

# Read file
result = read_file("workspace/data.txt")
# {"success": True, "content": "..."}

# Write file
result = write_file("workspace/output.txt", "Hello")
# {"success": True, "path": "/full/path/workspace/output.txt"}

# List directory
result = list_directory("workspace")
# {"success": True, "files": [{"name": "file.txt", "type": "file", "size": 1024}, ...]}
```

---

### Verifier Agent

**File:** `backend/agents/verifier.py`

**Model:** Ollama llama3.2:3b (fast verification model)

**Purpose:** Validates agent action results and determines retry strategy.

**Capabilities:**
- Result verification
- Confidence scoring
- Retry recommendation
- File existence checks
- Command output analysis

**Functions:**

#### verify_action(action_description: str, stdout: str = "", stderr: str = "", screenshot_b64: str = "") → Dict

Verifies if an action succeeded.

**Input:**
- action_description: What was attempted
- stdout: Standard output (if applicable)
- stderr: Error output (if any)
- screenshot_b64: Screenshot for visual verification (optional)

**Output:**

```json
{
  "success": true,
  "confidence": 0.95,
  "reason": "Output indicates successful file creation",
  "retry_needed": false
}
```

**Output Fields:**

| Field | Type | Description |
|-------|------|-------------|
| success | boolean | Whether action succeeded |
| confidence | float | Confidence score (0.0-1.0) |
| reason | string | Explanation of assessment |
| retry_needed | boolean | Whether to retry the action |

**Example:**

```python
from backend.agents.verifier import verify_action

result = await verify_action(
    action_description="Create Python script",
    stdout="Script created successfully",
    stderr=""
)

if result['success']:
    print(f"Verified with {result['confidence']:.0%} confidence")
else:
    print(f"Failed: {result['reason']}")
```

---

#### verify_file_exists(path: str) → Dict

Checks if a file exists in the workspace.

**Input:**
- path: Relative or absolute file path

**Output:**

```json
{
  "success": true,
  "exists": true,
  "path": "/full/path/to/file.txt"
}
```

**Example:**

```python
result = await verify_file_exists("output.txt")
assert result['exists'] == True
```

---

#### verify_command_output(command: str, output: str) → Dict

Analyzes command output to determine success.

**Input:**
- command: Command that was executed
- output: Combined stdout/stderr

**Output:**

```json
{
  "success": true,
  "confidence": 0.85,
  "reason": "No error keywords found in output",
  "retry_needed": false
}
```

**Example:**

```python
result = await verify_command_output(
    command="python script.py",
    output="Processing complete\n"
)
```

---

## Tools Reference

### Approval System (tools/approval.py)

Risk-based approval system for high-risk actions.

**Functions:**

#### classify_risk(action: str) → str

Classifies action as "low" or "high" risk.

```python
from backend.tools.approval import classify_risk

risk = classify_risk("Delete all files")  # Returns "high"
risk = classify_risk("Read config.json")  # Returns "low"
```

**High-Risk Patterns:**
- delete, remove, rm, rmdir, shutil.rmtree
- send, smtp, email
- git push, deploy, publish
- format, wipe, overwrite
- purchase, payment
- password, credential, token, secret

---

#### request_approval(action: str, context: Any = None) → bool

Request user approval for action (blocks until response).

```python
from backend.tools.approval import request_approval

approved = await request_approval("Delete workspace folder")
if approved:
    # Proceed with action
    pass
else:
    # Cancel action
    pass
```

**Timeout:** 60 seconds (returns False)

---

#### resolve_approval(approved: bool)

Called by API endpoint to resolve pending approval.

```python
from backend.tools.approval import resolve_approval

# User clicked "Approve"
resolve_approval(True)

# User clicked "Reject"
resolve_approval(False)
```

---

### Browser Automation (tools/browser.py)

Playwright-based browser automation.

**Functions:**

#### navigate(url: str) → Dict

Navigate to URL.

```python
from backend.tools.browser import navigate

result = await navigate("https://example.com")
# {"success": True, "url": "https://example.com", "title": "Example Domain"}
```

---

#### click_element(selector: str) → Dict

Click element by CSS selector.

```python
result = await click_element("button#submit")
# {"success": True}
```

---

#### fill_input(selector: str, value: str) → Dict

Fill input field.

```python
result = await fill_input("input[name='email']", "user@example.com")
# {"success": True}
```

---

#### get_page_text() → str

Extract all visible text from current page.

```python
text = await get_page_text()
# Returns up to 8000 characters of page text
```

---

#### take_browser_screenshot() → str

Capture browser screenshot as base64 PNG.

```python
b64_png = await take_browser_screenshot()
# Returns base64-encoded PNG string
```

---

#### search_and_open(query: str) → Dict

Search DuckDuckGo and open first result.

```python
result = await search_and_open("Python documentation")
# {"success": True, "url": "https://docs.python.org/...", "title": "..."}
```

---

#### close_browser()

Close browser and cleanup.

```python
await close_browser()
```

---

### Memory System (tools/memory.py)

SQLite + ChromaDB for task history and semantic recall.

**Database Tables:**

#### tasks
- id (PRIMARY KEY)
- timestamp
- user_command
- task_plan (JSON)
- duration (seconds)
- success (0/1)

#### actions
- id (PRIMARY KEY)
- task_id (FOREIGN KEY)
- agent
- action_type
- input_data (JSON)
- output_data (JSON)
- success (0/1)
- timestamp

#### preferences
- key (PRIMARY KEY)
- value (JSON)

**Functions:**

#### log_task(user_command: str, task_plan: List[Dict]) → int

Log new task to database.

```python
from backend.tools.memory import log_task

task_id = log_task(
    "Create Python script",
    [{"id": 1, "agent": "code_agent", ...}]
)
```

---

#### update_task(task_id: int, success: bool, duration: float)

Update task with results.

```python
from backend.tools.memory import update_task

update_task(task_id=123, success=True, duration=5.2)
```

---

#### log_action(task_id: int, agent: str, action_type: str, input_data: Any, output_data: Any, success: bool)

Log agent action.

```python
from backend.tools.memory import log_action

log_action(
    task_id=123,
    agent="file_agent",
    action_type="write",
    input_data={"path": "output.txt", "content": "..."},
    output_data={"success": True},
    success=True
)
```

---

#### get_history(limit: int = 20) → List[Dict]

Retrieve task history.

```python
from backend.tools.memory import get_history

history = get_history(limit=10)
for task in history:
    print(f"{task['timestamp']}: {task['user_command']}")
```

---

#### store_memory(task_id: str, command: str, summary: str)

Store semantic memory in ChromaDB.

```python
from backend.tools.memory import store_memory

store_memory(
    task_id="123",
    command="Create Python script",
    summary="Successfully created hello.py with 50 lines of code"
)
```

---

#### recall_similar(query: str, n: int = 3) → List[str]

Query similar past tasks.

```python
from backend.tools.memory import recall_similar

similar = recall_similar("Python script", n=3)
for doc in similar:
    print(doc)  # Past task summaries
```

---

### Screen Capture (tools/screen.py)

Screenshot utilities using PIL and PyAutoGUI.

**Functions:**

#### take_screenshot(region: Optional[Tuple[int, int, int, int]] = None) → Image

Capture screen or region.

```python
from backend.tools.screen import take_screenshot

img = take_screenshot()  # Full screen
img = take_screenshot(region=(0, 0, 800, 600))  # Region (x, y, w, h)
```

---

#### screenshot_to_base64(img: Optional[Image] = None, region: Optional[Tuple] = None) → str

Convert screenshot to base64 PNG.

```python
from backend.tools.screen import screenshot_to_base64

b64_str = screenshot_to_base64()
# Can be sent to vision models
```

---

#### get_screen_size() → Tuple[int, int]

Get screen dimensions.

```python
from backend.tools.screen import get_screen_size

width, height = get_screen_size()
print(f"Screen: {width}x{height}")
```

---

### Shell Execution (tools/shell.py)

Command execution with timeout and output capture.

**Functions:**

#### run_command(command: str, cwd: Optional[str] = None, timeout: int = 60) → Dict

Execute shell command.

```python
from backend.tools.shell import run_command

result = run_command("python --version")
# {"success": True, "stdout": "Python 3.11.0\n", "stderr": "", "returncode": 0}
```

