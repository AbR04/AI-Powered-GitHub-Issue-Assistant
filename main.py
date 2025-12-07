from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests

from llm_client import analyze_issue_with_llm  # import from the file above

app = FastAPI()


class IssueRequest(BaseModel):
    repo_url: str
    issue_number: int


def parse_repo_url(url: str):
    parts = url.rstrip("/").split("/")
    owner = parts[-2]
    repo = parts[-1]
    return owner, repo


def fetch_issue(owner: str, repo: str, number: int):
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{number}"
    response = requests.get(url)
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="Issue not found")
    return response.json()


def fetch_comments(comments_url: str):
    response = requests.get(comments_url)
    if response.status_code != 200:
        return []
    return response.json()


@app.post("/analyze")
def analyze(req: IssueRequest):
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
