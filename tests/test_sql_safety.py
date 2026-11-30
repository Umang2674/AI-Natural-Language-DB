import pytest
from nlq.sql_safety import SQLValidationError, validate_sql


def test_valid_select():
    sql = validate_sql("SELECT student_id, total_score FROM student_performance")
    assert "LIMIT 500" in sql.upper()


@pytest.mark.parametrize("query", [
    "INSERT INTO student_performance(student_id) VALUES (1)",
    "UPDATE student_performance SET grade='A'",
    "DELETE FROM student_performance",
    "DROP TABLE student_performance",
    "SELECT * FROM student_performance; DROP TABLE student_performance",
    "SELECT * FROM customers",
    "SELECT * FROM sqlite_master",
])
def test_invalid_queries(query):
    with pytest.raises(SQLValidationError):
        validate_sql(query)
