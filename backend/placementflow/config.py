"""PlacementFlow configuration management.

Loads environment variables and provides typed settings for the entire application.
All paths, API keys, and runtime constants live here.
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from functools import lru_cache

from dotenv import load_dotenv

# Load .env from project root
_ENV_PATH = Path(__file__).resolve().parent.parent.parent / "config" / ".env"
if _ENV_PATH.exists():
    load_dotenv(_ENV_PATH)
else:
    load_dotenv()  # Try default locations


@dataclass
class Settings:
    """Application settings loaded from environment."""

    # --- Paths ---
    BASE_DIR: Path = field(default_factory=lambda: Path(__file__).resolve().parent.parent)
    DATA_DIR: Path = field(default_factory=Path)   # placeholder, computed in __post_init__
    RESUME_DIR: Path = field(default_factory=Path)  # placeholder, computed in __post_init__
    DB_PATH: Path = field(default_factory=Path)     # placeholder, computed in __post_init__

    # --- LLM ---
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_URL: str = "https://api.groq.com/openai/v1/chat/completions"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"
    LLM_PROVIDER: str = "groq"  # groq | gemini | ollama
    LLM_FALLBACK_CHAIN: list[str] = field(default_factory=lambda: ["groq", "gemini", "ollama"])
    LLM_STRATEGY: str = "balance"  # primary | balance — balance distributes calls across providers
    LLM_MAX_RETRIES: int = 3
    LLM_TIMEOUT: int = 120
    LLM_RATE_LIMIT_RPM: int = 30  # Groq has higher limits

    # --- Server ---
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: list[str] = field(default_factory=lambda: [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ])
    DEBUG: bool = True

    # --- Orchestrator ---
    MAX_LOOP_ITERATIONS: int = 100
    LOOP_COOLDOWN_SECONDS: int = 5
    AGENT_TIMEOUT_SECONDS: int = 300

    # --- Job Search ---
    DEFAULT_RESULTS_PER_SEARCH: int = 25
    JOB_CACHE_TTL_HOURS: int = 24

    def __post_init__(self):
        """Resolve paths and load env vars after init."""
        # Paths — always compute real values (placeholders are overwritten)
        if self.DATA_DIR == Path():
            self.DATA_DIR = self.BASE_DIR / "data"
        if self.RESUME_DIR == Path():
            self.RESUME_DIR = self.DATA_DIR / "resumes"
        if self.DB_PATH == Path():
            self.DB_PATH = self.DATA_DIR / "placementflow.db"

        # Create directories
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.RESUME_DIR.mkdir(parents=True, exist_ok=True)

        # Load from env
        self.GROQ_API_KEY = os.getenv("GROQ_API_KEY", self.GROQ_API_KEY)
        self.GROQ_MODEL = os.getenv("GROQ_MODEL", self.GROQ_MODEL)
        self.GROQ_URL = os.getenv("GROQ_URL", self.GROQ_URL)
        self.GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", self.GEMINI_API_KEY)
        self.GEMINI_MODEL = os.getenv("GEMINI_MODEL", self.GEMINI_MODEL)
        self.OLLAMA_URL = os.getenv("OLLAMA_URL", self.OLLAMA_URL)
        self.OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", self.OLLAMA_MODEL)
        self.LLM_PROVIDER = os.getenv("LLM_PROVIDER", self.LLM_PROVIDER)
        self.LLM_STRATEGY = os.getenv("LLM_STRATEGY", self.LLM_STRATEGY)
        self.HOST = os.getenv("HOST", self.HOST)
        self.PORT = int(os.getenv("PORT", str(self.PORT)))
        self.DEBUG = os.getenv("DEBUG", str(self.DEBUG)).lower() in ("true", "1", "yes")

        cors = os.getenv("CORS_ORIGINS", "")
        if cors:
            self.CORS_ORIGINS = [o.strip() for o in cors.split(",") if o.strip()]


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings singleton."""
    return Settings()
