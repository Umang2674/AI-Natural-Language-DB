import sqlite3
import tempfile
from pathlib import Path
from contextlib import closing
from nlq.database import initialize_database
from nlq.analytics import get_dashboard_metrics, load_dashboard_frame


def test_database_has_exactly_50_records_and_schema():
    with tempfile.TemporaryDirectory() as directory:
        path = initialize_database(Path(directory) / "test.db")
        with closing(sqlite3.connect(path)) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM student_performance"
            ).fetchone()[0]
            columns = {
                row[1]: row[2]
                for row in connection.execute("PRAGMA table_info(student_performance)")
            }
        assert count == 50
        assert set(columns) == {
            "student_id", "weekly_self_study_hours", "attendance_percentage",
            "class_participation", "total_score", "grade",
        }


def test_reset_works_after_dashboard_reads_and_regenerates_same_data():
    with tempfile.TemporaryDirectory() as directory:
        path = initialize_database(Path(directory) / "test.db")
        original_metrics = get_dashboard_metrics(path)
        original_frame = load_dashboard_frame(path)

        initialize_database(path, reset=True)

        with closing(sqlite3.connect(path)) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM student_performance"
            ).fetchone()[0]
            regenerated_frame = connection.execute(
                "SELECT * FROM student_performance ORDER BY student_id"
            ).fetchall()
        assert count == 50
        assert get_dashboard_metrics(path) == original_metrics
        assert [tuple(row) for row in regenerated_frame] == list(
            original_frame.itertuples(index=False, name=None)
        )
