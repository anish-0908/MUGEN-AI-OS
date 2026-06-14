# MUGEN Cover App + MUGEN AI OS Integration

This prototype has two parts:

- `Mugen Cover App/` is the desktop UI. It shows the control hub, floating animated assistant, settings, logs, command input, voice trigger, and approval controls.
- `MUGEN-AI-OS-main/` is the AI agent backend. It exposes a FastAPI REST API and Socket.IO event stream for commands, task progress, approval prompts, voice transcription, history, and UI-managed settings.

The UI talks to the backend through `Mugen Cover App/mugen_control_hub.py`.

## What Was Connected

- The UI can start the backend process on `http://127.0.0.1:8001` when you click **Launch Agent**.
- The UI sends text commands to `POST /command`.
- The UI sends voice requests to `POST /voice`; the transcribed text is automatically submitted as a command.
- The UI sends approvals to `POST /approve` and rejections to `POST /reject`.
- The UI listens to Socket.IO events from `/socket.io` and renders backend progress in the console/log table.
- The UI syncs agent name, theme, active skills, animation speed, workspace path, and selected model to `POST /ui/config`.
- The backend stores UI preferences in the local SQLite database at `MUGEN-AI-OS-main/data/jarvis.db`.

## Install Requirements

Use Python 3.11 or newer.

### Backend

```powershell
cd "d:\Mugen Cover\Mugen Cover App\MUGEN-AI-OS-main"
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r backend\requirements.txt
python -m playwright install chromium
```

### UI

Open a new terminal:

```powershell
cd "d:\Mugen Cover\Mugen Cover App\Mugen Cover App"
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Run

### Option 1: UI-managed backend

```powershell
cd "d:\Mugen Cover\Mugen Cover App\Mugen Cover App"
.\.venv\Scripts\activate
python main.py
```

Then click **Launch Agent**. The UI will try to start the backend automatically and connect Socket.IO.

### Option 2: Start backend manually

Terminal 1:

```powershell
cd "d:\Mugen Cover\Mugen Cover App\MUGEN-AI-OS-main"
.\.venv\Scripts\activate
python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload
```

Terminal 2:

```powershell
cd "d:\Mugen Cover\Mugen Cover App\Mugen Cover App"
.\.venv\Scripts\activate
python main.py
```

## Backend API

- `GET /health`: service health.
- `GET /status`: active/completed backend tasks.
- `POST /command`: run a user command through the agent graph.
- `POST /voice`: record and transcribe microphone audio.
- `POST /approve`: approve a pending risky action.
- `POST /reject`: reject a pending risky action.
- `GET /history`: read recent task history.
- `DELETE /history`: clear task history.
- `GET /ui/config`: read UI-managed settings.
- `POST /ui/config`: save UI-managed settings.
- `POST /ui/skills`: save enabled/disabled module flags.
- `POST /ui/credentials`: prototype credential storage.

## Socket.IO Events

The backend emits:

- `agent_progress`: live agent status messages.
- `approval_needed`: action needs user approval.
- `task_complete`: command finished.
- `error`: backend or agent error.

The PyQt bridge receives these events and forwards them into the UI log system.

## Options You Can Change

- Backend host/port: edit `MUGEN-AI-OS-main/backend/config.py` (`HOST`, `PORT`) and update `MUGEN_BACKEND_URL` for the UI if you move away from `127.0.0.1:8001`.
- UI backend URL: set `MUGEN_BACKEND_URL`, for example:

```powershell
$env:MUGEN_BACKEND_URL="http://127.0.0.1:8001"
python main.py
```

- Models and retry behavior: edit `MUGEN-AI-OS-main/backend/config.py`.
- Workspace boundary: change **Agent Root Workspace Path** in the UI, or edit `WORKSPACE_DIR` in `backend/config.py`.
- Enabled modules: toggle cards in **System Modules**. These settings are synced to the backend as UI preferences.
- Voice duration: the UI currently sends 5 seconds to `/voice`; change the `pybridge.transcribeVoice(5.0)` call in `frontend/app.js`.
- Credential handling: `/ui/credentials` is prototype storage in SQLite. For real use, replace it with Windows Credential Manager, encrypted files, or another vault.

## Safety Notes

This is a demo prototype for an AI agent with OS-level control. Keep approval enabled for high-risk operations, use a restricted workspace path while testing, and avoid storing real production credentials until credential storage is upgraded.
