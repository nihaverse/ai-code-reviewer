from app.ranking import rank_findings
from app.schemas import Finding


def make(
    file="a.py",
    line=1,
    category="bug",
    severity="low",
    rule_id="F401",
    source="ruff",
):
    return Finding(
        file=file,
        line=line,
        category=category,
        severity=severity,
        rule_id=rule_id,
        message="m",
        source=source,
    )


def test_sorted_by_severity_first():
    low_style = make(category="style", severity="low", rule_id="W292", line=1)
    med_bug = make(category="bug", severity="medium", rule_id="B904", line=2)
    high_sec = make(category="security", severity="high", rule_id="B602", line=3)
    result = rank_findings([low_style, med_bug, high_sec])
    assert [f.rule_id for f in result] == ["B602", "B904", "W292"]


def test_security_before_bug_at_same_severity():
    bug = make(category="bug", severity="medium", rule_id="B904", line=1)
    sec = make(category="security", severity="medium", rule_id="B608", line=2)
    result = rank_findings([bug, sec])
    assert [f.rule_id for f in result] == ["B608", "B904"]


def test_noise_rules_are_removed():
    noisy = make(rule_id="B404", category="security")
    assert rank_findings([noisy]) == []


def test_duplicate_location_keeps_most_severe():
    mild = make(severity="low", rule_id="X1", source="ruff")
    severe = make(severity="high", rule_id="X2", source="bandit")
    result = rank_findings([mild, severe])
    assert len(result) == 1
    assert result[0].rule_id == "X2"


def test_same_line_different_category_both_kept():
    bug = make(category="bug", rule_id="E722")
    sec = make(category="security", rule_id="B110")
    assert len(rank_findings([bug, sec])) == 2

