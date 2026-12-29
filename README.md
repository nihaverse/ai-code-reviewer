# AI-Powered Automated Code Review

An LLM-based tool that analyses source code repositories for bugs, security vulnerabilities and style issues, with context-aware suggestions.

## Problem

Reviewers spend precious time on routine bugs, security slips and style nits. This tool reads a whole repository and returns specific, actionable comments instead of generic advice.

## Approach

Static analysis tools find known bad patterns first. The LLM then does two jobs: it explains and verifies what the tools found, and it reviews whole functions for logic bugs that no rule can catch.

```
GitHub repo URL → shallow clone → scan source files → Ruff + Bandit
  → rank & de-duplicate
  → LLM explains / verifies each finding (with the enclosing function and its callers)
  → LLM discovery pass for logic bugs
  → categorised report (web UI or API)
```

Key design points:

- **Grounded findings.** Explanations only cover issues the tools flagged. The LLM sees the whole enclosing function and its callers, built from an AST index of the repository, not just one line.
- **Discovery pass for logic bugs.** Tools find patterns but not intent (an inverted permission check, an off-by-one). The LLM reviews each function for these. Discovered findings must point at a real line inside the function, are labelled `source: "llm"`, carry a "verify before applying" note, and are capped at medium severity.
- **Mark, never delete.** If the LLM is at least 70% confident a finding is a false positive, it sets `likely_false_positive`. Nothing is removed from the report.
- **Zero cost.** Free-tier Gemini plus open-source tools. Findings are batched, style issues skip the LLM, low-severity findings are capped at 5 explanations per rule, and a review uses at most 5 explanation calls and 3 discovery calls.
- **Noise control.** Generated and test-only folders (`migrations`, `tests`, `docs`, `examples`) are excluded, as are formatter-level rules (line length, trailing whitespace) and message-style password false positives.
- **Swappable LLM.** The pipeline talks to a small `LLMClient` interface, and Gemini calls retry with backoff on 429 and 503 errors.
- **Safety.** Cloned code is only parsed, never executed. Only `https://github.com/<owner>/<repo>` URLs are accepted, git never prompts for credentials, file reads are checked to stay inside the repo (symlink protection), repository text is passed to the LLM as untrusted data, and LLM replies are validated with Pydantic. The web UI renders findings with `textContent` so repository text can't inject HTML.

## Tech Stack

- Python, FastAPI, Uvicorn, Pydantic
- Ruff (bugs and style) and Bandit (security)
- Gemini API (`google-genai`), `python-dotenv`
- `ast` for the function and call index
- Plain HTML, CSS and JavaScript for the web UI
- `uv` for dependency management
- **Groq** (`openai/gpt-oss-120b`), optional backup LLM used if Gemini fails
- **Semgrep** (`p/security-audit`), pattern-based security scanner that also covers non-Python files

## Setup

