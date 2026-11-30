"""Generate, validate, and execute student-data questions."""

from dataclasses import dataclass
import sqlite3
from pathlib import Path
from typing import Any, Callable

from nlq.fallback import generate_fallback_query
from nlq.gemini import GeminiQueryError, GeminiSQL, generate_gemini_sql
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
    warning: str | None = None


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
    """Generate and safely execute read-only SQL against the database."""

    def __init__(
        self,
        db_path: str | Path,
        *,
        row_limit: int = MAX_ROWS,
        gemini_api_key: str = "",
        gemini_model: str = "gemini-3.8-flash",
        gemini_generator: Callable[..., GeminiSQL] | None = None,
    ):
        self.db_path = Path(db_path).expanduser().resolve()
        self.row_limit = row_limit
        self.gemini_api_key = gemini_api_key.strip()
        self.gemini_model = gemini_model
        self.gemini_generator = gemini_generator or generate_gemini_sql

    def run(self, question: str) -> QueryResult:
        question = question.strip()
        if not question:
            raise ValueError("Please enter a question.")

        fallback = generate_fallback_query(question)
        warning = None
        source = "offline"
        if self.gemini_api_key:
            try:
                generated = self.gemini_generator(
                    question,
                    api_key=self.gemini_api_key,
                    model=self.gemini_model,
                )
            except GeminiQueryError as error:
                if fallback is None:
                    raise ValueError(
                        f"{error} Offline mode supports student counts, grades, "
                        "marks, attendance, study hours, participation, and top students."
                    ) from error
                warning = f"{error} Used the matching offline query instead."
                sql = fallback.sql
                explanation = fallback.explanation
            else:
                if generated.supported and generated.sql:
                    sql = generated.sql
                    explanation = generated.explanation or "Gemini-generated query."
                    source = "gemini"
                elif fallback is not None:
                    sql = fallback.sql
                    explanation = fallback.explanation
                    warning = (
                        "Gemini could not map this question to the database schema. "
                        "Used the matching offline query instead."
                    )
                else:
                    detail = generated.explanation or (
                        "Try asking about student data such as scores, attendance, or grades."
                    )
                    raise ValueError(f"Gemini could not answer this question. {detail}")
        elif fallback is not None:
            sql = fallback.sql
            explanation = fallback.explanation
        else:
            raise ValueError(
                "I couldn't match that question to a supported offline pattern. "
                "Configure GEMINI_API_KEY for Gemini-generated queries, or try "
                "student counts, grades, marks, attendance, study hours, "
                "participation, or top students."
            )

        try:
            safe_sql = validate_sql(
                sql,
                db_path=self.db_path,
                max_rows=self.row_limit,
            )
        except SQLValidationError as error:
            if source != "gemini" or fallback is None:
                raise
            warning = (
                f"Gemini's generated SQL did not pass safety validation ({error}). "
                "Used the matching offline query instead."
            )
            source = "offline"
            explanation = fallback.explanation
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
            explanation=explanation,
            source=source,
            truncated=truncated,
            warning=warning,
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
