import os
from pathlib import Path

GROQ_API_KEY       = os.getenv("GROQ_API_KEY", "your_api_key_here")

ORCHESTRATOR_MODEL = "llama-3.3-70b-versatile"
CODE_MODEL         = "llama-3.3-70b-versatile"
FAST_MODEL         = "llama-3.1-8b-instant"
VISION_MODEL       = "meta-llama/llama-4-scout-17b-16e-instruct"
GROQ_CHAT_URL      = "https://api.groq.com/openai/v1/chat/completions"

MAX_RETRIES         = 3
SCREENSHOT_INTERVAL = 1.0
APPROVAL_REQUIRED   = True
VOICE_DURATION      = 5
WHISPER_MODEL_SIZE  = "base"

BASE_DIR      = Path(__file__).parent.parent
DATA_DIR      = BASE_DIR / "data"
WORKSPACE_DIR = BASE_DIR / "workspace"
DB_PATH       = DATA_DIR / "jarvis.db"
CHROMA_PATH   = str(DATA_DIR / "chroma")
LOG_PATH      = DATA_DIR / "jarvis.log"

DATA_DIR.mkdir(parents=True, exist_ok=True)
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

HOST = "127.0.0.1"
PORT = 8001

HIGH_RISK_PATTERNS = [
    "delete","remove","rm ","rmdir","shutil.rmtree",
    "send","smtp","email","git push","deploy","publish",
    "format","wipe","overwrite","purchase","payment",
    "password","credential","token","secret",
]

AGENT_COLORS = {
    "orchestrator":   "#8b5cf6",
    "pc_controller":  "#14b8a6",
    "code_agent":     "#f59e0b",
    "research_agent": "#3b82f6",
    "file_agent":     "#22c55e",
    "verifier":       "#9ca3af",
    "system":         "#c8820a",
}
