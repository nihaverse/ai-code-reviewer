import json
import sys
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


def main() -> None:
    expected = load_expected()

    static = analyze_local(EVAL_DIR, use_llm=False)
    report("static analysis only", [(f.file, f.line) for f in static], expected)

    if "--no-llm" in sys.argv:
        return

    full = analyze_local(EVAL_DIR, use_llm=True)
    kept = [f for f in full if not f.likely_false_positive]
    report("static analysis + LLM", [(f.file, f.line) for f in kept], expected)


if __name__ == "__main__":
    main()
    