import pytest

from nlq.database import initialize_database
from nlq.gemini import GeminiQueryError, GeminiSQL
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


def test_gemini_generated_sql_is_validated_and_executed(tmp_path):
    database_path = initialize_database(tmp_path / "students.db")
    result = QueryService(
        database_path,
        gemini_api_key="test-key",
        gemini_generator=lambda question, **kwargs: GeminiSQL(
            True,
            "SELECT COUNT(*) AS student_count FROM student_performance",
            "Count all students.",
        ),
    ).run("Tell me the class size in a different way")

    assert result.source == "gemini"
    assert result.rows[0]["student_count"] == 50
    assert result.explanation == "Count all students."


def test_gemini_failure_uses_supported_offline_fallback(tmp_path):
    database_path = initialize_database(tmp_path / "students.db")

    def fail_generation(question, **kwargs):
        raise GeminiQueryError("Gemini API request failed.")

    result = QueryService(
        database_path,
        gemini_api_key="test-key",
        gemini_generator=fail_generation,
    ).run("What is the max marks?")

    assert result.source == "offline"
    assert result.rows[0]["maximum_marks"] == 100.0
    assert result.warning and "Gemini API request failed" in result.warning


def test_unsafe_gemini_sql_uses_supported_offline_fallback(tmp_path):
    database_path = initialize_database(tmp_path / "students.db")
    result = QueryService(
        database_path,
        gemini_api_key="test-key",
        gemini_generator=lambda question, **kwargs: GeminiSQL(
            True,
            "DELETE FROM student_performance",
            "Delete records.",
        ),
    ).run("What is the max marks?")

    assert result.source == "offline"
    assert result.rows[0]["maximum_marks"] == 100.0
    assert result.warning and "did not pass safety validation" in result.warning
