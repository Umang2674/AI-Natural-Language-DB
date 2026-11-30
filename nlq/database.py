"""SQLite database initialization and read/write setup helpers."""

import random
import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS student_performance (
    student_id INTEGER PRIMARY KEY,
    weekly_self_study_hours REAL NOT NULL,
    attendance_percentage REAL NOT NULL,
    class_participation REAL NOT NULL,
    total_score REAL NOT NULL,
    grade TEXT NOT NULL
);
"""


def grade_for(score: float) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def initialize_database(path: str | Path | None = None, *, reset: bool = False) -> Path:
    from nlq.config import get_database_path
    db_path = Path(path) if path is not None else get_database_path()
    db_path = db_path.expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(db_path)
    try:
        connection.execute(SCHEMA_SQL)
        if reset:
            connection.execute("DELETE FROM student_performance")
        count = connection.execute(
            "SELECT COUNT(*) FROM student_performance"
        ).fetchone()[0]
        if count == 0:
            rng = random.Random(2026)
            rows = []
            for student_id in range(1, 51):
                study = round(rng.uniform(1, 40), 1)
                attendance = round(rng.uniform(40, 100), 1)
                participation = round(rng.uniform(1, 10), 1)
                score = round(
                    min(100, max(0,
                        30 + study * 0.65 + attendance * 0.38
                        + participation * 1.8 + rng.uniform(-12, 12)
                    )),
                    2,
                )
                rows.append((
                    student_id, study, attendance, participation,
                    score, grade_for(score),
                ))
            connection.executemany(
                "INSERT INTO student_performance "
                "(student_id, weekly_self_study_hours, attendance_percentage, "
                "class_participation, total_score, grade) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )
        connection.commit()
    finally:
        connection.close()
    return db_path


def get_connection(path: str | Path | None = None) -> sqlite3.Connection:
    from nlq.config import get_database_path
    db_path = Path(path) if path is not None else get_database_path()
    connection = sqlite3.connect(db_path.expanduser().resolve())
    connection.row_factory = sqlite3.Row
    return connection


def get_schema_description(path: str | Path | None = None) -> str:
    return (
        "student_performance("
        "student_id INTEGER PRIMARY KEY, "
        "weekly_self_study_hours REAL, "
        "attendance_percentage REAL, "
        "class_participation REAL, "
        "total_score REAL, "
        "grade TEXT)"
    )
