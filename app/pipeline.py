import os
import shutil
import stat

from pathlib import Path
from app.analyzers.bandit_runner import run_bandit
from app.analyzers.ruff_runner import run_ruff
from app.analyzers.semgrep_runner import run_semgrep
from app.repo_loader import clone_repo
from app.schemas import Finding
from app.ranking import rank_findings
from app.enricher import enrich_findings
from app.llm.fallback import build_llm
from app.indexer import build_index
from app.scanner import scan_repo
from app.discovery import discover_findings


def _force_remove(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def analyze_local(
    root: Path, use_llm: bool = True, discover: bool = True
) -> list[Finding]:
    findings = rank_findings(run_ruff(root) + run_bandit(root) + run_semgrep(root))
    if use_llm:
        llm = build_llm()
        index = build_index(root, scan_repo(root))
        findings = enrich_findings(root, findings, llm, index)
        if discover:
            extra = discover_findings(root, index, findings, llm)
            findings = rank_findings(findings + extra)
    return findings


def llm_warning(findings: list[Finding], use_llm: bool) -> list[str]:
    """Warn when the LLM was requested but produced no explanation at all."""
    if not use_llm:
        return []
    eligible = [f for f in findings if f.category != "style"]
    if eligible and not any(f.explanation for f in eligible):
        return [
            "AI explanations are unavailable right now (the LLM could not be "
            "reached). Showing static analysis results only."
        ]
    return []


def run_review(repo_url: str, use_llm: bool = True) -> list[Finding]:
    root = clone_repo(repo_url)
    try:
        return analyze_local(root, use_llm)
    finally:
        shutil.rmtree(root, onerror=_force_remove)
