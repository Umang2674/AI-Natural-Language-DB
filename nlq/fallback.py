"""Rule-based offline natural-language query patterns."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class FallbackQuery:
    sql: str
    explanation: str


_NUMBER = r"(\d+(?:\.\d+)?)"
_OPERATORS = {
    "<": ("below", "under", "less than", "lower than", "<"),
    ">": ("above", "over", "greater than", "more than", "higher than", ">"),
    "<=": ("at most", "no more than", "<="),
    ">=": ("at least", "no less than", ">="),
}


def _find_threshold(text: str, metric_pattern: str) -> tuple[str, float] | None:
    operators = {
        operator: "|".join(
            (rf"\b{re.escape(term)}\b" if term[0].isalpha() else re.escape(term))
            for term in sorted(terms, key=len, reverse=True)
        )
        for operator, terms in _OPERATORS.items()
    }
    for operator, alternatives in operators.items():
        patterns = (
            rf"\b(?:{metric_pattern})\b.{{0,40}}?(?:{alternatives})\s*{_NUMBER}",
            rf"(?:{alternatives})\s*{_NUMBER}.{{0,40}}?\b(?:{metric_pattern})\b",
        )
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return operator, float(match.group(1))
    return None


def generate_fallback_query(question: str) -> FallbackQuery | None:
    """Map common student-performance questions to fixed safe SQL patterns."""
    text = re.sub(r"\s+", " ", question.strip().lower())
    if not text:
        return None

    number_of_students = bool(re.search(r"\b(?:how many|count|number of)\b", text))
    asks_for_student = any(
        phrase in text for phrase in ("which student", "who got", "student with", "student id")
    )
    grade_match = re.search(r"\bgrade\s*([abcdf])\b", text)
    score_metric = r"(?:(?:total|academic)\s+)?(?:scor(?:e|es|ed|ing)|marks?)"
    attendance_threshold = _find_threshold(text, r"(?:attendance|attend)")
    score_threshold = _find_threshold(text, score_metric)
    study_threshold = _find_threshold(
        text, r"(?:weekly\s+self.study\s+hours?|study(?:ing)?(?:\s+hours?)?)"
    )
    participation_threshold = _find_threshold(text, r"(?:class\s+)?participation")

    if any(phrase in text for phrase in (
        "show all", "list all", "all students", "show everyone", "list students",
    )):
        return FallbackQuery("SELECT * FROM student_performance", "All synthetic student records.")

    student_id = re.search(r"\bstudent(?:\s+id)?\s*#?\s*(\d+)\b", text)
    if student_id and any(word in text for word in ("student", "record", "details")):
        return FallbackQuery(
            f"SELECT * FROM student_performance WHERE student_id = {int(student_id.group(1))}",
            f"Student record for ID {student_id.group(1)}.",
        )

    if number_of_students and grade_match:
        grade = grade_match.group(1).upper()
        return FallbackQuery(
            f"SELECT COUNT(*) AS student_count FROM student_performance WHERE grade = '{grade}'",
            f"Number of students with grade {grade}.",
        )
    if number_of_students and any(word in text for word in ("student", "class", "record")):
        if "grade" in text or "each grade" in text or "by grade" in text:
            return FallbackQuery(
                "SELECT grade, COUNT(*) AS student_count FROM student_performance "
                "GROUP BY grade ORDER BY grade",
                "Student counts grouped by grade.",
            )
        return FallbackQuery(
            "SELECT COUNT(*) AS student_count FROM student_performance",
            "Total number of students.",
        )
    if any(phrase in text for phrase in ("grade distribution", "count by grade", "students by grade")):
        return FallbackQuery(
            "SELECT grade, COUNT(*) AS student_count FROM student_performance "
            "GROUP BY grade ORDER BY grade",
            "Student counts grouped by grade.",
        )

    if any(word in text for word in ("average", "avg", "mean")):
        if "attendance" in text:
            return FallbackQuery(
                "SELECT ROUND(AVG(attendance_percentage), 2) AS average_attendance "
                "FROM student_performance",
                "Average attendance percentage.",
            )
        if "participation" in text:
            return FallbackQuery(
                "SELECT ROUND(AVG(class_participation), 2) AS average_participation "
                "FROM student_performance",
                "Average class participation score.",
            )
        if re.search(r"\bgrade\b", text) and re.search(r"\b(?:score|marks?)\b", text):
            return FallbackQuery(
                "SELECT grade, ROUND(AVG(total_score), 2) AS average_score "
                "FROM student_performance GROUP BY grade ORDER BY grade",
                "Average score for each grade.",
            )
        if re.search(r"\b(?:score|marks?)\b", text):
            return FallbackQuery(
                "SELECT ROUND(AVG(total_score), 2) AS average_total_score "
                "FROM student_performance",
                "Average total academic score.",
            )

    if "attendance" in text and any(phrase in text for phrase in (
        "high attendance", "good attendance", "attendance and score", "relationship",
    )):
        if "low score" in text or "low marks" in text:
            return FallbackQuery(
                "SELECT * FROM student_performance "
                "WHERE attendance_percentage >= 80 AND total_score < 60 "
                "ORDER BY attendance_percentage DESC",
                "Students with high attendance (at least 80%) and low scores (below 60).",
            )
    if any(phrase in text for phrase in (
        "relationship between", "correlation between", "relationship of",
    )) and "attendance" in text and re.search(r"\b(?:score|marks?)\b", text):
        return FallbackQuery(
            "SELECT student_id, attendance_percentage, total_score "
            "FROM student_performance ORDER BY attendance_percentage",
            "Attendance and total scores for each student, ordered by attendance.",
        )

    if attendance_threshold:
        operator, value = attendance_threshold
        return FallbackQuery(
            f"SELECT * FROM student_performance WHERE attendance_percentage {operator} {value}",
            f"Students with attendance {operator} {value}%.",
        )
    if score_threshold:
        operator, value = score_threshold
        return FallbackQuery(
            f"SELECT * FROM student_performance WHERE total_score {operator} {value}",
            f"Students with scores {operator} {value}.",
        )
    if study_threshold:
        operator, value = study_threshold
        return FallbackQuery(
            f"SELECT * FROM student_performance WHERE weekly_self_study_hours {operator} {value}",
            f"Students with weekly study hours {operator} {value}.",
        )
    if participation_threshold:
        operator, value = participation_threshold
        return FallbackQuery(
            f"SELECT * FROM student_performance WHERE class_participation {operator} {value}",
            f"Students with class participation {operator} {value}.",
        )

    if re.search(r"\b(?:max(?:imum)?|highest)\b", text) and re.search(r"\b(?:marks?|scores?)\b", text):
        if asks_for_student:
            return FallbackQuery(
                "SELECT * FROM student_performance ORDER BY total_score DESC LIMIT 1",
                "Student with the highest total score.",
            )
        return FallbackQuery(
            "SELECT MAX(total_score) AS maximum_marks FROM student_performance",
            "Highest total marks in the dataset.",
        )
    if re.search(r"\b(?:min(?:imum)?|lowest)\b", text) and re.search(r"\b(?:marks?|scores?)\b", text):
        if asks_for_student:
            return FallbackQuery(
                "SELECT * FROM student_performance ORDER BY total_score ASC LIMIT 1",
                "Student with the lowest total score.",
            )
        return FallbackQuery(
            "SELECT MIN(total_score) AS minimum_marks FROM student_performance",
            "Lowest total marks in the dataset.",
        )

    top_n = re.search(r"\btop\s+(\d+)\b", text)
    if top_n:
        limit = min(int(top_n.group(1)), 50)
        return FallbackQuery(
            f"SELECT * FROM student_performance ORDER BY total_score DESC LIMIT {limit}",
            f"Top {limit} students by total score.",
        )

    if grade_match and any(word in text for word in ("student", "show", "list")):
        grade = grade_match.group(1).upper()
        return FallbackQuery(
            f"SELECT * FROM student_performance WHERE grade = '{grade}' ORDER BY total_score DESC",
            f"Students with grade {grade}.",
        )
    return None
