from app.pipeline import llm_warning
from app.schemas import Finding


def make(category="bug", explanation=None):
    return Finding(
        file="a.py",
        line=1,
        category=category,
        severity="medium",
        rule_id="X",
        message="m",
        source="ruff",
        explanation=explanation,
    )


def test_no_warning_when_llm_not_requested():
    assert llm_warning([make()], use_llm=False) == []


def test_warning_when_nothing_was_explained():
    assert len(llm_warning([make()], use_llm=True)) == 1


def test_no_warning_when_some_finding_was_explained():
    findings = [make(), make(explanation="because")]
    assert llm_warning(findings, use_llm=True) == []


def test_style_only_findings_never_warn():
    assert llm_warning([make(category="style")], use_llm=True) == []


def test_no_findings_means_no_warning():
    assert llm_warning([], use_llm=True) == []
