import os
import json
from typing import Dict, Any, List

from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise RuntimeError("GEMINI_API_KEY is not set in the environment")

genai.configure(api_key=api_key)

# You can adjust the model name if needed (check your Gemini docs / console)
MODEL_NAME = "gemini-2.5-flash"  # or gemini-2.0-flash / latest equivalent available


PROMPT_TEMPLATE = """
You are an AI assistant that analyzes GitHub issues. Follow ALL rules exactly:

RULES:
1. YOU MUST output ONLY valid JSON.
2. DO NOT include markdown, backticks, explanations, or extra text.
3. USE EXACTLY the following keys:
   - "summary"
   - "type"
   - "priority_score"
   - "suggested_labels"
   - "potential_impact"
4. "type" MUST be one of:
   ["bug", "feature_request", "documentation", "question", "other"]
5. "priority_score" MUST be a number from 1–5 with a short justification, like:
   "3 - Medium severity, affects some users."
6. "suggested_labels" MUST contain 2–3 short, relevant labels.
7. "summary" MUST be exactly one sentence.
8. DO NOT invent information that is not present in the issue.
9. ALWAYS follow the example format shown below.

Example Input:
Title: "Button not working on homepage"
Body: "The login button does not respond after clicking."
Comments:
- UserA: I can reproduce this on Firefox.
- UserB: Same issue on Chrome, console shows a JavaScript error.

Example Output:
{
  "summary": "The login button on the homepage is unresponsive when clicked.",
  "type": "bug",
  "priority_score": "4 - High severity; users cannot log in to their accounts.",
  "suggested_labels": ["bug", "frontend", "login"],
  "potential_impact": "Users are blocked from logging in, causing major disruption."
}

Now analyze the following issue:

TITLE:
{title}

BODY:
{body}

COMMENTS:
{comments_text}

Now produce ONLY the JSON response in the exact required format.
"""



def format_comments(comments: List[Dict[str, str]]) -> str:
    """Convert comments into a bullet-style text block for the LLM."""
    if not comments:
        return "No comments."

    lines = []
    for c in comments:
        author = c.get("author", "unknown")
        body = (c.get("body") or "").strip().replace("\n", " ")
        lines.append(f"- {author}: {body}")
    return "\n".join(lines)


def build_prompt(issue_data: Dict[str, Any]) -> str:
    title = issue_data.get("title") or "(no title)"
    body = issue_data.get("body") or "(no body)"
    comments_text = format_comments(issue_data.get("comments", []))

    return PROMPT_TEMPLATE.format(
        title=title,
        body=body,
        comments_text=comments_text,
    )


def extract_json(raw_text: str) -> Dict[str, Any]:
    """Extract the first JSON object from the LLM output and parse it."""
    start = raw_text.find("{")
    end = raw_text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in LLM output")

    json_str = raw_text[start : end + 1]
    return json.loads(json_str)


def analyze_issue_with_llm(issue_data: Dict[str, Any]) -> Dict[str, Any]:
    """Call Gemini to analyze the issue and return a structured JSON dict."""
    prompt = build_prompt(issue_data)

    model = genai.GenerativeModel(MODEL_NAME)

    response = model.generate_content(
        prompt,
        generation_config={
            "temperature": 0.2,
        },
    )

    raw_text = response.text
    data = extract_json(raw_text)

    # Basic cleanup to be safe
    result = {
        "summary": str(data.get("summary", "")).strip(),
        "type": str(data.get("type", "")).strip(),
        "priority_score": str(data.get("priority_score", "")).strip(),
        "suggested_labels": data.get("suggested_labels", []),
        "potential_impact": str(data.get("potential_impact", "")).strip(),
    }

    # Ensure suggested_labels is always a list of strings
    if not isinstance(result["suggested_labels"], list):
        result["suggested_labels"] = [str(result["suggested_labels"])]

    result["suggested_labels"] = [str(lbl).strip() for lbl in result["suggested_labels"]]

    return result
