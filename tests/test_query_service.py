import pytest

from nlq.database import initialize_database
from nlq.query_service import QueryService


def test_max_marks_question_runs_offline(tmp_path):
    database_path = initialize_database(tmp_path / "students.db")
    result = QueryService(database_path).run("What is the max marks?")

    assert result.source == "offline"
    assert result.columns == ["maximum_marks"]
    assert result.rows[0]["maximum_marks"] == 100.0


def test_supported_student_question_runs_offline(tmp_path):
    database_path = initialize_database(tmp_path / "students.db")
    result = QueryService(database_path).run("How many students got grade A?")

    assert result.source == "offline"
    assert result.columns == ["student_count"]
    assert result.rows[0]["student_count"] >= 0


def test_unsupported_question_explains_offline_limits(tmp_path):
    database_path = initialize_database(tmp_path / "students.db")
    with pytest.raises(ValueError, match="supported offline pattern"):
        QueryService(database_path).run("Tell me a story about my class")
