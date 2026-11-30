from types import SimpleNamespace

import pytest

from nlq import gemini


def test_generates_structured_sql_with_stateless_interaction(monkeypatch):
    calls = {}

    class FakeInteractions:
        def create(self, **kwargs):
            calls["request"] = kwargs
            return SimpleNamespace(
                output_text=(
                    '{"supported": true, "sql": "SELECT COUNT(*) FROM student_performance", '
                    '"explanation": "Count students."}'
                )
            )

    class FakeClient:
        def __init__(self, *, api_key):
            calls["api_key"] = api_key
            self.interactions = FakeInteractions()

    monkeypatch.setattr(gemini.genai, "Client", FakeClient)
    result = gemini.generate_gemini_sql(
        "How many students are in this class?",
        api_key="test-key",
        model="gemini-3.8-flash",
    )

    assert calls["api_key"] == "test-key"
    assert calls["request"]["model"] == "gemini-3.8-flash"
    assert calls["request"]["store"] is False
    assert "student_performance" in calls["request"]["input"]
    assert "How many students are in this class?" in calls["request"]["input"]
    assert result.supported
    assert result.sql == "SELECT COUNT(*) FROM student_performance"


def test_api_diagnostic_redacts_api_key(monkeypatch):
    class FakeInteractions:
        def create(self, **kwargs):
            raise gemini.genai_errors.ClientError(
                400,
                {"message": "Invalid key: sensitive-test-key"},
            )

    class FakeClient:
        def __init__(self, *, api_key):
            self.interactions = FakeInteractions()

    monkeypatch.setattr(gemini.genai, "Client", FakeClient)

    with pytest.raises(gemini.GeminiQueryError) as error:
        gemini.generate_gemini_sql(
            "How many students?",
            api_key="sensitive-test-key",
            model="gemini-3.8-flash",
        )

    assert "sensitive-test-key" not in str(error.value)
    assert "[redacted]" in str(error.value)
