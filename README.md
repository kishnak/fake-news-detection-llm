# Fake News Detection — Live Web Search + Multi-LLM Fact Checker

An AI-powered fact-checking web application built with **Flask**, **DuckDuckGo Search (`ddgs`)**, **Google Gemini**, and **Groq (Llama 3.3 70B)**. Instead of relying on a static training dataset, it retrieves live web search results for any user-submitted news claim and uses a primary/fallback LLM pipeline to classify the claim as **REAL** or **FAKE** with concise reasoning and cited sources.

---

## Features

- **Live Web Evidence Retrieval:** Queries DuckDuckGo (`DDGS().text(..., max_results=5, safesearch='on')`) in real time to gather up-to-date context without requiring a paid search API key.
- **Content & Domain Filtering:** Enforces SafeSearch (`safesearch='on'`) and filters out explicit/NSFW domains before passing context to the model.
- **Multi-LLM Fallback Architecture:**
  - **Primary:** Google Gemini (`gemini-1.5-flash` / auto-selected Flash model via `google-generativeai`)
  - **Fallback:** Groq (`openai/gpt-oss-120b` / `openai/gpt-oss-20b`, configurable via `GROQ_MODEL`) for high-speed automatic failover if Gemini is unavailable or rate-limited
- **Structured JSON Output:** Returns `prediction` (`REAL` / `FAKE`), `reasoning`, and the list of `sources` (`title`, `url`, `desc`) via `/predict`.
- **Production-Ready WSGI:** Includes `gunicorn` in `requirements.txt` for cloud deployment.

---

## Architecture

```text
User Claim
   │
   ▼
Flask (/predict)
   ├──► DuckDuckGo Search (ddgs, top 5, SafeSearch + domain filter)
   │         │
   │         ▼
   └──► Prompt Builder (Claim + Live Search Context)
             │
             ▼
        Google Gemini (Flash) ──(on error)──► Groq (openai/gpt-oss-120b / 20b)
             │
             ▼
     JSON Response: { prediction, reasoning, sources }
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python, Flask, Gunicorn |
| **Primary LLM** | Google Gemini (`google-generativeai`) |
| **Fallback LLM** | Groq (`openai/gpt-oss-120b` / `openai/gpt-oss-20b`) |
| **Live Search** | DuckDuckGo Search (`ddgs`) |
| **Frontend** | HTML, CSS, JavaScript (`templates/`, `static/`) |
| **Config** | `python-dotenv` |

---

## Project Structure

```text
fake_news_detection/
├── app.py               # Flask server, DuckDuckGo search, Gemini/Groq fallback, /predict API
├── requirements.txt     # Python dependencies
├── templates/           # HTML templates (index.html)
├── static/              # CSS & JS assets
├── test_ddgs.py         # DuckDuckGo search test script
├── test_search.py       # Search helper test script
├── PROJECT_REPORT.md    # Detailed project report
└── README.md            # Project documentation
```

---

## Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/kishnak/fake-news-detection-llm.git
cd fake-news-detection-llm
```

### 2. Create a virtual environment & install dependencies
```bash
python3 -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment variables
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
```

### 4. Run locally
```bash
python app.py
```
The app will start on `http://localhost:5000`.

### Production Run (Gunicorn)
```bash
gunicorn app:app --bind 0.0.0.0:5000
```

---

## API Reference

### `POST /predict`
**Request Body:**
```json
{
  "text": "Your news claim to verify"
}
```

**Response (`200 OK`):**
```json
{
  "prediction": "REAL",
  "reasoning": "Concise explanation grounded in live search results.",
  "sources": [
    {
      "title": "Article Title",
      "url": "https://example.com/article",
      "desc": "Snippet from search results..."
    }
  ]
}
```
