# MUGEN-AI-OS Backend Project Context

This document is the working architecture handoff for the backend of MUGEN-AI-OS, a general-purpose autonomous OS assistant and multi-agent automation platform. It explains the product vision, current execution loop, which agent owns which work, what the orchestrator is trying to achieve, the JSON contract it must return, how the vision/PC controller works, and the redesign rules to keep the system scalable.

## Product Vision

MUGEN-AI-OS is intended to be an autonomous OS agent platform, not a narrow command runner.

The core product promise is:

- A user gives one high-level goal.
- The orchestrator decomposes that goal into tasks.
- Each task is assigned to the best available specialist agent.
- Independent tasks may be executed in parallel by the scheduler.
- Dependent tasks execute in the correct order.
- GUI/browser/software-install work is handled through screenshot-based PC control.
- Code/file/data work is handled by structured specialist agents.
- Connectors can add new abilities such as email, calendar, task scheduling, cloud storage, and custom user-built agents.

The platform should feel closer to an autonomous computer operator than a chatbot. It should be able to inspect the visible screen, reason about what state the OS/app is in, act, wait until the UI is ready, verify progress, and continue.

### Flagship Workflow Examples

Arduino/Tinkercad workflow:

```text
User: Open Chrome and make a traffic light demo in Arduino in Tinkercad.
```

Expected behavior:

- Orchestrator creates a dependency-aware plan.
- `pc_controller` opens Chrome.
- `pc_controller` navigates to Tinkercad.
- `pc_controller` signs in or waits for user intervention if needed.
- `code_agent` or an Arduino-specialist agent prepares the traffic-light logic.
- `pc_controller` builds the circuit/code in the Tinkercad UI through screenshot reasoning and clicking/typing.
- `verifier` confirms the final visible Tinkercad state.

Developer workstation workflow:

```text
User: Download and install VS Code and Python, make a GUI calculator in Python with Tkinter, and open that code in VS Code.
```

Expected behavior:

- Orchestrator creates separate official-source discovery/download/install tasks.
- Python and VS Code download tasks should be independent and marked with no dependency on each other.
- Installer execution tasks are high risk and should request approval.
- Code generation depends on Python being available.
- Opening the generated file in VS Code depends on both VS Code install and code creation.
- Final verification confirms VS Code is open with the calculator project/file loaded.

Future connector workflows:

- Schedule a task or recurring automation.
- Scan and summarize emails by day, week, sender, thread, or individual message.
- Create summaries, reminders, tickets, calendar events, reports, or files from connector data.
- Let users install, configure, or create new agents/connectors that expose additional tools to the orchestrator.

### Scalability Direction

The long-term architecture should support:

- Agent registry: discover available agents, capabilities, risk policies, and input/output schemas.
- Connector registry: Gmail/Outlook, calendar, task managers, cloud drives, browser sessions, IDEs, local apps, and user-defined tools.
- Capability-based routing: orchestrator chooses agents by declared capabilities instead of hardcoded names.
- Parallel scheduler: run independent tasks together when their dependencies and risk gates allow it.
- Human approval: pause for risky actions such as installer execution, payment, account changes, external sends, destructive file operations, and credential-sensitive flows.
- Durable runs: long workflows survive restarts and can be resumed.
- Rich memory: store successful plans, common UI paths, user preferences, installed software, and connector context.

## Current Backend Entry Points

- `backend/main.py` is a compatibility wrapper used by desktop launchers. It imports `socket_app` and `app` from `backend/app/main.py`.
- `backend/app/main.py` creates the FastAPI app, registers CORS, includes API routers, configures logging, and mounts Socket.IO at `/socket.io`.
- Active API route for commands: `backend/app/api/routes/agent.py`.
- Active execution graph: `backend/app/services/agent_service.py`.
- Local run command from `MUGEN-AI-OS-main`:

```powershell
python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload
```

The app also contains a legacy graph and legacy agent folder:

- `backend/graph.py`
- `backend/agents/*`

The FastAPI route currently uses `backend/app/services/*`. Keep the legacy copies in mind only if an older launcher path imports `backend/graph.py`.

## Configuration And Models

Primary config lives in `backend/app/core/config.py`.

The settings object loads `backend/.env` before reading values. API keys are read from `AI_API_KEYS` first and fall back to `GROQ_API_KEY`.

