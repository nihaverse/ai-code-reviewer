import subprocess

from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from fastapi import FastAPI, HTTPException

from app.pipeline import llm_warning,run_review
from app.schemas import ReviewResponse, ReviewRequest

app = FastAPI(title="AI Code Reviewer")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/review", response_model=ReviewResponse)
def review(request: ReviewRequest):
    try:
        findings = run_review(str(request.repo_url), request.use_llm)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as err:
        raise HTTPException(
            status_code=400, detail="Could not clone the repository"
        ) from err
    return ReviewResponse(
        findings=findings,
        warnings=llm_warning(findings, request.use_llm),
    )
