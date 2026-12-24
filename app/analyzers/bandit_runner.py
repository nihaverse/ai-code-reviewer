import json
import os
import subprocess
import sys
from pathlib import Path

from app.schemas import Finding
from app.analyzers.excludes import NOISE_DIRS, NOISE_FILES


def run_bandit(root: Path) -> list[Finding]:
    excluded = ",".join([f"*/{d}/*" for d in NOISE_DIRS] + [f"*/{f}" for f in NOISE_FILES])
    result = subprocess.run(
        [sys.executable, "-m", "bandit", "-r", str(root), "-f", "json", "-q", "-x", excluded,],
        capture_output=True,
        text=True,
        timeout=120,
    )
    findings: list[Finding] = []
    for item in json.loads(result.stdout or "{}").get("results", []):
        if item["test_id"] == "B105":
            secret = item["issue_text"].split(": ", 1)[-1].strip("'\"")
            if " " in secret:  # a message like 'Passwords do not match.', not a secret
                continue
        findings.append(
            Finding(
                file=Path(os.path.relpath(item["filename"], root)).as_posix(),
                line=item["line_number"],
                category="security",
                severity=item["issue_severity"].lower(),
                rule_id=item["test_id"],
                message=item["issue_text"],
                source="bandit",
            )
        )
    return findings