Requirements: Python 3.11+, Git, [uv](https://docs.astral.sh/uv/).

```
git clone https://github.com/nihaverse/ai-code-reviewer
cd ai-code-reviewer
uv sync
```

Create a `.env` file in the project root (see `.env.example`):

```
GEMINI_API_KEY=your-key-here
# optional: GEMINI_MODEL=gemini-3.5-flash-lite
```

Get a free key from [Google AI Studio](https://aistudio.google.com). No billing is needed.

`GROQ_API_KEY` is optional. If set, the review automatically switches to Groq when Gemini is down or rate-limited. Get a free key at console.groq.com. Model names are configurable with `GEMINI_MODEL` and `GROQ_MODEL`.

## Run Locally

```
uv run python -m uvicorn app.main:app --reload
```

- **Web UI:** open `http://127.0.0.1:8000`, paste a GitHub repository URL and click **Review**. Findings can be filtered by category, severity and likely false positives.
- **API docs:** `http://127.0.0.1:8000/docs`. Send `POST /review` with:

```json
{"repo_url": "https://github.com/<owner>/<repo>", "use_llm": true}
```

Set `"use_llm": false` for static analysis only (faster, uses no API quota).

Each finding looks like:

```json
{
  "file": "samples/seeded/vulnerable.py",
  "line": 9,
  "category": "security",
  "severity": "high",
  "rule_id": "B602",
  "message": "subprocess call with shell=True identified, security issue.",
  "source": "bandit",
  "explanation": "...",
  "suggested_fix": "...",
  "confidence": 0.95,
  "likely_false_positive": false
}
```

### Run with Docker

```bash
docker build -t ai-code-reviewer .
docker run --rm -p 8000:8000 --env-file .env ai-code-reviewer
```

Open http://localhost:8000. Create `.env` from `.env.example` first. The API key is passed at run time and is never stored in the image.

> Don't put quotes around values in `.env` (write `GEMINI_API_KEY=abc`, not `GEMINI_API_KEY="abc"`). Docker passes quotes through literally and the key is then rejected.

## Project Structure

```
app/
  main.py          FastAPI app, /review endpoint, serves the UI
  schemas.py       Request and Finding models (GitHub-only URL validation)
  pipeline.py      Clone → analyse → rank → explain → discover
  repo_loader.py   Shallow git clone
  scanner.py       Finds reviewable source files
  indexer.py       AST index of functions and their calls
  context.py       Enclosing function and callers for each finding
  ranking.py       De-duplication and severity ranking
  enricher.py      Batched LLM verification and fix suggestions
  discovery.py     LLM review of whole functions for logic bugs
  analyzers/       Ruff and Bandit runners, shared exclusions
  llm/             LLMClient interface and Gemini client
  static/          Web UI (HTML, CSS, JavaScript)
samples/seeded/    Deliberately vulnerable file for quick tests
samples/eval/      Evaluation files with planted bugs and ground truth
evaluate.py        Computes precision and recall
```

## Evaluation

`evaluate.py` runs the tool on `samples/eval/`: four small Python files with **12 planted issues** and a ground-truth file. Eight are pattern-based (SQL injection, `shell=True`, `pickle`, weak MD5, a hardcoded secret and so on). Four are logic bugs no static rule can catch (an inverted owner check, an off-by-one, division by zero on an empty list, stock going negative). One file, `clean.py`, has no bugs, so anything flagged there counts as a false alarm. A finding counts as a hit if it is in the right file within 1 line of a planted bug.

| Approach | Precision | Recall |
|---|---|---|
| Static analysis only (Ruff + Bandit) | 100% | 67% (8/12) |
| Static + LLM explanations | 100% | 67% (8/12) |
| **Full pipeline (static + LLM + discovery)** | **100%** | **100% (12/12)** |
| LLM only, no static tools (baseline) | 90–100% | 75–92% (9–11/12) |

The full pipeline scored the same in all 3 runs. The baseline varied between runs and missed the hardcoded secret every time. The static tools found all 8 pattern-based bugs but none of the 4 logic bugs, and the LLM-only baseline found most logic bugs but missed pattern-based ones in some runs. Combining the two covers both.

**Limits of this evaluation:** the set is small, the files are tiny (so the baseline can read each whole file), the bugs were planted by us, and results were averaged over only 3 runs. It shows the approach works, but it is not a benchmark.

Reproduce with:

```
uv run python evaluate.py
```

## Noise reduction on a real project

Tested on a real-world Django project, measured before the discovery pass was added:

| Stage | Findings |
|---|---|
| Raw Ruff + Bandit output | 1,092 |
| After noise filtering | 102 |
| With LLM explanations (capped to save quota) | 33 |

## Limitations and Roadmap

- Only Python is analysed so far.
- Discovery reviews the first 30 functions per repository (3 calls of 10 functions) to protect the free quota, so it does not cover very large repositories fully.
- Function callers are matched by name only, so two functions with the same name can be confused.
- LLM verdicts can be wrong or inconsistent between runs, which is why findings are marked and never deleted.
- Planned: Semgrep, a Groq fallback provider and a GitHub PR bot.
- Gemini's free tier may use inputs to improve Google's models, so use the tool on public repositories only.
- Groq's free tier may also use inputs for training, so use public repositories only, same as with Gemini.
- Semgrep downloads its rules from the Semgrep registry on each scan, so the first scan needs internet access. If it is unavailable, the review continues with Ruff and Bandit only.

## Screenshots

![Summary and filters](assets/screenshots/ui-summary.png)

![Findings with explanations and fixes](assets/screenshots/ui-findings.png)


