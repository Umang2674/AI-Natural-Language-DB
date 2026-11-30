"""SQLGlot-based validation for generated SELECT statements."""

from __future__ import annotations

import re
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

MAX_ROWS = 500
ALLOWED_TABLES = {"student_performance"}
ALLOWED_COLUMNS = {
    "student_id", "weekly_self_study_hours", "attendance_percentage",
    "class_participation", "total_score", "grade",
}


class SQLValidationError(ValueError):
    """Raised when SQL is unsafe or unsupported."""


def validate_sql(query: str, *, db_path=None, max_rows: int = MAX_ROWS) -> str:
    if not isinstance(query, str) or not query.strip():
        raise SQLValidationError("Please enter a SQL query.")
    if len(query) > 20_000:
        raise SQLValidationError("The SQL query is too long.")
    if "--" in query or "/*" in query or "*/" in query:
        raise SQLValidationError("SQL comments are not allowed.")

    try:
        statements = sqlglot.parse(query, read="sqlite")
    except ParseError as error:
        raise SQLValidationError("The SQL query could not be parsed.") from error
    statements = [item for item in statements if item is not None]
    if len(statements) != 1:
        raise SQLValidationError("Only one SQL statement is allowed.")
    statement = statements[0]
    if not isinstance(statement, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        raise SQLValidationError("Only read-only SELECT queries are allowed.")
    sql_lower = statement.sql(dialect="sqlite").lower()
    if re.search(r"\b(?:pragma|attach|detach|vacuum|replace|transaction|begin|commit|rollback)\b", sql_lower):
        raise SQLValidationError("Administrative or transaction commands are not allowed.")

    for table in statement.find_all(exp.Table):
        if table.name.lower() not in ALLOWED_TABLES:
            raise SQLValidationError(f"Table '{table.name}' is not available.")
        if table.db or table.catalog:
            raise SQLValidationError("Database-qualified table names are not allowed.")

    for column in statement.find_all(exp.Column):
        name = column.name.lower()
        if name and name not in ALLOWED_COLUMNS and name not in {"month"}:
            raise SQLValidationError(f"Column '{column.name}' is not available.")

    for function in statement.find_all(exp.Func):
        name = function.sql_name().lower()
        if name in {"load_extension", "readfile", "writefile", "eval"}:
            raise SQLValidationError(f"Function '{name}' is not allowed.")

    if max_rows < 1:
        raise SQLValidationError("The row limit must be greater than zero.")
    limit = statement.args.get("limit")
    if limit is None:
        statement = statement.limit(max_rows)
    elif isinstance(limit.expression, exp.Literal) and limit.expression.is_int:
        statement.set("limit", exp.Limit(expression=exp.Literal.number(
            min(int(limit.expression.this), max_rows)
        )))
    else:
        raise SQLValidationError("LIMIT must use a fixed integer.")
    return statement.sql(dialect="sqlite")