Current model roles:

- `ORCHESTRATOR_MODEL`: default `openai/gpt-oss-120b`
  - Used by `orchestrator.py` for task planning, replanning, and summaries.
- `FAST_MODEL`: default `openai/gpt-oss-20b`
  - Used by `verifier.py` and lightweight parsing/verification tasks.
- `CODE_MODEL`: default `qwen/qwen-2.5-coder-32b`
  - Used by `code_agent.py` for code generation and repair loops.
- `VISION_MODEL`: default `qwen/qwen3.6-27b`
  - Used by `pc_controller.py` for screenshot-driven GUI action selection and visual verification.

`config.py` includes runtime replacements for deprecated model names so old `.env` values do not immediately break the app. Example: `llama-3.3-70b-versatile` maps to `openai/gpt-oss-120b`.

## Agent Execution Loop

The graph in `backend/app/services/agent_service.py` runs this flow:

1. `orchestrate`
   - Calls `plan_tasks(command)` to produce a task list.
   - Logs the plan to SQLite.
2. `route`
   - Picks the next task whose dependencies are complete.
3. `approval_gate`
   - Used only for high-risk tasks.
4. Agent execution
   - `pc_controller`
   - `code_agent`
   - `research_agent`
   - `file_agent`
5. `verify`
   - Verifies the result.
   - Stops immediately for results already marked `verified`.
   - Stops retry loops when verifier returns `retry_needed: false`.
6. `summarize`
   - Generates or falls back to a final task summary.
   - Stores memory/history.

The graph should be deterministic where possible. LLM calls are useful for ambiguous planning, but direct filesystem and common OS actions should be routed by local rules first.

Current limitation:

- The task schema can represent parallelizable work through empty `depends_on` arrays.
- The current `agent_service.py` route loop still executes one ready task at a time.
- A future scheduler should select all currently ready independent tasks and run compatible low-risk agents concurrently.
- High-risk tasks, GUI tasks that fight over mouse/keyboard focus, and tasks sharing the same external app/session should remain serialized unless an agent declares safe concurrency.

## Orchestrator Agent

File: `backend/app/services/orchestrator.py`

The orchestrator is the planner and router. Its job is not to do work directly. Its goal is to transform a user command into the smallest safe dependency graph of executable tasks, each assigned to the correct specialist agent.

### Orchestrator Aim

The orchestrator targets these outcomes:

- Produce a minimal, atomic task plan.
- Choose the correct agent for each operation.
- Represent independent work with empty dependencies so the scheduler can parallelize it.
- Represent true ordering requirements with `depends_on`.
- Avoid redundant preflight work.
- Avoid routing filesystem work through GUI/screen automation.
- Avoid creating dependency chains unless a later task truly needs a previous result.
- Keep direct single-action commands as one-step plans.
- Decompose complex OS goals into download, install, code, GUI, verification, connector, and summary steps.
- Normalize bad LLM plans before execution.

### Current Orchestrator System Prompt

The active prompt is:

```text
You are JARVIS, the orchestrator for MUGEN-AI-OS: a general-purpose autonomous OS agent platform.
Given a user command, respond with ONLY a minimal dependency-aware JSON array of tasks.
Each task: { "id": int, "agent": "pc_controller|code_agent|research_agent|file_agent", "task": "description", "depends_on": [task_ids], "risk": "low|high" }
Planning goal: decompose complex OS workflows into safe atomic tasks while keeping simple direct commands as one task.
Independent tasks must have empty depends_on arrays so a scheduler can run them in parallel. Tasks that require prior state must depend on the producing task ids.
Agent routing rules:
- file_agent: create, read, write, edit, append, move, copy, delete, list, or inspect files/folders on disk. Any task mentioning .txt, .py, .json, .csv, .md, or a filesystem path must use file_agent.
- pc_controller: GUI/browser/installer actions only, such as opening apps, clicking, typing into windows, hotkeys, scrolling, website interactions, downloads, installers, and loading files in apps. Do not use it for filesystem checks or file creation.
- code_agent: coding projects, debugging code, or generating program logic beyond simple file writes. Use it for apps/scripts such as a Python Tkinter calculator.
- research_agent: web research, factual lookup, official download/source discovery, and summarization tasks.
Do not add pre-flight permission checks before direct file operations. If the user asks to create/write one file or folder, return exactly one file_agent task.
Downloads and installers are high risk when they execute software or modify system state. Prefer official sources.
Use dependencies only when a later task truly needs an earlier result.
```

