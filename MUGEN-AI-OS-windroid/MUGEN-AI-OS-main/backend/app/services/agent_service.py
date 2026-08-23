import time
import operator
import logging
import json
from typing import TypedDict, Annotated, Dict, Any, List, Optional
from langgraph.graph import StateGraph, END, START

from backend.app.core.config import settings
from backend.app.services.memory_service import log_task, update_task, log_action, store_memory
from backend.app.services.approval_service import request_approval
from backend.app.services.orchestrator import plan_tasks, generate_summary, replan_after_failure
from backend.app.services.pc_controller import execute_pc_task
from backend.app.services.code_agent import execute_code_task
from backend.app.services.research_agent import execute_research_task
from backend.app.services.file_agent import execute_file_task
from backend.app.services.verifier import verify_action

logger = logging.getLogger("jarvis.agent_service")

class JARVISState(TypedDict):
    user_command: str
    task_plan: list
    current_task: dict
    completed_tasks: Annotated[list, operator.add]
    failed_tasks: Annotated[list, operator.add]
    retry_count: int
    final_summary: str
    awaiting_approval: bool
    emit_log: any  # Callback injected at runtime
    task_id: int   # SQLite task primary key
    start_time: float

async def emit_progress(state: JARVISState, message: str, agent: str = "system"):
    if state.get("emit_log"):
        await state["emit_log"]("agent_progress", {
            "agent": agent,
            "message": message
        })

# ─────────────────────────────────────────────
# Graph Nodes
# ─────────────────────────────────────────────

async def orchestrate_node(state: JARVISState) -> Dict[str, Any]:
    """Generates the initial task plan based on the user's command."""
    cmd = state["user_command"]
    await emit_progress(state, f"Creating execution plan for: '{cmd}'", "orchestrator")
    
    plan = await plan_tasks(cmd)
    if not plan:
        await emit_progress(state, "Failed to generate plan. Defaulting to PC controller task.", "orchestrator")
        plan = [{
            "id": 1,
            "agent": "pc_controller",
            "task": cmd,
            "depends_on": [],
            "risk": "low"
        }]

    # Log task in SQLite
    task_id = log_task(cmd, plan)
    
    msg = f"Plan created with {len(plan)} task(s)."
    await emit_progress(state, msg, "orchestrator")
    
    return {
        "task_plan": plan,
        "task_id": task_id,
        "completed_tasks": [],
        "failed_tasks": [],
        "retry_count": 0,
        "start_time": time.time()
    }

async def route_node(state: JARVISState) -> Dict[str, Any]:
    """Determines the next task to run based on dependencies."""
    completed_ids = {t["id"] for t in state.get("completed_tasks", [])}
    failed_ids = {t["id"] for t in state.get("failed_tasks", [])}
    executed_ids = completed_ids.union(failed_ids)
    
    next_task = None
    for task in state["task_plan"]:
        if task["id"] not in executed_ids:
            deps = task.get("depends_on", [])
            if all(dep in completed_ids for dep in deps):
                next_task = task
                break

    if next_task is None:
        unexecuted = [t for t in state["task_plan"] if t["id"] not in executed_ids]
        if unexecuted:
            for t in unexecuted:
                await emit_progress(state, f"Skipping task {t['id']} ({t['task']}) due to failed dependency.", "system")
                log_action(state["task_id"], t["agent"], "skip", t, {"error": "Dependency failed"}, False)
            return {
                "failed_tasks": unexecuted,
                "current_task": None
            }

    return {
        "current_task": next_task
    }

async def approval_node(state: JARVISState) -> Dict[str, Any]:
    """Gate node for high risk actions."""
    task = state["current_task"]
    await emit_progress(state, f"Requesting approval for: {task['task']}", "system")
    
    from backend.app.services.approval_service import set_approval_callback
    
    async def cb(action, risk, context):
        if state.get("emit_log"):
            await state["emit_log"]("approval_needed", {
                "action": action,
                "risk": risk,
                "context": context
            })
            
    set_approval_callback(cb)
    
    # Wait for user input (60s timeout)
    approved = await request_approval(task["task"], context=task)
    
    if approved:
        await emit_progress(state, "Action approved. Executing...", "system")
        return {"awaiting_approval": False}
    else:
        await emit_progress(state, "Action rejected or timed out.", "system")
        task_with_rejection = {**task, "result": {"success": False, "error": "Rejected by user"}}
        return {
            "awaiting_approval": False,
            "current_task": task_with_rejection
        }

