"""Local application configuration."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "database" / "student_performance.db"


def get_database_path() -> Path:
    """Return the local student database path."""
    return DATABASE_PATH