### Expected Orchestrator JSON

The orchestrator must return a JSON array and nothing else.

Schema:

```json
[
  {
    "id": 1,
    "agent": "file_agent",
    "task": "{\"operation\":\"write\",\"path\":\"notes.md\",\"content\":\"hello\"}",
    "depends_on": [],
    "risk": "low"
  }
]
```

Fields:

- `id`: integer task id, unique inside the plan.
- `agent`: one of `pc_controller`, `code_agent`, `research_agent`, `file_agent`.
- `task`: executable task payload. For `file_agent`, prefer JSON operation strings.
- `depends_on`: list of task ids that must complete first. Use `[]` for most direct commands.
- `risk`: `low` or `high`.

### Good Planning Examples

Create a text file:

```json
[
  {
    "id": 1,
    "agent": "file_agent",
    "task": "{\"operation\":\"write\",\"path\":\"C:\\\\table_of_5.txt\",\"content\":\"1\\t2\\t3\\t4\\t5\"}",
    "depends_on": [],
    "risk": "low"
  }
]
```

Create a folder:

```json
[
  {
    "id": 1,
    "agent": "file_agent",
    "task": "{\"operation\":\"create_dir\",\"path\":\"C:\\\\Temp123\"}",
    "depends_on": [],
    "risk": "low"
  }
]
```

Open Notepad and type:

```json
[
  {
    "id": 1,
    "agent": "pc_controller",
    "task": "open notepad and type hello",
    "depends_on": [],
    "risk": "low"
  }
]
```

Research a topic:

```json
[
  {
    "id": 1,
    "agent": "research_agent",
    "task": "Research the current state of local LLM runtimes for Windows",
    "depends_on": [],
    "risk": "low"
  }
]
```

Developer workstation multi-agent plan:

```json
[
  {
    "id": 1,
    "agent": "research_agent",
    "task": "Find the official Windows download URL for Visual Studio Code.",
    "depends_on": [],
    "risk": "low"
  },
  {
    "id": 2,
    "agent": "research_agent",
    "task": "Find the official Windows download URL for Python.",
    "depends_on": [],
    "risk": "low"
  },
  {
    "id": 3,
    "agent": "pc_controller",
    "task": "Download and run the official Visual Studio Code installer.",
    "depends_on": [1],
    "risk": "high"
  },
  {
    "id": 4,
    "agent": "pc_controller",
    "task": "Download and run the official Python installer. Enable Add Python to PATH if visible.",
    "depends_on": [2],
    "risk": "high"
  },
  {
    "id": 5,
    "agent": "code_agent",
    "task": "Create a Python Tkinter GUI calculator project.",
    "depends_on": [4],
    "risk": "low"
  },
  {
    "id": 6,
    "agent": "pc_controller",
    "task": "Open Visual Studio Code and load the generated calculator project.",
    "depends_on": [3, 5],
    "risk": "low"
  }
]
```

In a future parallel scheduler, tasks `1` and `2` are ready together. Tasks `3` and `4` become ready independently after their own research/download-source tasks. Task `6` waits for both VS Code and the code project.

Tinkercad/Arduino browser automation plan:

```json
[
  {
    "id": 1,
    "agent": "pc_controller",
    "task": "Open Chrome and navigate to Tinkercad Circuits.",
    "depends_on": [],
    "risk": "low"
  },
  {
    "id": 2,
    "agent": "code_agent",
    "task": "Prepare Arduino traffic light demo code with red, yellow, and green LEDs.",
    "depends_on": [],
    "risk": "low"
  },
  {
    "id": 3,
    "agent": "pc_controller",
    "task": "In Tinkercad, create a new circuit and build the traffic light demo using the prepared Arduino code.",
    "depends_on": [1, 2],
    "risk": "low"
  },
  {
    "id": 4,
    "agent": "pc_controller",
    "task": "Verify the Tinkercad traffic light circuit and code are visible and ready to simulate.",
    "depends_on": [3],
    "risk": "low"
  }
]
```

