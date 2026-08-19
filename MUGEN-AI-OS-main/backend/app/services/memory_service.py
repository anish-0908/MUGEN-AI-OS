import sqlite3
import json
import os
import logging
from datetime import datetime
from typing import List, Dict, Optional, Any
from backend.app.core.config import settings

logger = logging.getLogger("jarvis.memory")

_db_conn = None

def init_db():
    """Initialize SQLite database tables."""
    global _db_conn
    os.makedirs(os.path.dirname(settings.DB_PATH), exist_ok=True)
    _db_conn = sqlite3.connect(settings.DB_PATH, check_same_thread=False)
    _db_conn.row_factory = sqlite3.Row
    cursor = _db_conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            user_command TEXT NOT NULL,
            task_plan TEXT,
            duration REAL,
            success INTEGER DEFAULT 0
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER,
            agent TEXT NOT NULL,
            action_type TEXT NOT NULL,
            input_data TEXT,
            output_data TEXT,
            success INTEGER DEFAULT 0,
            timestamp TEXT NOT NULL,
            FOREIGN KEY(task_id) REFERENCES tasks(id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS preferences (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    _db_conn.commit()

def log_task(user_command: str, task_plan: List[Dict]) -> int:
    """Log a task and return its task_id (integer)."""
    conn = _get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO tasks (timestamp, user_command, task_plan) VALUES (?, ?, ?)",
        (datetime.now().isoformat(), user_command, json.dumps(task_plan))
    )
    conn.commit()
    return cursor.lastrowid

def update_task(task_id: int, success: bool, duration: float):
    """Update task record with success status and execution duration."""
    conn = _get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tasks SET success = ?, duration = ? WHERE id = ?",
        (1 if success else 0, duration, task_id)
    )
    conn.commit()

def log_action(task_id: int, agent: str, action_type: str, input_data: Any, output_data: Any, success: bool):
    """Log an agent action under a specific task_id."""
    conn = _get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO actions (task_id, agent, action_type, input_data, output_data, success, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            task_id,
            agent,
            action_type,
            json.dumps(input_data, default=str),
            json.dumps(output_data, default=str),
            1 if success else 0,
            datetime.now().isoformat()
        )
    )
    conn.commit()

def get_history(limit: int = 20) -> List[Dict[str, Any]]:
    """Retrieve historical tasks from SQLite."""
    conn = _get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    return [dict(row) for row in rows]

def set_preference(key: str, value: Any):
    """Set preference key-value pair."""
    conn = _get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO preferences (key, value) VALUES (?, ?)",
        (key, json.dumps(value))
    )
    conn.commit()

def get_preference(key: str) -> Optional[Any]:
    """Retrieve preference key-value pair."""
    conn = _get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM preferences WHERE key = ?", (key,))
    row = cursor.fetchone()
    if row:
        return json.loads(row["value"])
    return None

def _get_db():
    global _db_conn
    if _db_conn is None:
        init_db()
    return _db_conn

# Initialize DB on module import
init_db()


# ─────────────────────────────────────────────
# ChromaDB Layer
# ─────────────────────────────────────────────
_chroma_collection = None

def get_collection():
    """Retrieve or create the singleton chroma collection 'jarvis_memory'."""
    global _chroma_collection
    if _chroma_collection is None:
        try:
            import chromadb
            from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
            client = chromadb.PersistentClient(path=settings.CHROMA_PATH)
            _chroma_collection = client.get_or_create_collection(
                "jarvis_memory",
                embedding_function=DefaultEmbeddingFunction()
            )
        except Exception as e:
            logger.warning(f"ChromaDB initialization failed: {e}")
            _chroma_collection = None
    return _chroma_collection

def store_memory(task_id: str, command: str, summary: str):
    """Upsert memory to ChromaDB."""
    col = get_collection()
    if col is None:
        return
    try:
        col.upsert(
            ids=[str(task_id)],
            documents=[f"COMMAND: {command}\nSUMMARY: {summary}"],
            metadatas=[{"task_id": str(task_id), "timestamp": datetime.now().isoformat()}]
        )
    except Exception as e:
        logger.warning(f"ChromaDB store_memory failed: {e}")

def recall_similar(query: str, n: int = 3) -> List[str]:
    """Query ChromaDB for similar past task strings."""
    col = get_collection()
    if col is None:
        return []
    try:
        results = col.query(
            query_texts=[query],
            n_results=n
        )
        docs = results.get("documents", [])
        if docs:
            return docs[0]
        return []
    except Exception as e:
        logger.warning(f"ChromaDB recall_similar failed: {e}")
        return []