def task_with_dependency_context(state: JARVISState, task: Dict[str, Any]) -> str:
    deps = task.get("depends_on", [])
    if not deps:
        return task["task"]

    completed_by_id = {item.get("id"): item for item in state.get("completed_tasks", [])}
    context_blocks = []
    for dep_id in deps:
        dep = completed_by_id.get(dep_id)
        if not dep:
            continue
        result = dep.get("result", {})
        summary = result.get("summary") or result.get("output") or result.get("reason") or ""
        sources = result.get("sources") or []
        source_text = f"\nSources: {', '.join(sources)}" if sources else ""
        if summary or source_text:
            context_blocks.append(f"Task {dep_id} result ({dep.get('agent')}):\n{summary}{source_text}")

    if not context_blocks:
        return task["task"]

    return (
        f"{task['task']}\n\n"
        "Use this completed dependency context when needed:\n"
        + "\n\n".join(context_blocks)
    )

async def execute_pc_node(state: JARVISState) -> Dict[str, Any]:
    task = state["current_task"]
    task_text = task_with_dependency_context(state, task)
    await emit_progress(state, f"Executing PC control task: {task['task']}", "pc_controller")
    res = await execute_pc_task(task_text, state["emit_log"])
    return {"current_task": {**task, "result": res}}

async def execute_code_node(state: JARVISState) -> Dict[str, Any]:
    task = state["current_task"]
    task_text = task_with_dependency_context(state, task)
    await emit_progress(state, f"Executing coding task: {task['task']}", "code_agent")
    res = await execute_code_task(task_text, str(settings.WORKSPACE_DIR), state["emit_log"], state=state)
    return {"current_task": {**task, "result": res}}

async def execute_research_node(state: JARVISState) -> Dict[str, Any]:
    task = state["current_task"]
    task_text = task_with_dependency_context(state, task)
    await emit_progress(state, f"Executing research task: {task['task']}", "research_agent")
    res = await execute_research_task(task_text, state["emit_log"], state=state)
    return {"current_task": {**task, "result": res}}

async def execute_file_node(state: JARVISState) -> Dict[str, Any]:
    task = state["current_task"]
    task_text = task_with_dependency_context(state, task)
    await emit_progress(state, f"Executing file operation: {task['task']}", "file_agent")
    res = await execute_file_task(task_text, state["emit_log"], state=state)
    return {"current_task": {**task, "result": res}}

async def verify_node(state: JARVISState) -> Dict[str, Any]:
    """Runs verification on the result of the current task."""
    task = state["current_task"]
    res = task.get("result", {})
    success = res.get("success", False)
    err = res.get("error", "")
    out = res.get("output", "") or res.get("summary", "")

    if res.get("verified") or (success is True and res.get("action_taken")):
        log_action(
            state["task_id"],
            task["agent"],
            res.get("action_taken", "execute"),
            task["task"],
            res,
            success
        )
        if success:
            await emit_progress(state, f"Task completed: {res.get('summary', 'local result verified')}", "verifier")
            return {"completed_tasks": [task], "retry_count": 0}
        await emit_progress(state, f"Task failed: {err or res.get('reason', 'local action failed')}", "verifier")
        return {"failed_tasks": [task], "retry_count": 0}
    
    if err == "Rejected by user":
        await emit_progress(state, "Action rejected by user. Marking task as failed.", "system")
        log_action(
            state["task_id"],
            task["agent"],
            "approval_rejection",
            task["task"],
            res,
            False
        )
        return {
            "failed_tasks": [task],
            "retry_count": 0
        }
        
    await emit_progress(state, f"Verifying task results...", "verifier")
    
    verify_res = await verify_action(task["task"], stdout=str(out), stderr=str(err))
    verified_success = verify_res.get("success", False)
    
    log_action(
        state["task_id"],
        task["agent"],
        res.get("action_taken", "execute"),
        task["task"],
        res,
        verified_success
    )

    if verified_success:
        await emit_progress(state, f"Task successfully verified: {verify_res.get('reason', '')}", "verifier")
        return {
            "completed_tasks": [task],
            "retry_count": 0
        }
    else:
        reason = verify_res.get("reason", "Verification failed")
        await emit_progress(state, f"Verification failed: {reason}", "verifier")
        if not verify_res.get("retry_needed", True):
            await emit_progress(state, "Verifier marked this failure as non-retriable. Stopping replan loop.", "system")
            return {
                "failed_tasks": [task],
                "retry_count": 0
            }
        if state["retry_count"] < settings.MAX_RETRIES:
            new_retry = state["retry_count"] + 1
            await emit_progress(state, f"Retrying task (Attempt {new_retry}/{settings.MAX_RETRIES})...", "system")
            failure_context = {
                "reason": reason,
                "result": res,
                "history": res.get("history", []),
                "last_action": res.get("action_taken", ""),
                "steps": res.get("steps"),
            }
            replan = await replan_after_failure(state["task_plan"], task, json.dumps(failure_context, default=str))
            return {
                "retry_count": new_retry,
                "task_plan": replan,
                "current_task": None
            }
        else:
            await emit_progress(state, f"Max retries reached. Task failed.", "system")
            return {
                "failed_tasks": [task],
                "retry_count": 0
            }