This kind of task depends heavily on the vision loop. `pc_controller` must inspect the full screenshot, reason about the browser state, click/type, wait for the UI to settle, and verify each meaningful state transition.

### Bad Plans To Avoid

Do not add this kind of preflight dependency before a direct file write:

```json
[
  {
    "id": 1,
    "agent": "pc_controller",
    "task": "Verify write permissions on the C: drive",
    "depends_on": [],
    "risk": "low"
  },
  {
    "id": 2,
    "agent": "file_agent",
    "task": "Create file C:\\\\table_of_5.txt",
    "depends_on": [1],
    "risk": "low"
  }
]
```

This is bad because filesystem writes should be attempted by `file_agent` directly. If permissions fail, the file agent returns the real OS error.

## Rule-Based Planning And Normalization

`orchestrator.py` now has local deterministic planning before calling the LLM.

It handles:

- Folder creation:
  - `create folder in c drive with name of Temp123`
  - `create directory C:\Work\Demo`
- File creation/edit/write for:
  - `.txt`
  - `.py`
  - `.json`
  - `.csv`
  - `.md`
- Relative paths:
  - `notes.md`
  - `scripts/task.py`
  - `config.json`
- Absolute Windows paths:
  - `C:\table_of_5.txt`
  - `C:\Temp123`
- Simple app opening:
  - `open notepad`
  - `open calc`
- Simple Notepad typing:
  - `open notepad and type hello`
- Research intent:
  - `search`
  - `research`
  - `look up`
  - `find information`

After LLM planning, `_validate_tasks()` normalizes the plan:

- Converts file/path operations from `pc_controller` to `file_agent`.
- Drops unnecessary preflight tasks such as `exists` or `check_write_permission` when a write/create task exists.
- Removes dependencies on dropped preflight tasks.
- Discards invalid agents or empty tasks.

## File Agent

File: `backend/app/services/file_agent.py`

The file agent owns direct filesystem operations. It is the correct agent for path and file work, including absolute paths like `C:\file.txt` and relative workspace paths like `notes.md`.

Supported operations include:

- `exists`
- `check_write_permission`
- `read`
- `write`
- `append`
- `move`
- `copy`
- `delete`
- `list`
- `create_dir`
- `search`
- `parse_pdf`
- `parse_csv`

The file agent accepts JSON operation payloads when possible:

```json
{"operation":"write","path":"notes.md","content":"hello"}
```

It also has a local parser for common natural-language file commands so the system does not need an LLM for every direct file action.

Important design rule:

- Try the real operation directly.
- Return the real OS error if it fails.
- Do not ask `pc_controller` to verify permissions before writing a file.

## PC Controller / Vision Agent

File: `backend/app/services/pc_controller.py`

The PC controller is the OS GUI/vision action agent. It should not be used for filesystem operations. It should be used when the task requires interacting with visible UI.

### Current Vision Model

The active vision model setting is:

```text
VISION_MODEL = qwen/qwen3.6-27b
VISION_MODEL_FALLBACK = qwen/qwen3.6-27b
```

This model is called through `execute_groq_completion()` in `backend/app/services/llm_service.py`, which also handles key rotation and model fallbacks.

### What The Vision Agent Does

For ambiguous GUI tasks, `pc_controller` runs a loop:

1. Capture the full current screen with `screenshot_to_base64()`.
2. Send the screenshot plus the last few action outcomes to the vision model.
3. Ask the model to reason about the whole screen and choose exactly one next GUI action.
4. Execute that one action.
5. Wait dynamically for the UI to settle before taking the next screenshot.
6. Track whether the action produced visible screen change.
7. Repeat until verified complete, stuck, or `max_steps` is reached.

The loop intentionally follows a browser-use / Antigravity-style rhythm:

```text
perceive -> reason -> act -> wait for stable UI -> perceive again -> verify
```

The action prompt expects this JSON object:

```json
{
  "reasoning": "one short sentence describing what is visible and why this action is next",
  "action": "click|type|open_app|scroll|hotkey|done",
  "target": "description of target element",
  "value": "text/app/keys/scroll amount",
  "coordinates": {"x": 0, "y": 0}
}
```

`done` is not trusted blindly. If the model says `done`, `pc_controller` captures another screenshot and asks the vision model to verify the completed state with:

