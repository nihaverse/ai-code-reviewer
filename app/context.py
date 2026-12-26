from pathlib import Path

from app.indexer import FunctionInfo
from app.schemas import Finding

MAX_FUNCTION_LINES = 60
MAX_CALLERS = 5


def find_enclosing(index: list[FunctionInfo], file: str, line: int) -> FunctionInfo | None:
    candidates = [f for f in index if f.file == file and f.start <= line <= f.end]
    return min(candidates, key=lambda f: f.end - f.start, default=None)


def find_callers(index: list[FunctionInfo], func: FunctionInfo) -> list[FunctionInfo]:
    callers = [f for f in index if func.name in f.calls and f is not func]
    return callers[:MAX_CALLERS]


def read_function(root: Path, func: FunctionInfo) -> str:
    try:
        path = (root / func.file).resolve()
        if not path.is_relative_to(root.resolve()):
            return ""
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return ""
    end = min(func.end, func.start + MAX_FUNCTION_LINES - 1)
    body = "\n".join(f"{n}: {lines[n - 1]}" for n in range(func.start, end + 1))
    return body.replace("</code_snippet>", "")


def build_context(root: Path, index: list[FunctionInfo], finding: Finding) -> str:
    """Return the enclosing function and its callers, or '' if the line is not in a function."""
    func = find_enclosing(index, finding.file, finding.line)
    if func is None:
        return ""
    text = (
        f"Enclosing function `{func.name}` ({func.file}:{func.start}-{func.end}):\n"
        f"{read_function(root, func)}"
    )
    callers = find_callers(index, func)
    if callers:
        names = ", ".join(f"{c.name} ({c.file}:{c.start})" for c in callers)
        text += f"\nCalled by: {names}"
    return text
    