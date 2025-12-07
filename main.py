from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests

from llm_client import analyze_issue_with_llm  # import from the file above

app = FastAPI()


class IssueRequest(BaseModel):
    """
    Represents the expected input from the frontend.
    The user provides a GitHub repo URL and an issue number.
    """
    repo_url: str
    issue_number: int


def parse_repo_url(url: str):
    """
    Extract 'owner' and 'repo' from a full GitHub URL.
    Example: https://github.com/facebook/react → ("facebook", "react")
    """
    parts = url.rstrip("/").split("/")
    owner = parts[-2]
    repo = parts[-1]
    return owner, repo


def fetch_issue(owner: str, repo: str, number: int):
    """
    Fetch the main issue data (title, body, metadata) from GitHub's API.
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{number}"
    response = requests.get(url)
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="Issue not found")
    return response.json()


def fetch_comments(comments_url: str):
    """
    Fetch all comments for the issue.
    If GitHub returns anything unexpected, fall back to an empty list.
    """
    response = requests.get(comments_url)
    if response.status_code != 200:
        return []
    return response.json()


@app.post("/analyze")
def analyze(req: IssueRequest):
    """
    Main API endpoint.
    1. Parse repo URL
    2. Fetch issue + comments from GitHub
    3. Prepare a clean issue_data dict
    4. Send to LLM for structured analysis
    5. Return JSON back to the frontend
    """
    owner, repo = parse_repo_url(req.repo_url)

    issue = fetch_issue(owner, repo, req.issue_number)
    comments_raw = fetch_comments(issue.get("comments_url", ""))

    issue_data = {
        "title": issue.get("title"),
        "body": issue.get("body"),
        "comments": [
            {
                "author": c["user"]["login"],
                "body": c["body"],
            }
            for c in comments_raw
        ],
    }

    try:
        analysis = analyze_issue_with_llm(issue_data)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error while calling Gemini: {e}",
        )

    return analysis