async def summarize_node(state: JARVISState) -> Dict[str, Any]:
    """Generates the final summary of the command run."""
    await emit_progress(state, "All tasks processed. Generating execution summary...", "orchestrator")
    summary = await generate_summary(state["completed_tasks"], state["failed_tasks"])
    
    duration = time.time() - state["start_time"]
    
    success = len(state["failed_tasks"]) == 0
    update_task(state["task_id"], success, duration)
    store_memory(str(state["task_id"]), state["user_command"], summary)
    
    await emit_progress(state, "JARVIS execution completed.", "system")
    
    if state.get("emit_log"):
        await state["emit_log"]("task_complete", {
            "summary": summary,
            "duration": duration
        })
        
    return {
        "final_summary": summary
    }

# ─────────────────────────────────────────────
# Routing Decider Functions
# ─────────────────────────────────────────────

def decider_after_route(state: JARVISState) -> str:
    curr = state.get("current_task")
    if curr is None:
        return "summarize"
    
    if curr.get("risk") == "high":
        return "approval_gate"
        
    return curr["agent"]

def decider_after_approval(state: JARVISState) -> str:
    curr = state.get("current_task")
    res = curr.get("result", {})
    if res.get("error") == "Rejected by user":
        return "verify"
    return curr["agent"]

def decider_after_verify(state: JARVISState) -> str:
    return "route"

# ─────────────────────────────────────────────
# Build and Compile Graph
# ─────────────────────────────────────────────

def build_jarvis_graph():
    workflow = StateGraph(JARVISState)
    
    workflow.add_node("orchestrate", orchestrate_node)
    workflow.add_node("route", route_node)
    workflow.add_node("approval_gate", approval_node)
    workflow.add_node("pc_controller", execute_pc_node)
    workflow.add_node("code_agent", execute_code_node)
    workflow.add_node("research_agent", execute_research_node)
    workflow.add_node("file_agent", execute_file_node)
    workflow.add_node("verify", verify_node)
    workflow.add_node("summarize", summarize_node)
    
    workflow.add_edge(START, "orchestrate")
    workflow.add_edge("orchestrate", "route")
    
    workflow.add_conditional_edges(
        "route",
        decider_after_route,
        {
            "approval_gate": "approval_gate",
            "pc_controller": "pc_controller",
            "code_agent": "code_agent",
            "research_agent": "research_agent",
            "file_agent": "file_agent",
            "summarize": "summarize"
        }
    )
    
    workflow.add_conditional_edges(
        "approval_gate",
        decider_after_approval,
        {
            "pc_controller": "pc_controller",
            "code_agent": "code_agent",
            "research_agent": "research_agent",
            "file_agent": "file_agent",
            "verify": "verify"
        }
    )
    
    workflow.add_edge("pc_controller", "verify")
    workflow.add_edge("code_agent", "verify")
    workflow.add_edge("research_agent", "verify")
    workflow.add_edge("file_agent", "verify")
    
    workflow.add_conditional_edges(
        "verify",
        decider_after_verify,
        {
            "pc_controller": "pc_controller",
            "code_agent": "code_agent",
            "research_agent": "research_agent",
            "file_agent": "file_agent",
            "route": "route"
        }
    )
    
    workflow.add_edge("summarize", END)
    
    return workflow.compile()

_graph = build_jarvis_graph()

async def run_graph(command: str, emit_log) -> dict:
    """Executes the compiled LangGraph machine with the given command and logger callback."""
    initial_state = {
        "user_command": command,
        "task_plan": [],
        "current_task": None,
        "completed_tasks": [],
        "failed_tasks": [],
        "retry_count": 0,
        "final_summary": "",
        "awaiting_approval": False,
        "emit_log": emit_log,
        "task_id": 0,
        "start_time": time.time()
    }
    
    try:
        final_state = await _graph.ainvoke(initial_state)
        return {
            "success": len(final_state.get("failed_tasks", [])) == 0,
            "summary": final_state.get("final_summary", ""),
            "completed": len(final_state.get("completed_tasks", [])),
            "failed": len(final_state.get("failed_tasks", []))
        }
    except Exception as e:
        logger.error(f"run_graph failed: {e}")
        return {
            "success": False,
            "summary": f"Graph execution error: {e}",
            "completed": 0,
            "failed": 1
        }
