import os
from pathlib import Path

ENV_PATH = Path(__file__).parent / ".env"
if ENV_PATH.exists():
    with open(ENV_PATH, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value

AI_API_KEYS_RAW    = os.getenv("AI_API_KEYS", os.getenv("GROQ_API_KEY", ""))
AI_API_KEYS        = [key.strip() for key in AI_API_KEYS_RAW.split(",") if key.strip()]
GROQ_API_KEY       = AI_API_KEYS[0] if AI_API_KEYS else ""

ORCHESTRATOR_MODEL = os.getenv("ORCHESTRATOR_MODEL", "openai/gpt-oss-20b")
CODE_MODEL         = os.getenv("CODE_MODEL", "openai/gpt-oss-120b")
CODE_MODEL_FALLBACK = os.getenv("CODE_MODEL_FALLBACK", "openai/gpt-oss-120b")
CONTENT_MODEL      = os.getenv("CONTENT_MODEL", "openai/gpt-oss-120b")
CONTENT_MODEL_FALLBACK = os.getenv("CONTENT_MODEL_FALLBACK", "openai/gpt-oss-120b")
FAST_MODEL         = os.getenv("FAST_MODEL", "openai/gpt-oss-20b")
VISION_MODEL       = os.getenv("VISION_MODEL", "qwen/qwen3.6-27b")
VISION_MODEL_FALLBACK = os.getenv("VISION_MODEL_FALLBACK", "meta-llama/llama-4-scout-17b-16e-instruct")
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
