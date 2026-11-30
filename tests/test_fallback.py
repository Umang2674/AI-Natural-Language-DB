import pytest

from nlq.fallback import generate_fallback_query


def test_show_all():
    result = generate_fallback_query("Show all students")
    assert result and "FROM student_performance" in result.sql


def test_average_score():
    result = generate_fallback_query("What is the average total score?")
    assert result and "AVG(total_score)" in result.sql


def test_top_ten():
    result = generate_fallback_query("Show the top 10 students")
    assert result and "LIMIT 10" in result.sql


def test_max_marks_returns_highest_total_score():
    result = generate_fallback_query("What is the max marks?")
    assert result
    assert "MAX(total_score)" in result.sql
    assert "maximum_marks" in result.sql


def test_student_with_max_marks_returns_student_record():
    result = generate_fallback_query("Which student got the maximum marks?")
    assert result
    assert "ORDER BY total_score DESC LIMIT 1" in result.sql


def test_attendance_filter():
    result = generate_fallback_query("Students with attendance below 75")
    assert result and "attendance_percentage < 75" in result.sql


@pytest.mark.parametrize(
    ("question", "expected_sql"),
    [
        ("Which students scored above 80?", "total_score > 80"),
        ("Show marks under 60", "total_score < 60"),
        ("Show students with attendance >= 90%", "attendance_percentage >= 90"),
        ("Students studying more than 15 hours", "weekly_self_study_hours > 15"),
        ("Students with participation below 5", "class_participation < 5"),
    ],
)
def test_offline_numeric_filters(question, expected_sql):
    result = generate_fallback_query(question)
    assert result and expected_sql in result.sql


def test_average_score_by_grade():
    result = generate_fallback_query("What is the average score for each grade?")
    assert result and "GROUP BY grade" in result.sql


def test_high_attendance_and_low_scores():
    result = generate_fallback_query("Students with high attendance but low scores")
    assert result
    assert "attendance_percentage >= 80" in result.sql
    assert "total_score < 60" in result.sql


def test_unsupported():
    assert generate_fallback_query("What is the weather?") is None
