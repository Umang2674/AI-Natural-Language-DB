"""Initialize and optionally reset the synthetic student database."""

from pathlib import Path
from nlq.database import initialize_database

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "database" / "student_performance.db"


def main() -> None:
    path = initialize_database(DATABASE_PATH)
    print(f"Database initialized: {path}")


if __name__ == "__main__":
    main()
