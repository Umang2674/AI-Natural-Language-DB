"""Validate and execute supported offline student-data questions."""

from dataclasses import dataclass
import sqlite3
from pathlib import Path
from typing import Any

from nlq.fallback import generate_fallback_query
from nlq.sql_safety import MAX_ROWS, SQLValidationError, validate_sql


@dataclass
class QueryResult:
    question: str
    sql: str
    rows: list[dict[str, Any]]
    columns: list[str]
    explanation: str
    source: str
    truncated: bool = False


def _readonly_authorizer(action, arg1, arg2, database, trigger):
    allowed = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        getattr(sqlite3, "SQLITE_RECURSIVE", -1),
    }
    if action in allowed:
        if action == sqlite3.SQLITE_READ and arg1 not in {
            "student_performance", "student_id", "weekly_self_study_hours",
            "attendance_percentage", "class_participation", "total_score", "grade",
        }:
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_FUNCTION and (arg2 or arg1 or "").lower() in {
            "load_extension", "readfile", "writefile"
        }:
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


class QueryService:
    """Generate, validate, and execute read-only SQL against the database."""

    def __init__(self, db_path: str | Path, *, row_limit: int = MAX_ROWS):
        self.db_path = Path(db_path).expanduser().resolve()
        self.row_limit = row_limit

    def run(self, question: str) -> QueryResult:
        question = question.strip()
        if not question:
            raise ValueError("Please enter a question.")

        fallback = generate_fallback_query(question)
        if fallback is None:
            raise ValueError(
                "I couldn't match that question to a supported offline pattern. "
                "Try asking about student counts, grades, marks, attendance, "
                "study hours, participation, or top students."
            )

        safe_sql = validate_sql(
            fallback.sql,
            db_path=self.db_path,
            max_rows=self.row_limit,
        )
        rows, columns, truncated = self._execute(safe_sql)
        return QueryResult(
            question=question,
            sql=safe_sql,
            rows=rows,
            columns=columns,
            explanation=fallback.explanation,
            source="offline",
            truncated=truncated,
        )

    def _execute(self, sql: str) -> tuple[list[dict[str, Any]], list[str], bool]:
        if not self.db_path.exists():
            raise FileNotFoundError(f"Database not found: {self.db_path}. Initialize it first.")
        uri = self.db_path.as_uri() + "?mode=ro"
        connection = sqlite3.connect(uri, uri=True)
        connection.row_factory = sqlite3.Row
        connection.set_authorizer(_readonly_authorizer)
        try:
            cursor = connection.execute(sql)
            rows = cursor.fetchmany(self.row_limit + 1)
            truncated = len(rows) > self.row_limit
            rows = rows[: self.row_limit]
            columns = [description[0] for description in (cursor.description or [])]
            return [dict(row) for row in rows], columns, truncated
        except sqlite3.Error as error:
            raise SQLValidationError(f"The query could not be executed: {error}") from error
        finally:
            connection.close()
