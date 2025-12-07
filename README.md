# 🌱 AI-Powered GitHub Issue Assistant

A lightweight AI-driven tool that fetches and analyzes GitHub issues using the GitHub API and Google Gemini, returning a clean, structured summary to help teams quickly understand and prioritize issues.

---

## 🚀 Overview

Software teams often struggle with large volumes of GitHub issues — many are long, unclear, or missing context.  
This project solves that by acting as a small **AI agent** that:

1. Fetches an issue’s **title, body, and comments** using the GitHub REST API  
2. Sends that data to **Google Gemini** using a carefully engineered prompt  
3. Produces a structured summary in a consistent JSON format

This mirrors real-world AI-native product development:  
**Data → AI Processing → Structured Output → Human-readable UI**

---

## ✨ Features

- 🔗 Accepts **any public GitHub repository URL**
- 🔢 Analyzes **any issue number**
- 🤖 Uses **Google Gemini** to generate structured insights
- 🧠 Summarizes long issues + comments
- 🏷 Classifies issue type (`bug`, `feature_request`, `documentation`, `question`, `other`)
- ⚠️ Predicts priority score (1–5) with justification
- 🏷 Suggests helpful GitHub labels
- 📉 Describes potential user impact
- 🖥 Clean Streamlit UI (Python-based, no JavaScript)
- 📦 Raw JSON viewer + copyable JSON block

---

## 🧰 Tech Stack

**Backend**

- FastAPI  
- Uvicorn  
- Requests  
- Python-dotenv  
- Google Gemini API (`google-generativeai`)  
- Pydantic (data models)

**Frontend**

- Streamlit

**APIs**

- GitHub REST API (public endpoints)

---

## 🧠 System Architecture

```text
  [User Input: Repo URL + Issue Number]
                |
                v
    Streamlit Frontend (frontend_app.py)
                |
                v
  FastAPI Backend (main.py, /analyze endpoint)
                |
                v
   GitHub API → Fetch issue + comments
                |
                v
  Gemini LLM → Generate structured JSON
                |
                v
     Streamlit displays formatted output
```
---


## ⚡ Quick Start — Run in Under 5 Minutes

Follow these steps to set up and run the project locally.

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

---
### 2️⃣ Create and Activate a Virtual Environment

#### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

#### macOS / Linux

```bash
python -m venv .venv
source .venv/bin/activate
```

---

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

`requirements.txt` contains the following dependencies:

```txt
fastapi
uvicorn
requests
google-generativeai
python-dotenv
streamlit
pydantic
```

---

### 4️⃣ Configure Environment Variables

Create a file named `.env` in the project root (same folder as `main.py`) with:

```env
GEMINI_API_KEY=your_real_gemini_api_key_here
```

**Note:**
* Do **not** commit this `.env` file.

---

### 5️⃣ Run the FastAPI Backend

From the project root, in the activated virtual environment:

```bash
uvicorn main:app --reload
```

This starts the backend at:

```text
http://127.0.0.1:8000
```

You can check the interactive docs at:

```text
http://127.0.0.1:8000/docs
```

---

### 6️⃣ Run the Streamlit Frontend

Open a **new terminal** (and activate the same virtual environment), then:

```bash
streamlit run frontend_app.py
```

Streamlit will start a local web app (usually at `http://localhost:8501`).

---

## 🕹️ Using the App

1. Open the Streamlit page in your browser.
2. Enter a **public GitHub repository URL**, for example:
   `https://github.com/facebook/react`
3. Enter a valid **issue number** (e.g., `1` or `2`).
4. Click **“Analyze Issue”**.
5. View the analysis on the right side:

   * 📝 Summary
   * 🏷 Type
   * ⚠️ Priority score
   * 🔖 Suggested labels
   * 👥 Potential impact
   * 📦 Raw JSON and copyable JSON

---

## 🗂 Project Structure

This is the approximate structure used in this implementation:

```text
.
├── main.py             # FastAPI app with /analyze endpoint
├── llm_client.py       # Gemini client, prompt engineering, JSON parsing
├── frontend_app.py     # Streamlit UI
├── requirements.txt    # Python dependencies
├── .env.example        # Example environment file (no real secrets)
├── .gitignore          # Ignore venv, cache, .env, etc.
└── README.md           # This file
```

---

## 📝 AI Output Format (Required JSON)

The assignment requires the AI to return JSON with this structure:

```json
{
  "summary": "A one-sentence summary of the user's problem or request.",
  "type": "bug | feature_request | documentation | question | other",
  "priority_score": "A score from 1 (low) to 5 (critical), with a brief justification.",
  "suggested_labels": ["An array of 2-3 relevant GitHub labels like 'bug', 'UI', 'login-flow'."],
  "potential_impact": "A brief sentence on the potential impact on users if the issue is a bug."
}
```



---

## 💡 Few-Shot Prompt Example (Used to Guide the LLM)

To make the LLM more reliable, the prompt includes a **few-shot example**, i.e., one example input and one example output:

```text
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
```

This example is embedded in the prompt so the model learns:

* The **exact JSON shape**
* The level of detail expected
* How to combine title, body, and comments into a single analysis

---

## 🧠 Design & Prompt Engineering Notes

* The backend fetches:

  * Issue **title**, **body**, and **comments** via GitHub REST API
* Comments are normalized into a simple bullet-style text like:

  ```text
  - author1: comment text...
  - author2: another comment...
  ```
* The prompt:

  * Enforces “JSON only” output (no markdown, no extra text)
  * Restricts `type` to the allowed values
  * Uses a **low temperature** (e.g. `0.2`) for consistent outputs
* The LLM response is:

  * Received as raw text
  * Sanitized using a JSON extraction helper
  * Parsed into a Python `dict`
  * Returned by FastAPI to the Streamlit frontend

---

## 🔒 Secrets and Safety

* `.env` is **not** committed (ignored via `.gitignore`)
* Only `.env.example` is tracked, containing placeholder values
* The real `GEMINI_API_KEY` must be added manually by the user running the project
* No external tokens or secrets are hard-coded in the repository

This matches standard best practices for secret management.

---