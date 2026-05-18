# 🚀 AI-Powered Release Notes Generator

> Converts engineering artifacts (Jira tickets, Git commits, PR summaries) into clear, role-specific release notes.

**🌐 Live App:** [https://release-notes-generator.streamlit.app](https://release-notes-generator.streamlit.app)
**📦 GitHub:** [https://github.com/sahithimylangam/release-notes-generator](https://github.com/sahithimylangam/release-notes-generator)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Python + Streamlit |
| Backend / AI | Groq API — `llama-3.3-70b-versatile` |
| Data Validation | Pydantic v2 |
| Config | python-dotenv |
| Deployment | Streamlit Cloud |

---

## Input Assumptions

- Artifacts are provided as **free-form text** — no Jira or GitHub API required
- Each artifact should describe **one logical change** for best accuracy
- Supported types: `Jira Ticket`, `Git Commit`, `PR Summary`, `Other`
- Maximum **3,000 characters per artifact** (enforced in the UI)
- The model produces notes **only** from content in the inputs — no hallucination
- `version` defaults to `1.0.0`, `release_date` defaults to today
- A free Groq API key is required — get one at [console.groq.com](https://console.groq.com)

---

## Example Inputs & Outputs

### Input

**Artifact 1 — Jira Ticket**
```
PROJ-412: Fix infinite redirect loop on session timeout
Severity: High
When JWT expires mid-session, auth middleware silently fails to refresh
and enters redirect loop to /login. Root cause: TokenExpiredError not
caught in AuthMiddleware.refresh().
```

**Artifact 2 — Git Commit**
```
feat(dashboard): add export to CSV for all report types (#388)
- Adds CSV export button to Analytics, Revenue, and User reports
- Streaming response for large datasets (>10k rows)
- BREAKING: removes deprecated /api/v1/export endpoint
- Rate limiting: 10 exports per user per hour
```

**Artifact 3 — PR Summary**
```
PR #501 - Upgrade payment provider SDK from v3 to v4
- Webhook signature verification now uses STRIPE_WEBHOOK_SECRET_V2
- Checkout latency improved by ~120ms
- Legacy card tokens (tok_*) no longer accepted
Action required: Rotate STRIPE_WEBHOOK_SECRET env var before deployment.
```

---

### Output — Customer-Facing Notes

```markdown
## Release 2.4.0 - 2026-05-18

### Bug Fixes
- **Stable sessions** - Fixed an issue where users were redirected to the login
  page repeatedly after their session expired. Sessions now recover automatically.

### What's New
- **Export reports to CSV** - Download Analytics, Revenue, and User reports
  as CSV files directly from the dashboard.

### Performance
- **Faster checkout** - Payment processing is approximately 120ms faster.

### Action Required
If you use our data export API, please migrate from /api/v1/export
to /api/v2/export before this release goes live.
```

### Output — Internal / Support Notes

```markdown
## Release 2.4.0 - 2026-05-18

| Change                        | Category        | Risk   | Confidence |
|-------------------------------|-----------------|--------|------------|
| JWT refresh redirect loop     | Bug Fix         | Medium | 95%        |
| CSV export with streaming     | New Feature     | Medium | 93%        |
| /api/v1/export removal        | Breaking Change | High   | 97%        |
| Stripe SDK v3 to v4 migration | Breaking Change | High   | 96%        |

### Technical Details
- PROJ-412: TokenExpiredError not caught in AuthMiddleware.refresh()
- CSV Export (#388): /api/v1/export removed - coordinate with API consumers
- Stripe SDK v4 (PR #501): Rotate STRIPE_WEBHOOK_SECRET to v2 before deploy

### Required Actions
| Owner         | Action                                   | Urgency |
|---------------|------------------------------------------|---------|
| DevOps        | Rotate STRIPE_WEBHOOK_SECRET_V2          | High    |
| API Consumers | Migrate /api/v1/export to /api/v2/export | High    |
```

---

## Setup & Deployment Instructions

### Prerequisites
- Python 3.10+
- Free Groq API key from [console.groq.com](https://console.groq.com)

### Run Locally

```bash
git clone https://github.com/sahithimylangam/release-notes-generator
cd release-notes-generator
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set: GROQ_API_KEY=gsk_...
streamlit run app.py
# Opens at http://localhost:8501
```

### Deploy to Streamlit Cloud

**Step 1 — Push to GitHub**
```bash
git init
git remote add origin https://github.com/sahithimylangam/release-notes-generator.git
git add .
git commit -m "initial commit"
git branch -M main
git push -u origin main
```

**Step 2 — Create app on Streamlit Cloud**
1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub
2. Click **Create app**
3. Fill in:
   - Repository: `sahithimylangam/release-notes-generator`
   - Branch: `main`
   - Main file: `app.py`
4. Click **Advanced settings → Secrets** and add:
```toml
GROQ_API_KEY = "gsk_your_key_here"
```
5. Click **Deploy** — live at [https://release-notes-generator.streamlit.app](https://release-notes-generator.streamlit.app)

---

## AI Tools & References Used

| Tool | Purpose |
|---|---|
| **Groq API** | Primary AI backend — free, ultra-fast inference |
| **llama-3.3-70b-versatile** | Model for change classification and note generation |
| **Groq JSON mode** | `response_format={"type":"json_object"}` — structured, hallucination-free output |
| **Streamlit** | Frontend UI — artifact input, tabs, sidebar, export |
| **Pydantic v2** | Validates and sanitises all AI output before display |
| **openai-python SDK** | API client — Groq-compatible interface |
| **python-dotenv** | Loads environment variables from `.env` |
| **GitHub Copilot** | Code authoring and debugging assistance |
| [Groq docs](https://console.groq.com/docs) | API reference |
| [Streamlit docs](https://docs.streamlit.io) | UI framework reference |
| [Pydantic v2 docs](https://docs.pydantic.dev) | Validation reference |

---

## Design Write-Up

### Problem
Engineering teams produce Jira tickets, commits, and PRs that are too technical for customers and support staff — causing delayed, inconsistent release communication.

### Architecture

```
Browser
   │
   ▼
Streamlit UI (app.py)        ← Python frontend
   │  Artifact input, version, output tabs
   │
   ▼
generator.py                 ← AI pipeline
   │  preprocess → prompt → Groq API → sanitize → validate
   │
   ▼
Groq API (llama-3.3-70b)    ← AI backend (free)
   │  Returns structured JSON
   │
   ▼
Pydantic GenerateResponse
   │
   ▼
Output Tabs
   ├── Customer Notes   (jargon-free markdown)
   ├── Internal Notes   (technical + action items)
   ├── Breakdown        (category, risk, confidence per change)
   ├── HTML Preview     (email-ready)
   └── Export           (.md / .html download)
```

### Key Design Decisions

1. **Groq over OpenAI** — Free tier, ~10x faster, same OpenAI-compatible SDK
2. **JSON schema in prompt** — Model fills predefined fields only → prevents hallucination
3. **Temperature 0.2** — Maximises factual faithfulness
4. **Two outputs, one call** — `customer_notes` and `internal_notes` in one API call
5. **Pydantic validation** — All AI output validated before display; app never crashes on bad output
6. **Retry with backoff** — 3 attempts on rate limit or timeout; errors shown clearly in UI

---
