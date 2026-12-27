import pytest
from pydantic import ValidationError

from app.schemas import ReviewRequest


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/pallets/flask",
        "https://github.com/pallets/flask.git",
        "https://www.github.com/pallets/flask",
    ],
)
def test_accepts_github_repo_urls(url):
    assert ReviewRequest(repo_url=url).repo_url


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/pallets/flask",
        "https://gitlab.com/a/b",
        "http://localhost:8000/a/b",
        "https://github.com/pallets",
        "https://github.com/pallets/flask/tree/main",
        "https://user:pw@github.com/a/b",
        "https://github.com:8443/a/b",
    ],
)
def test_rejects_other_urls(url):
    with pytest.raises(ValidationError):
        ReviewRequest(repo_url=url)
