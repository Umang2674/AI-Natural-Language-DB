"""Local application configuration."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "database" / "student_performance.db"
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"


def get_database_path() -> Path:
    """Return the local student database path."""
    return DATABASE_PATH


def get_gemini_settings() -> tuple[str, str]:
    """Load Gemini credentials and model settings from the environment or .env."""
    load_dotenv(PROJECT_ROOT / ".env")
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    return api_key, model or DEFAULT_GEMINI_MODEL