```json
{"done": true, "reason": "brief explanation"}
```

If verification rejects `done`, the rejected completion claim is added to step history and the loop continues.

### Dynamic Readiness Waiting

After every PyAutoGUI action, `pc_controller` calls `wait_for_screen_stable()`.

That function:

- polls screenshots every `0.35s`
- hashes each screenshot
- returns once consecutive screenshots match
- caps waiting at `8s`

This avoids the old failure mode where the next screenshot happened immediately after a click, before Windows or the app had repainted.

### Step History And Stuck Detection

The controller stores a compact history of the last few actions:

```json
{
  "step": 3,
  "action": "click",
  "target": "Save button",
  "reasoning": "The save button is visible in the lower-right corner.",
  "screen_changed": true
}
```

This history is included in the next prompt so the model can avoid repeating a failed click or stale target.

If three consecutive actions produce no visible screen change, the controller exits early with a clear failure reason instead of burning the full step budget.

The default GUI step budget is now `20`, because realistic GUI tasks often require several atomic interactions. The higher budget is bounded by stuck detection and final verification.

### Deterministic PC Actions

Some PC tasks bypass vision because they are clear:

- `open app calc.exe`
- `open notepad`
- `open notepad and type hello`
- explicit PowerShell command tasks

### Non-JSON Output Handling

The PC controller now uses `_parse_json_or_fallback()` and `_subprocess_result()` so empty or plain-text output does not crash the graph.

Fallback shape:

```json
{
  "success": true,
  "output": "plain stdout",
  "error": "",
  "returncode": 0,
  "command": "command text",
  "action_taken": "run_command",
  "verified": true
}
```

This prevents errors like:

```text
Expecting value: line 1 column 1 (char 0)
```

from becoming unhandled execution failures.

## Verifier

File: `backend/app/services/verifier.py`

The verifier decides whether an action result should count as successful and whether retry/replan makes sense.

Current behavior:

- If an agent result includes `verified: true`, `agent_service.py` trusts the structured result and skips LLM verification.
- Parser failures and empty/non-JSON vision outputs are marked non-retriable.
- When `retry_needed: false`, `agent_service.py` stops the replan loop.

Non-retriable markers include:

- `Expecting value: line 1 column 1`
- `JSONDecodeError`
- empty action response
- empty verification response
- vision model returned empty/non-JSON output

This prevents infinite loops where the orchestrator keeps creating new permission-check tasks that fail the same way.

## LLM Service And Key Rotation

File: `backend/app/services/llm_service.py`

The shared Groq wrapper:

- Lazily initializes `APIKeyRotator`.
- Rotates keys across requests.
- Marks auth failures as invalid.
- Temporarily cools down rate-limited keys.
- Detects model errors and tries configured fallback models.

File: `backend/app/core/security.py`

The key rotator is coroutine-safe and uses an `asyncio.Lock`.

## Agent Ownership Rules

Use these routing rules when changing prompts, parsers, or new agents:

- `file_agent`
  - Anything with file extensions or filesystem paths.
  - Create/write/edit/read/delete/list/move/copy folders or files.
  - No GUI or screenshots.
- `pc_controller`
  - GUI-only tasks.
  - App launching, clicking, typing into windows, hotkeys, scrolling.
  - Vision-guided UI automation.
  - Do not use for file writes/checks.
- `code_agent`
  - Generate or modify code projects.
  - Run/test/repair generated code.
  - More complex than simple file write.
- `research_agent`
  - Web search, page fetch, evidence gathering, report synthesis.
- `scheduler_agent` or `automation_service` future role
  - One-time reminders, recurring automations, quiet-hour-aware jobs, and long-running monitors.
  - Should persist schedules durably instead of relying on an in-memory loop.
- `mail_agent` future role
  - Email search, day-wise summaries, week-wise summaries, sender/thread summaries, and individual email summaries.
  - Should use an authenticated connector/API when available, not screen scraping, unless no connector exists.
- connector agents future role
  - Gmail/Outlook, Calendar, Drive/Dropbox, GitHub, Trello/Asana/Todoist, IDEs, browsers, or user-created tools.
  - Each connector should declare capabilities, required auth, risk class, allowed operations, and output schema.
- `verifier`
  - Validate outputs and decide retryability.
  - Should not invent new work.
