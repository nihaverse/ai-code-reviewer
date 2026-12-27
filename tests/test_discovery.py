import json

from app.discovery import discover_findings, parse_response
from app.indexer import FunctionInfo
from app.schemas import Finding

SOURCE = "\n".join(
    [
        "def first_n(items, n):",
        "    return items[: n - 1]",
        "",
        "",
        "def other():",
        "    return 1",
    ]
)


class FakeLLM:
    def __init__(self, items):
        self.reply = json.dumps(items)

    def generate(self, prompt: str) -> str:
        return self.reply


def item(line=2, confidence=0.9, severity="high", id=0):
    return {
        "id": id,
        "line": line,
        "category": "bug",
        "severity": severity,
        "issue": "off by one",
        "fix": "use n",
        "confidence": confidence,
    }


def setup(tmp_path):
    (tmp_path / "mod.py").write_text(SOURCE)
    return [
        FunctionInfo(name="first_n", file="mod.py", start=1, end=2),
        FunctionInfo(name="other", file="mod.py", start=5, end=6),
    ]


def test_valid_discovery_becomes_llm_finding_capped_at_medium(tmp_path):
    index = setup(tmp_path)
    found = discover_findings(tmp_path, index, [], FakeLLM([item(severity="high")]))
    assert len(found) == 1
    assert found[0].source == "llm"
    assert found[0].severity == "medium"
    assert found[0].line == 2


def test_line_outside_function_is_discarded(tmp_path):
    index = setup(tmp_path)
    assert discover_findings(tmp_path, index, [], FakeLLM([item(line=6)])) == []


def test_low_confidence_is_discarded(tmp_path):
    index = setup(tmp_path)
    assert discover_findings(tmp_path, index, [], FakeLLM([item(confidence=0.3)])) == []


def test_unknown_function_id_is_discarded(tmp_path):
    index = setup(tmp_path)
    assert discover_findings(tmp_path, index, [], FakeLLM([item(id=9)])) == []


def test_already_reported_line_is_skipped(tmp_path):
    index = setup(tmp_path)
    existing = Finding(
        file="mod.py",
        line=2,
        category="bug",
        severity="low",
        rule_id="X",
        message="m",
        source="ruff",
    )
    assert discover_findings(tmp_path, index, [existing], FakeLLM([item()])) == []


def test_test_files_are_not_reviewed(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "mod.py").write_text(SOURCE)
    index = [FunctionInfo(name="first_n", file="tests/mod.py", start=1, end=2)]
    assert discover_findings(tmp_path, index, [], FakeLLM([item()])) == []


def test_parse_skips_invalid_items():
    reply = json.dumps([item(), {"id": 0, "line": "x"}])
    assert len(parse_response(reply)) == 1
