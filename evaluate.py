import json
import sys
import re

from app.llm.gemini import GeminiClient
from pathlib import Path

from app.pipeline import analyze_local

EVAL_DIR = Path("samples/eval")
TOLERANCE = 1  # a finding within this many lines counts as a match


def load_expected() -> list[dict]:
    return json.loads((EVAL_DIR / "expected.json").read_text(encoding="utf-8"))


def matches(pred: tuple[str, int], bug: dict) -> bool:
    return pred[0] == bug["file"] and abs(pred[1] - bug["line"]) <= TOLERANCE


def report(name: str, preds: list[tuple[str, int]], expected: list[dict]) -> None:
    found = [b for b in expected if any(matches(p, b) for p in preds)]
    hits = [p for p in preds if any(matches(p, b) for b in expected)]
    precision = len(hits) / len(preds) if preds else 0.0
    recall = len(found) / len(expected)
    tool_bugs = [b for b in expected if b["tool_detectable"]]
    logic_bugs = [b for b in expected if not b["tool_detectable"]]

    print(f"== {name} ==")
    print(f"findings reported: {len(preds)}")
    print(f"precision: {precision:.0%} | recall: {recall:.0%} ({len(found)}/{len(expected)})")
    print(f"  tool-detectable bugs found: {sum(b in found for b in tool_bugs)}/{len(tool_bugs)}")
    print(f"  logic bugs found: {sum(b in found for b in logic_bugs)}/{len(logic_bugs)}")
    for b in expected:
        if b not in found:
            print(f"  missed: {b['file']}:{b['line']} {b['description']}")
    for p in preds:
        if not any(matches(p, b) for b in expected):
            print(f"  false alarm: {p[0]}:{p[1]}")
    print()


def baseline_findings() -> list[tuple[str, int]]:
    """Send each file straight to the LLM, with no static analysis."""
    llm = GeminiClient()
    preds: list[tuple[str, int]] = []
    for path in sorted(EVAL_DIR.glob("*.py")):
        lines = path.read_text(encoding="utf-8").splitlines()
        numbered = "\n".join(f"{n}: {line}" for n, line in enumerate(lines, 1))
        prompt = (
            "You are a code reviewer. Find bugs and security vulnerabilities in "
            "this Python file.\n"
            "Reply with ONLY a JSON array, no markdown. Each item: "
            '{"line": <line number>, "issue": "<short description>"}.\n'
            "If there are no problems, reply [].\n\n"
            f"File: {path.name}\n{numbered}"
        )
        try:
            text = llm.generate(prompt)
        except Exception as err:
            print(f"warning: LLM call failed for {path.name}: {err}")
            continue
        cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
        try:
            items = json.loads(cleaned)
        except json.JSONDecodeError:
            print(f"warning: could not parse the reply for {path.name}")
            continue
        for item in items if isinstance(items, list) else []:
            if isinstance(item, dict) and isinstance(item.get("line"), int):
                preds.append((path.name, item["line"]))
    return preds


def main() -> None:
    expected = load_expected()

    static = analyze_local(EVAL_DIR, use_llm=False)
    report("static analysis only", [(f.file, f.line) for f in static], expected)

    if "--no-llm" in sys.argv:
        return

    explained = analyze_local(EVAL_DIR, use_llm=True, discover=False)
    kept = [f for f in explained if not f.likely_false_positive]
    report("static + LLM explanations", [(f.file, f.line) for f in kept], expected)

    full = analyze_local(EVAL_DIR, use_llm=True, discover=True)
    kept = [f for f in full if not f.likely_false_positive]
    report("full pipeline (static + LLM + discovery)", [(f.file, f.line) for f in kept], expected)

    report("LLM only (baseline)", baseline_findings(), expected)


if __name__ == "__main__":
    main()
