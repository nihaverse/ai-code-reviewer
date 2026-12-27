import json

from app.enricher import enrich_findings, parse_response
from app.schemas import Finding


class FakeLLM:
    """Stands in for Gemini: returns a fixed reply and counts calls."""

    def __init__(self, reply: str):
        self.reply = reply
        self.calls = 0

    def generate(self, prompt: str) -> str:
        self.calls += 1
        return self.reply


def verdict(id, is_real=True, confidence=0.9):
    return {
        "id": id,
        "is_real": is_real,
        "confidence": confidence,
        "explanation": "because",
        "fix": "do this",
    }


def make(line=1, category="bug", severity="medium", rule_id="B904"):
    return Finding(
        file="a.py",
        line=line,
        category=category,
        severity=severity,
        rule_id=rule_id,
        message="m",
        source="ruff",
    )


def test_parse_strips_markdown_fences():
    reply = "```json\n" + json.dumps([verdict(0)]) + "\n```"
    assert 0 in parse_response(reply)


def test_parse_invalid_json_returns_empty():
    assert parse_response("sorry, I cannot help") == {}


def test_parse_skips_invalid_items():
    reply = json.dumps([verdict(0, confidence=5), verdict(1)])
    assert list(parse_response(reply)) == [1]


def test_confident_false_positive_is_marked_not_deleted(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    llm = FakeLLM(json.dumps([verdict(0, is_real=False, confidence=0.9)]))
    result = enrich_findings(tmp_path, [make()], llm)
    assert len(result) == 1
    assert result[0].likely_false_positive is True
    assert result[0].explanation == "because"


def test_unsure_false_positive_is_not_marked(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    llm = FakeLLM(json.dumps([verdict(0, is_real=False, confidence=0.5)]))
    result = enrich_findings(tmp_path, [make()], llm)
    assert result[0].likely_false_positive is False


def test_style_findings_skip_the_llm(tmp_path):
    llm = FakeLLM("[]")
    result = enrich_findings(tmp_path, [make(category="style", severity="low")], llm)
    assert llm.calls == 0
    assert result[0].explanation is None


def test_low_severity_cap_per_rule(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n" * 10)
    findings = [
        make(line=i + 1, severity="low", rule_id="F401") for i in range(7)
    ]
    llm = FakeLLM(json.dumps([verdict(i) for i in range(5)]))
    result = enrich_findings(tmp_path, findings, llm)
    assert len(result) == 7
    assert sum(f.explanation is not None for f in result) == 5
    assert llm.calls == 1


def test_llm_failure_returns_findings_unchanged(tmp_path):
    class BrokenLLM:
        def generate(self, prompt):
            raise RuntimeError("503")

    result = enrich_findings(tmp_path, [make()], BrokenLLM())
    assert len(result) == 1
    assert result[0].explanation is None
