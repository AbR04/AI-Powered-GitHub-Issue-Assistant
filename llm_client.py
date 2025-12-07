import os
import json
from typing import Dict, Any, List

from dotenv import load_dotenv
import google.generativeai as genai

# Load values from .env (we expect GEMINI_API_KEY here)
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise RuntimeError("GEMINI_API_KEY is not set in the environment")

# Configure the Gemini client
genai.configure(api_key=api_key)

# LLM model to use which is compatible with api calls 
MODEL_NAME = "gemini-2.5-flash"  

# --- Prompt template ---
# This version does NOT include few-shot examples (they caused JSON instability).
# Instead we use clear, strict instructions and rely on Gemini's structured output.
PROMPT_TEMPLATE = """
You are an AI assistant that analyzes GitHub issues. Follow ALL rules exactly.

RULES:
1. YOU MUST output ONLY valid JSON.
2. DO NOT include markdown, backticks, explanations, or extra text.
3. USE EXACTLY the following top-level keys:
   - "summary"
   - "type"
   - "priority_score"
   - "suggested_labels"
   - "potential_impact"
4. DO NOT nest these keys inside another object. The JSON must look like:
   {{
     "summary": "...",
     "type": "...",
     "priority_score": "...",
     "suggested_labels": ["...", "..."],
     "potential_impact": "..."
   }}
5. "type" MUST be one of:
   ["bug", "feature_request", "documentation", "question", "other"]
6. "priority_score" MUST be a number from 1–5 with a short justification.
7. "suggested_labels" MUST contain 2–3 short, relevant labels.
8. "summary" MUST be exactly one sentence.
9. DO NOT invent information that is not present in the issue.

Example Input:
Title: "Button not working on homepage"
Body: "The login button does not respond after clicking."
Comments:
- UserA: I can reproduce this on Firefox.
- UserB: Same issue on Chrome, console shows a JavaScript error.

Example Output:
{{
  "summary": "The login button on the homepage is unresponsive when clicked.",
  "type": "bug",
  "priority_score": "4 - High severity; users cannot log in to their accounts.",
  "suggested_labels": ["bug", "frontend", "login"],
  "potential_impact": "Users are blocked from logging in, causing major disruption."
}}

Now analyze the following issue:

TITLE:
{title}

BODY:
{body}

COMMENTS:
{comments_text}

Now produce ONLY the JSON response in the exact required format, with NO extra keys, NO outer wrapper object, and NO text before or after the JSON.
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
    """
    Combine title, body, and formatted comments into the final prompt.
    """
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
    """
        Send the cleaned issue data to Gemini and return a structured JSON dict.
        
        Steps:
        1. Build prompt
        2. Call Gemini model
        3. Extract JSON from text
        4. Normalize fields to avoid None/invalid types
    """
     
    prompt = build_prompt(issue_data)
    print("\n========== LLM PROMPT SENT ==========\n")
    print(prompt)
    print("\n=====================================\n")


    model = genai.GenerativeModel(MODEL_NAME)

    response = model.generate_content(
        prompt,
        generation_config={
            "temperature": 0.2, # low temperature = stable, consistent output
        },
    )

    raw_text = response.text # Gemini returns the text output here
    data = extract_json(raw_text)
    print("\n========== LLM PROMPT RECEIVED ==========\n")
    print(data)
    print("\n=====================================\n")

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