- `orchestrator`
  - Plan and route only.
  - Should not execute.
  - Should not add preflight checks unless user explicitly asks for a check.
  - Should route by capabilities as the agent registry matures, not only by hardcoded agent names.

## Redesign And Tuning Notes

### Current Direction

The backend should evolve toward a tool-oriented OS assistant:

- Deterministic tools for direct operations.
- LLM planning only where ambiguity exists.
- Small dependency-aware plans with clear ownership.
- Structured result envelopes from every agent.
- Verification that can stop loops instead of always retrying.
- Capability-based routing for built-in agents, connectors, and user-created agents.
- Parallel execution for independent tasks when the agents and risk policies allow it.

### Recommended Next Improvements

1. Add a shared `AgentResult` schema.
   - Standard fields: `success`, `output`, `error`, `summary`, `action_taken`, `verified`, `retryable`, `metadata`.
2. Add a shared `Task` schema.
   - Standard fields: `id`, `agent`, `task`, `depends_on`, `risk`, `capability`, `inputs`, `expected_output`.
3. Replace stringified JSON task payloads with typed dictionaries internally.
   - Keep JSON strings only for LLM input/output boundaries.
4. Add a router test suite.
   - Test file paths, app opens, research prompts, code prompts, and risky operations.
5. Add permission/risk policy separate from orchestrator.
   - The orchestrator should not decide security by regex alone.
6. Add a `shell_agent` or `command_agent` if subprocess execution becomes a first-class feature.
   - Keep it separate from `pc_controller`, which should remain GUI-focused.
7. Add loop guard metadata.
   - Track failed signatures: agent + task + error.
   - Stop after repeated identical failures even if an LLM suggests a replan.
8. Add model health/status diagnostics.
   - Show selected model, fallback model, invalid key count, and last provider error.
9. Add an agent/capability registry.
   - Each agent should declare name, capabilities, input schema, output schema, concurrency policy, risk policy, auth needs, and whether it uses GUI focus.
10. Add a parallel scheduler.
   - Run ready tasks with no unresolved dependencies concurrently when their agents are concurrency-safe.
   - Serialize `pc_controller` tasks because mouse/keyboard/screen focus is shared.
   - Allow `research_agent`, download-source discovery, code generation, file parsing, and connector reads to run in parallel when safe.
11. Add connector-backed agents.
   - Start with mail, calendar, tasks/reminders, cloud files, browser session, and IDE integrations.
   - Prefer APIs/connectors over GUI automation for structured external data.
12. Add durable workflow state.
   - Store task graph, task status, approvals, partial results, screenshots, and retry history so long workflows can resume.

### Prompt Tuning Principle

Prompts should describe ownership boundaries, but code must enforce them. The orchestrator prompt can reduce bad plans, but `_validate_tasks()` and local rule routing are the safety net that prevents one bad LLM response from sending the graph into a replan loop.

## Known Issues To Watch

- `backend/agents/*` is legacy but still imported by `backend/graph.py`.
- Active FastAPI route uses `backend/app/services/*`.
- Some docs still mention older model names and older `backend/agents/*` paths.
- The current graph represents dependencies but still executes ready tasks sequentially. True parallel execution needs a scheduler redesign.
- Absolute writes to `C:\` can still fail under normal Windows permissions. That is expected and should be reported by `file_agent`, not pre-checked by `pc_controller`.
- `.env` is ignored by git. Never commit real API keys.

## Quick Validation Examples

Expected local routing:

```text
create file notes.md and write hello into it
=> file_agent write notes.md

write print(1) to scripts/task.py
=> file_agent write scripts/task.py

edit config.json and write {}
=> file_agent write config.json

create folder in c drive with name of Temp123
=> file_agent create_dir C:\Temp123

open notepad and type hello
=> pc_controller deterministic Notepad action

research latest Windows automation libraries
=> research_agent
```

Expected subprocess fallback:

```json
{
  "success": true,
  "output": "plain output",
  "error": "",
  "returncode": 0
}
```

Expected verifier behavior:

```json
{
  "success": false,
  "confidence": 0.95,
  "reason": "The agent returned empty or non-JSON output where structured data was expected. Retrying the same route is unlikely to fix the routing/parsing issue.",
  "retry_needed": false
}
```
