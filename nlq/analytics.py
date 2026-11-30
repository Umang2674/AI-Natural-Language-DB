"""Dashboard metrics and chart data helpers."""

from pathlib import Path
import sqlite3
from contextlib import closing


def _read_only_connection(db_path):
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def get_dashboard_metrics(db_path) -> dict[str, int | float]:
    with closing(_read_only_connection(db_path)) as connection:
        return {
            "total_students": connection.execute(
                "SELECT COUNT(*) FROM student_performance"
            ).fetchone()[0],
            "average_score": round(connection.execute(
                "SELECT AVG(total_score) FROM student_performance"
            ).fetchone()[0] or 0, 2),
            "average_attendance": round(connection.execute(
                "SELECT AVG(attendance_percentage) FROM student_performance"
            ).fetchone()[0] or 0, 2),
            "highest_score": round(connection.execute(
                "SELECT MAX(total_score) FROM student_performance"
            ).fetchone()[0] or 0, 2),
        }


def load_dashboard_frame(db_path):
    import pandas as pd
    with closing(_read_only_connection(db_path)) as connection:
        return pd.read_sql_query(
            "SELECT * FROM student_performance ORDER BY student_id",
            connection,
        )
