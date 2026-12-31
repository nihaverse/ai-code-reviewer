from pydantic import BaseModel, HttpUrl, field_validator
from typing import Literal


class ReviewRequest(BaseModel):
    repo_url: HttpUrl
    use_llm: bool = True

    @field_validator("repo_url")
    @classmethod
    def must_be_github_repo(cls, url: HttpUrl) -> HttpUrl:
        parts = [p for p in (url.path or "").split("/") if p]
        if (
            url.scheme != "https"
            or url.host not in {"github.com", "www.github.com"}
            or url.username
            or url.password
            or url.port not in (None, 443)
            or len(parts) != 2
        ):
            raise ValueError("Only https://github.com/<owner>/<repo> URLs are supported")
        return url


class Finding(BaseModel):
    file: str
    line: int
    category: Literal["bug", "security", "style"]
    severity: Literal["low", "medium", "high"]
    rule_id: str
    message: str
    source: str  # which tool found it, e.g. "ruff"
    explanation: str | None = None
    suggested_fix: str | None = None
    confidence: float | None = None
    likely_false_positive: bool = False

class ReviewResponse(BaseModel):
    findings: list[Finding]
    warnings: list[str] = []
