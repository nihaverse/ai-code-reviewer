# AI-Powered Automated Code Review

**Problem Statement:** FT-05 — AI-Powered Automated Code Review
**Team:** DEV
**Member:** Niharika Saini (solo)

## Problem

Reviewers spend precious time on routine bugs, security slips and style nits. This tool reads a whole repository and returns specific, actionable comments instead of generic advice.

## Approach

Static analysis tools find issues first. The LLM only judges and explains what the tools found, using the exact code around each finding. This keeps the LLM grounded and holds down hallucination and quota use.

```
Repo URL → shallow clone → scan source files → Ruff + Bandit
        → rank & de-duplicate → LLM explains, verifies, suggests a fix → report
```

Key design points:

- **Grounded findings.** The LLM never hunts for bugs on its own. It sees only flagged snippets, wrapped as untrusted data.
- **Mark, never delete.** If the LLM is at least 70% confident a finding is a false positive, it sets `likely_false_positive`. Nothing is removed from the report.
- **Zero cost.** Free-tier Gemini plus open-source tools. Findings are batched, style issues skip the LLM, and low-severity findings are capped at 5 per rule.
- **Swappable LLM.** The pipeline talks to a small `LLMClient` interface, so another provider can replace Gemini without touching pipeline code.
- **Noise control.** Generated and test-only folders (`migrations`, `tests`, `docs`, `examples`) are excluded, as are formatter-level rules (line length, trailing whitespace) and message-style password false positives.
- **Safety.** Cloned code is only parsed, never executed. File reads are checked to stay inside the repo (symlink protection), and LLM replies are validated with Pydantic.

## Tech Stack

- Python, FastAPI, Uvicorn, Pydantic
- Ruff (bugs and style) and Bandit (security)
- Gemini API (`google-genai`), `python-dotenv`
- `ast` for the function and call index
- `uv` for dependency management

## Setup

Requirements: Python 3.11+, Git, [uv](https://docs.astral.sh/uv/).

```
git clone https://github.com/<your-username>/ai-code-reviewer
cd ai-code-reviewer
uv sync
```

Create a `.env` file in the project root (see `.env.example`):

```
GEMINI_API_KEY=your-key-here
# optional: GEMINI_MODEL=gemini-3.5-flash-lite
```

Get a free key from [Google AI Studio](https://aistudio.google.com). No billing is needed.

## Run Locally

```
uv run python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`, expand **POST /review** and send:

```json
{"repo_url": "https://github.com/<owner>/<repo>", "use_llm": true}
```

Set `"use_llm": false` for static analysis only (faster, uses no API quota).

Each finding in the response looks like:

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

## Project Structure

```
app/
  main.py          FastAPI app and endpoints
  schemas.py       Request and Finding models
  pipeline.py      Clone → analyse → rank → enrich
  repo_loader.py   Shallow git clone
  scanner.py       Finds reviewable source files
  indexer.py       AST index of functions and their calls
  ranking.py       De-duplication and severity ranking
  enricher.py      Batched LLM verification and fix suggestions
  analyzers/       Ruff and Bandit runners, shared exclusions
  llm/             LLMClient interface and Gemini client
samples/seeded/    Deliberately vulnerable file for testing
```

## Results

Tested on a real Django project (Kosh), run in stages:

| Stage | Findings |
|---|---|
| Raw Ruff + Bandit output | 1,092 |
| After noise filtering | 102 |
| With LLM explanations (capped to save quota) | 33 |

On the seeded sample, Bandit caught all 6 planted vulnerabilities: hardcoded password, `shell=True`, `eval`, MD5, `pickle` and SQL injection.

Precision and recall against a baseline: _to be added._

## Limitations and Roadmap

- Only Python is analysed so far.
- The function and call index (`indexer.py`) is built but not yet used in LLM prompts, so cross-file context is still to come.
- Planned: Semgrep, a Groq fallback provider, a web UI and a GitHub PR bot.
- Gemini's free tier may use inputs to improve Google's models, so use the tool on public repositories only.

## Screenshots

_To be added._

## AI Tools Used

- **Claude (Anthropic):** guidance and code assistance while building the project.
- **Gemini API:** powers the finding explanations at runtime.
