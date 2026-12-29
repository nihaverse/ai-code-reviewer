import json
import logging
import os
import subprocess
from pathlib import Path

from app.analyzers.excludes import NOISE_DIRS, NOISE_FILES
from app.schemas import Finding

logger = logging.getLogger(__name__)

SEVERITY = {"ERROR": "high", "WARNING": "medium", "INFO": "low"}


def run_semgrep(root: Path) -> list[Finding]:
    cmd = [
        "semgrep",
        "--config", "p/security-audit",
        "--json", "--quiet",
        "--metrics", "off",
        "--no-git-ignore",
        "--timeout", "10",
    ]
    for name in (*NOISE_DIRS, *NOISE_FILES):
        cmd += ["--exclude", name]
    cmd.append(".")

    env = {**os.environ, "PYTHONUTF8": "1"}
    try:
        proc = subprocess.run(
            cmd, cwd=root, capture_output=True, text=True,
            encoding="utf-8", timeout=180, env=env,
        )
        data = json.loads(proc.stdout)
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError) as err:
        logger.warning("Semgrep skipped: %s", type(err).__name__)
        return []

    findings = []
    for r in data.get("results", []):
        extra = r["extra"]
        findings.append(
            Finding(
                file=Path(r["path"]).as_posix(),
                line=r["start"]["line"],
                category="security",
                severity=SEVERITY.get(extra.get("severity"), "medium"),
                rule_id=r["check_id"].split(".")[-1],
                message=" ".join(extra["message"].split())[:300],
                source="semgrep",
            )
        )
    return findings

