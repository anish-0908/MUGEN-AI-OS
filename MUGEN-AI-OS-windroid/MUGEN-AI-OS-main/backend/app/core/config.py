import os
from pathlib import Path
from typing import List, Dict

# Pure-python .env loader to guarantee loading config files from backend directory
BASE_DIR: Path = Path(__file__).parent.parent.parent
env_path = BASE_DIR / ".env"
if env_path.exists():
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            try:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip()
                # Remove quotes if present
                if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                    v = v[1:-1]
                if k and k not in os.environ:
                    os.environ[k] = v
            except Exception:
                pass

MODEL_REPLACEMENTS: Dict[str, str] = {
    "llama-3.3-70b-versatile": "openai/gpt-oss-120b",
    "llama-3.1-8b-instant": "openai/gpt-oss-20b",
    "qwen/qwen3-32b": "openai/gpt-oss-120b",
    "meta-llama/llama-4-scout-17b-16e-instruct": "qwen/qwen3.6-27b",
}

def _model_env(name: str, default: str) -> str:
    configured = os.getenv(name, default)
    return MODEL_REPLACEMENTS.get(configured, configured)

class Settings:
    # API Keys Configuration
    # We read AI_API_KEYS first, falling back to GROQ_API_KEY
    AI_API_KEYS_RAW: str = os.getenv("AI_API_KEYS", os.getenv("GROQ_API_KEY", ""))
    
    @property
    def AI_API_KEYS(self) -> List[str]:
        if not self.AI_API_KEYS_RAW or self.AI_API_KEYS_RAW == "your_groq_key_here":
            return []
        return [k.strip() for k in self.AI_API_KEYS_RAW.split(",") if k.strip()]

    ORCHESTRATOR_MODEL: str = _model_env("ORCHESTRATOR_MODEL", "openai/gpt-oss-120b")
    ORCHESTRATOR_MODEL_FALLBACK: str = _model_env("ORCHESTRATOR_MODEL_FALLBACK", "openai/gpt-oss-120b")
    CODE_MODEL: str = _model_env("CODE_MODEL", "qwen/qwen-2.5-coder-32b")
    CODE_MODEL_FALLBACK: str = _model_env("CODE_MODEL_FALLBACK", "openai/gpt-oss-120b")
    CONTENT_MODEL: str = _model_env("CONTENT_MODEL", "openai/gpt-oss-120b")
    CONTENT_MODEL_FALLBACK: str = _model_env("CONTENT_MODEL_FALLBACK", "openai/gpt-oss-120b")
    FAST_MODEL: str = _model_env("FAST_MODEL", "openai/gpt-oss-20b")
    FAST_MODEL_FALLBACK: str = _model_env("FAST_MODEL_FALLBACK", "openai/gpt-oss-20b")
    VISION_MODEL: str = _model_env("VISION_MODEL", "qwen/qwen3.6-27b")
    VISION_MODEL_FALLBACK: str = _model_env("VISION_MODEL_FALLBACK", "qwen/qwen3.6-27b")
    # These can point to separate fine-tuned/stronger vision-capable models. They
    # default to VISION_MODEL, so a single-model setup continues to work.
    BROWSER_GUI_MODEL: str = _model_env("BROWSER_GUI_MODEL", VISION_MODEL)
    INSTALLER_GUI_MODEL: str = _model_env("INSTALLER_GUI_MODEL", VISION_MODEL)
    PACKET_TRACER_GUI_MODEL: str = _model_env("PACKET_TRACER_GUI_MODEL", VISION_MODEL)
    GUI_RECOVERY_MODEL: str = _model_env("GUI_RECOVERY_MODEL", VISION_MODEL)
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
    SCREENSHOT_INTERVAL: float = float(os.getenv("SCREENSHOT_INTERVAL", "1.0"))
    APPROVAL_REQUIRED: bool = os.getenv("APPROVAL_REQUIRED", "True").lower() == "true"
    VOICE_DURATION: int = int(os.getenv("VOICE_DURATION", "5"))
    WHISPER_MODEL_SIZE: str = os.getenv("WHISPER_MODEL_SIZE", "base")

    # Paths
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
    WORKSPACE_DIR: Path = Path(os.getenv("WORKSPACE_DIR", str(BASE_DIR / "workspace")))
    
    @property
    def DB_PATH(self) -> Path:
        return self.DATA_DIR / "jarvis.db"
        
    @property
    def CHROMA_PATH(self) -> str:
        return str(self.DATA_DIR / "chroma")
        
    @property
    def LOG_PATH(self) -> Path:
        return self.DATA_DIR / "jarvis.log"

    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8001"))
    
    CORS_ORIGINS: List[str] = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "*").split(",") if origin.strip()]

    HIGH_RISK_PATTERNS: List[str] = [
        "delete","remove","rm ","rmdir","shutil.rmtree",
        "send","smtp","email","git push","deploy","publish",
        "format","wipe","overwrite","purchase","payment",
        "password","credential","token","secret",
    ]

    AGENT_COLORS: Dict[str, str] = {
        "orchestrator":   "#8b5cf6",
        "pc_controller":  "#14b8a6",
        "code_agent":     "#f59e0b",
        "research_agent": "#3b82f6",
        "file_agent":     "#22c55e",
        "verifier":       "#9ca3af",
        "system":         "#c8820a",
    }

    def ensure_dirs(self):
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

settings = Settings()
settings.ensure_dirs()
