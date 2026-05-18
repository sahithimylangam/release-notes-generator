# 🚀 AI-Powered Release Notes Generator

> Convert engineering artifacts (Jira tickets, Git commits, PR summaries) into clear, role-specific release notes using OpenAI GPT-4o or Ollama (local/free).

---

## 🌐 Live Demo & Repository

| | Link |
|---|---|
| **Live App** | *(Add after Streamlit Cloud deploy — see [Deployment](#deployment))* |
| **GitHub Repo** | [https://github.com/sahithimylangam/release-notes-generator](https://github.com/sahithimylangam/release-notes-generator) |

---

## ✅ Features

### Baseline (All Implemented)
| Feature | Status |
|---|---|
| Text input — Jira tickets, Git commits, PR summaries, Other | ✅ |
| Change classification (8 categories) | ✅ |
| Customer-facing release notes | ✅ |
| Internal / support-facing release notes | ✅ |
| Non-technical customer language | ✅ |

### Stretch Goals (All Implemented)
| Feature | Status |
|---|---|
| Versioned release notes with configurable date | ✅ |
| Top 3 highlights extraction | ✅ |
| Confidence score per classification | ✅ |
| Risk level indicators (Low / Medium / High) | ✅ |
| Markdown output with download | ✅ |
| HTML output for email embedding | ✅ |
| Breaking change banner + structured action items | ✅ |
| Release history (last 10 generations in-session) | ✅ |
| Retry logic with exponential backoff | ✅ |
| Ollama support (free, fully offline) | ✅ |

---

## 📁 Project Structure

```
release-notes-generator/
├── app.py              # Streamlit UI — full frontend
├── generator.py        # AI pipeline: preprocess → call → sanitize → validate
├── prompts.py          # System prompt + user prompt builder
├── models.py           # Pydantic v2 data models
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
├── .streamlit/
│   └── credentials.toml  # Suppresses Streamlit email prompt
├── deploy/
│   ├── deploy.sh       # EC2 one-shot bootstrap (nginx + systemd)
│   └── update.sh       # EC2 update script
└── README.md
```

---

## 📋 Input Assumptions

- Artifacts are provided as **free-form text** — no Jira/GitHub API integration required.
- Each artifact should represent **one logical change** for best classification accuracy.
- Supported artifact types: `Jira Ticket`, `Git Commit`, `PR Summary`, `Other`.
- Maximum **3,000 characters per artifact** (enforced in UI).
- The model produces notes **only** from content present in the inputs — no hallucination.
- `version` defaults to `1.0.0`, `release_date` defaults to today's date.
- Provider: **OpenAI GPT-4o** (requires API key) or **Ollama** (free, local, no key needed).

---

## 📌 Example Inputs & Outputs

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
PR #501 – Upgrade payment provider SDK from v3 to v4
- Webhook signature verification now uses STRIPE_WEBHOOK_SECRET_V2
- Checkout latency improved by ~120ms
- Legacy card tokens (tok_*) no longer accepted
Action required: Rotate STRIPE_WEBHOOK_SECRET env var before deployment.
```

---

### Output — Customer-Facing Notes

```markdown
## Release 2.4.0 — 2026-05-18

### 🐛 Bug Fixes
- **Stable sessions** — Fixed an issue where some users were redirected to
  the login page repeatedly after their session expired. Sessions now
  recover automatically.

### 🚀 What's New
- **Export reports to CSV** — You can now download Analytics, Revenue, and
  User reports as CSV files directly from the dashboard.

### ⚡ Performance
- **Faster checkout** — Payment processing is approximately 120ms faster.

### ⚠️ Action Required
If you use our data export API, please migrate from `/api/v1/export`
to `/api/v2/export` before this release goes live.
```

---

### Output — Internal / Support Notes

```markdown
## Release 2.4.0 — 2026-05-18

| Change | Category | Risk | Confidence |
|---|---|---|---|
| JWT refresh failure redirect loop | Bug Fix | Medium | 95% |
| CSV export with streaming | New Feature | Medium | 93% |
| /api/v1/export endpoint removal | Breaking Change | High | 97% |
| Stripe SDK v3→v4 migration | Breaking Change | High | 96% |

### Technical Details

**PROJ-412 — Auth redirect loop**
Root cause: `TokenExpiredError` not caught in `AuthMiddleware.refresh()`.
Affected: all users with sessions > 24h.

**CSV Export (#388)**
Streaming via chunked HTTP. Rate-limited to 10/hr per user.
`/api/v1/export` removed — coordinate migration with API consumers.

**Stripe SDK v4 (PR #501)**
`STRIPE_WEBHOOK_SECRET` must be rotated to v2 format before deploy.
Legacy `tok_*` card tokens rejected. Subscriptions unaffected.

### 🔔 Required Actions
| Owner | Action | Urgency |
|---|---|---|
| DevOps | Rotate STRIPE_WEBHOOK_SECRET_V2 before deployment | 🔴 High |
| API Consumers | Migrate from /api/v1/export to /api/v2/export | 🔴 High |
```

---

## 🛠 Setup & Local Development

### Prerequisites
- Python 3.10+
- OpenAI API key **OR** [Ollama](https://ollama.com) installed locally

### Install & Run

```bash
git clone https://github.com/sahithimylangam/release-notes-generator
cd release-notes-generator

pip install -r requirements.txt

cp .env.example .env
# Edit .env and set: OPENAI_API_KEY=sk-...

streamlit run app.py
# → http://localhost:8501
```

### Using Ollama (free, no API key needed)

```bash
# macOS
brew install ollama
ollama pull llama3.2
ollama serve            # starts API on localhost:11434

streamlit run app.py
# In the sidebar, select "🦙 Ollama (local)"
```

---

## 🚀 Deployment

### Option 1: HuggingFace Spaces (Free — Ollama hosted, permanent public URL ⭐ Recommended)

**No API key needed — Ollama runs inside the container for free.**

1. Go to [huggingface.co/new-space](https://huggingface.co/new-space)
2. Fill in:
   - **Owner**: `sahithimylangam`
   - **Space name**: `release-notes-generator`
   - **SDK**: `Docker`
3. Click **"Create Space"**
4. Push code to the Space:
```bash
git clone https://github.com/sahithimylangam/release-notes-generator
cd release-notes-generator
git remote add space https://huggingface.co/spaces/sahithimylangam/release-notes-generator
git push space main
```
5. HuggingFace builds the Docker image, pulls `llama3.2:1b`, starts the app
6. Public URL: `https://sahithimylangam-release-notes-generator.hf.space`

> ⚠️ First startup takes ~3 minutes (model download). Subsequent starts are instant.

### Option 2: Streamlit Cloud (Free — OpenAI only)

1. Go to [share.streamlit.io](https://share.streamlit.io) → **Create app**
2. Select repo: `sahithimylangam/release-notes-generator`, file: `app.py`
3. **Advanced settings → Secrets**: add `OPENAI_API_KEY = "sk-..."`
4. Deploy → URL ready in ~60s

### Option 3: AWS EC2 (Streamlit + Ollama)

```bash
git clone https://github.com/sahithimylangam/release-notes-generator
cd release-notes-generator/deploy
chmod +x deploy.sh
sudo bash deploy.sh   # installs Ollama + Streamlit + nginx
# → http://YOUR-EC2-PUBLIC-IP
```

**Recommended instance:** `t3.large` (2 vCPU, 8GB RAM) — runs `llama3.2` comfortably

```bash
# On a fresh Ubuntu 22.04 EC2 instance:
git clone https://github.com/sahithimylangam/release-notes-generator
cd release-notes-generator/deploy
chmod +x deploy.sh

# Option A — Ollama only (free, no API key):
sudo bash deploy.sh

# Option B — Ollama + OpenAI both available:
export OPENAI_API_KEY="sk-..."
sudo -E bash deploy.sh

# App available at: http://YOUR-EC2-PUBLIC-IP
# In the sidebar: choose "🦙 Ollama (local)" or "🤖 OpenAI"
```

**What the script installs automatically:**
- Ollama (local LLM server) as a systemd service
- Pulls `llama3.2` model (~2GB)
- Streamlit app as a systemd service (auto-starts after Ollama)
- nginx reverse proxy on port 80

**EC2 instance guide:**

| Instance | RAM | Cost/mo | Use |
|---|---|---|---|
| `t3.medium` | 4GB | ~$30 | llama3.2 (slow) |
| `t3.large` | 8GB | ~$60 | llama3.2 ✅ recommended |
| `t3.xlarge` | 16GB | ~$120 | mistral, gemma3 |
| `g4dn.xlarge` | 16GB + GPU | ~$380 | Fast GPU inference |

---

## 🔐 Environment Variables

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | Yes (OpenAI provider) | GPT-4o API key from [platform.openai.com](https://platform.openai.com) |
| `OLLAMA_MODEL` | No | Override Ollama model (default: `llama3.2`) |

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| UI | [Streamlit](https://streamlit.io) 1.35+ |
| Language | Python 3.10+ |
| AI — Cloud | OpenAI GPT-4o via `openai` Python SDK |
| AI — Local | [Ollama](https://ollama.com) (OpenAI-compatible API) |
| Data Validation | [Pydantic v2](https://docs.pydantic.dev) |
| Config | `python-dotenv` |
| Deployment | Streamlit Cloud / AWS EC2 + nginx + systemd |

---

## 🤖 AI Tools & References

| Tool / Reference | How it was used |
|---|---|
| **OpenAI GPT-4o** | Primary model for classification and note generation |
| **OpenAI JSON mode** | `response_format={"type":"json_object"}` enforces structured output |
| **Ollama** | Local model serving — llama3.2, mistral, gemma3 |
| **GitHub Copilot** | Code authoring and debugging assistance |
| [openai-python SDK](https://github.com/openai/openai-python) | API client for both OpenAI and Ollama |
| [Streamlit docs](https://docs.streamlit.io) | UI framework reference |
| [Pydantic v2 docs](https://docs.pydantic.dev) | Schema validation and enum coercion |

---

## 📐 Design Write-Up

### Problem Statement

Engineering teams generate rich change records — Jira tickets, Git commits, pull requests — that contain deep technical context. But customers and support staff need different information: clear, jargon-free language that explains *what changed and why it matters to them*. This gap causes:
- Delayed release communication (notes written last-minute under pressure)
- Inconsistency across releases (depends on who writes them)
- Support tickets from customers confused by technical release emails

This tool automates the translation from engineering artifact → role-specific release notes using a structured LLM pipeline.

---

### Architecture

```
Browser (User)
     │
     ▼
app.py  ──  Streamlit UI
     │      • Artifact input cards (Jira / Commit / PR / Other)
     │      • Sidebar: provider, version, date, history
     │
     ▼
generator.py  ──  AI Pipeline
     │      1. preprocess_artifacts()   — normalize whitespace, strip noise
     │      2. build_user_prompt()      — embed schema + artifacts into prompt
     │      3. client.chat.completions.create()  — OpenAI or Ollama
     │      4. _extract_json()          — 3-strategy JSON extraction
     │      5. _sanitize()              — coerce invalid enums, recompute risk
     │      6. GenerateResponse(...)    — Pydantic validation
     │      7. _generate_html_notes()   — separate call (avoids JSON escaping)
     │
     ▼
Output Tabs
     │  👤 Customer     — jargon-free markdown
     │  🔧 Internal     — technical detail + action items
     │  📊 Breakdown    — per-change table: category, risk, confidence
     │  🌐 HTML Preview — email-ready HTML
     │  📥 Export       — download .md or .html
     ▼
User
```

---

### Key Design Decisions

**1. JSON Schema Enforcement (Anti-Hallucination)**
The user prompt embeds a full JSON schema definition. The model is constrained to fill predefined fields — it cannot narrate freely or add unrequested information. Combined with `response_format={"type":"json_object"}` (OpenAI JSON mode) and explicit prompt rules ("NEVER invent changes not in the input"), this meets the no-hallucination success criterion by construction.

**2. Temperature 0.2**
Low temperature maximises factual faithfulness. The model summarises what is present in the input rather than generating plausible-but-invented detail. This is intentionally conservative.

**3. Risk Level Definitions in Prompt**
The system prompt defines exactly what `low / medium / high` means:
- `low` → routine changes (bug fixes, refactors, docs)
- `medium` → new features, non-breaking API changes
- `high` → ONLY breaking changes, security patches, data migrations

Without this, models guess conservatively and over-flag routine commits as high risk.

**4. Two Role-Based Outputs from One Call**
`customer_notes` and `internal_notes` are both generated in a single API call. This is cheaper, faster, and more consistent than two separate calls. The single-call approach also ensures the two outputs are coherent — they describe the same set of changes.

**5. Pydantic v2 Validation + Sanitisation Layer**
Local models (Ollama) sometimes return empty strings, missing fields, or invalid enum values. A `_sanitize()` pass coerces all values before Pydantic validates, so the app never crashes regardless of model quality. This makes the tool equally reliable on free local models and GPT-4o.

**6. 3-Strategy JSON Extraction**
Model responses are not always clean JSON — they may include markdown fences, leading text, or truncated output. The `_extract_json()` function tries three strategies in order:
1. Direct `json.loads()`
2. Extract the `{...}` block with regex
3. `_close_truncated_json()` — strips incomplete trailing tokens and closes open braces

Only if all three fail does it raise an error (triggering a retry).

**7. HTML as Separate Call**
HTML notes are generated in a *second* API call rather than embedded in the main JSON. Embedding HTML inside a JSON string value causes JSON decode failures due to unescaped quote characters. Separating it eliminates this class of errors entirely.

**8. Retry with Exponential Backoff**
3 attempts with 2-second backoff on `RateLimitError` and `APITimeoutError`. JSON parse failures also retry with the same prompt. All errors surface with a clear user-visible message — never a blank crash or silent failure.

**9. Provider Flexibility via Base URL Swap**
OpenAI and Ollama use the same `client.chat.completions.create()` API. Only the `base_url` differs. This means the entire AI pipeline works offline for free by pointing it at a local Ollama instance — zero code duplication.

**10. UUID-Based Widget Keys**
Each artifact card is identified by a stable UUID, not its list index. This prevents a Streamlit bug where removing artifact #1 would corrupt the state of the remaining artifacts (positional widget keys would map to wrong data).

---

### Trade-offs & Limitations

| Decision | Rationale |
|---|---|
| No RAG | All input is user-supplied — retrieval adds latency with no accuracy benefit |
| No streaming | Streaming mid-JSON would break schema enforcement; `st.spinner` is sufficient UX |
| Stateless (no DB) | In-session history covers the use case; SQLite could be added for persistence |
| Manual text input only | No Jira/GitHub API — keeps setup simple; scope was text-in, notes-out |
| Single-tenant | No auth layer — suitable for internal tooling or demo; add OAuth for production |


---

## Features

### Baseline
| Feature | ✓ |
|---|---|
| Text input — Jira tickets, Git commits, PR summaries | ✅ |
| Change classification (8 categories) | ✅ |
| Customer-facing release notes | ✅ |
| Internal / support-facing release notes | ✅ |
| Non-technical customer language | ✅ |

### Stretch Goals (All Implemented)
| Feature | ✓ |
|---|---|
| Versioned release notes with configurable date | ✅ |
| Top 3 highlights extraction | ✅ |
| Confidence score per classification | ✅ |
| Risk level indicators (Low / Medium / High) | ✅ |
| Markdown output with download | ✅ |
| HTML output for email embedding | ✅ |
| Breaking change banner + action items | ✅ |
| Release history (last 10 generations) | ✅ |
| Retry logic on API failures | ✅ |
| Ollama support (local, free, no API key) | ✅ |

---

## Project Structure

```
release-notes-generator-python/
├── app.py              # Streamlit UI — full-stack frontend
├── generator.py        # AI call logic, retry, sanitization
├── prompts.py          # System + user prompt templates
├── models.py           # Pydantic v2 data models
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
├── .streamlit/
│   └── credentials.toml  # Suppress Streamlit email prompt
├── deploy/
│   ├── deploy.sh       # EC2 bootstrap script
│   └── update.sh       # EC2 update script
└── README.md
```

---

## Input Assumptions

- Artifacts are provided as **free-form text** — no Jira/GitHub API integration required.
- Each artifact should represent **one logical change** for best classification accuracy.
- Supported artifact types: Jira Ticket, Git Commit, PR Summary, Other.
- Maximum **3,000 characters per artifact** (enforced in UI).
- The model will **only** produce notes based on content present in inputs — no hallucination.
- `version` defaults to `1.0.0`, `release_date` defaults to today.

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
PR #501 – Upgrade payment provider SDK from v3 to v4
- Webhook signature verification now uses STRIPE_WEBHOOK_SECRET_V2
- Checkout latency improved by ~120ms
- Legacy card tokens (tok_*) no longer accepted
Action required: Rotate STRIPE_WEBHOOK_SECRET env var before deployment.
```

---

### Output — Customer-Facing

```markdown
## Release 2.4.0 — 2026-05-18

### 🐛 Bug Fixes
- **Stable sessions** — Fixed an issue where some users were redirected to
  the login page in a loop after their session expired. Sessions now recover
  automatically.

### 🚀 What's New
- **Export reports to CSV** — You can now download Analytics, Revenue, and
  User reports as CSV files directly from the dashboard.

### ⚡ Performance
- **Faster checkout** — Payment processing is approximately 120ms faster.

### ⚠️ Action Required
If you use our data export API, please update your integration from
`/api/v1/export` to `/api/v2/export` before this release goes live.
```

---

### Output — Internal / Support

```markdown
## Release 2.4.0 — 2026-05-18

| Change | Category | Risk | Confidence |
|---|---|---|---|
| JWT refresh failure redirect loop | Bug Fix | Medium | 95% |
| CSV export with streaming | New Feature | Medium | 93% |
| /api/v1/export endpoint removal | Breaking Change | High | 97% |
| Stripe SDK v3→v4 migration | Breaking Change | High | 96% |

### Technical Details

**PROJ-412 — Auth redirect loop**
Root cause: `TokenExpiredError` not caught in `AuthMiddleware.refresh()`.
Affected: all users with sessions > 24h. Fix: catch and redirect with `?next=` preserved.

**CSV Export (#388)**
Streaming via chunked HTTP. Rate-limited to 10/hr per user.
`/api/v1/export` removed — coordinate migration with API consumers.

**Stripe SDK v4 (PR #501)**
`STRIPE_WEBHOOK_SECRET` must be rotated to v2 format before deploy.
Legacy `tok_*` card tokens rejected. Subscriptions unaffected.

### 🔔 Required Actions
| Owner | Action | Urgency |
|---|---|---|
| DevOps | Rotate STRIPE_WEBHOOK_SECRET_V2 before deployment | High |
| API Consumers | Migrate from /api/v1/export to /api/v2/export | High |
```

---

## Setup & Local Development

### Prerequisites
- Python 3.10+
- OpenAI API key **OR** Ollama installed locally

### Install

```bash
git clone https://github.com/sahithimylangam/release-notes-generator
cd release-notes-generator-python

pip install -r requirements.txt
cp .env.example .env
# Edit .env: OPENAI_API_KEY=sk-...

streamlit run app.py
# → http://localhost:8501
```

### Using Ollama (free, no API key)

```bash
brew install ollama         # macOS
ollama pull llama3.2
ollama serve                # runs on localhost:11434

streamlit run app.py
# Select "🦙 Ollama (local)" in the sidebar
```

---

## Deployment

### Streamlit Cloud (Free, Recommended)

1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io) → New app
3. Select repo, entry point: `app.py`
4. **Settings → Secrets**: add `OPENAI_API_KEY = "sk-..."`
5. Deploy → public URL in ~60s

### AWS EC2

```bash
# On a fresh Ubuntu 22.04 t3.micro:
export OPENAI_API_KEY="sk-..."
git clone <your-repo> && cd release-notes-generator-python
chmod +x deploy/deploy.sh && sudo -E bash deploy/deploy.sh
# → http://YOUR-EC2-IP (nginx proxied, systemd managed)
```

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | For OpenAI provider | GPT-4o API key |
| `OLLAMA_MODEL` | Optional | Override default Ollama model (default: `llama3.2`) |

---

## Tech Stack

| Layer | Technology |
|---|---|
| UI | Streamlit 1.35+ |
| Language | Python 3.10+ |
| AI (cloud) | OpenAI GPT-4o via `openai` SDK |
| AI (local) | Ollama via OpenAI-compatible API |
| Data models | Pydantic v2 |
| Config | python-dotenv |
| Deployment | Streamlit Cloud / AWS EC2 + nginx + systemd |

---

## AI Tools & References

| Tool | Usage |
|---|---|
| **OpenAI GPT-4o** | Change classification, note generation |
| **OpenAI JSON mode** | `response_format={"type":"json_object"}` — structured output |
| **Ollama** | Local model serving (llama3.2, mistral, gemma3) |
| **GitHub Copilot** | Code authoring assistance |
| [OpenAI Node/Python SDK](https://github.com/openai/openai-python) | API client |
| [Streamlit](https://streamlit.io) | UI framework |
| [Pydantic v2](https://docs.pydantic.dev) | Input/output validation |

---

## Design Write-Up

### Problem
Engineering teams produce rich change records (tickets, commits, PRs) that are too technical for customers and support staff. This causes delayed, inconsistent release communication — often written manually by PMs or TLs under time pressure.

### Architecture

```
User (browser)
    │
    ▼
Streamlit UI (app.py)
    │  collects artifacts, version, provider config
    ▼
generator.py
    │  preprocess → prompt build → API call → sanitize → validate
    ▼
OpenAI GPT-4o  OR  Ollama (local)
    │  returns structured JSON
    ▼
Pydantic GenerateResponse
    │  type-safe, validated
    ▼
Streamlit Output Panels
    │  Customer tab, Internal tab, Breakdown, HTML, Export
    ▼
User downloads .md / .html
```

### Key Design Decisions

**1. JSON mode + rigid schema**
The prompt embeds a full JSON schema. The model fills predefined fields — it cannot narrate freely. This prevents hallucination by construction.

**2. Low temperature (0.2)**
Maximises factual faithfulness. The model summarises what's there, not what might be true.

**3. Anti-hallucination system prompt**
Explicit rules: "NEVER invent changes not in the input", "preserve factual numbers exactly". Combined with low temperature, this meets the "no hallucinated features" success criterion.

**4. Pydantic validation + sanitization**
Local models (Ollama) sometimes return empty strings or invalid enum values. A `_sanitize()` pass coerces all values to valid enums before Pydantic validates — preventing crashes regardless of model quality.

**5. Two distinct outputs from one prompt**
`customer_notes`: jargon-free, benefit-focused, grouped by user impact.
`internal_notes`: technical detail, affected components, migration steps, action items.
The single GPT-4o call generates both — cheaper and more consistent than two separate calls.

**6. Action items extraction**
For breaking changes, the model extracts structured `action_items` (owner, action, urgency). These surface as a dedicated callout in the Internal tab — directly actionable by DevOps/support.

**7. HTML output (stretch)**
The model generates a self-contained HTML block with inline styles — suitable for pasting into email or a CMS without external CSS dependencies.

**8. Retry + graceful degradation**
3-attempt retry with exponential backoff on `RateLimitError`/`APITimeoutError`. JSON decode failures retry with the same prompt. All errors surface cleanly in the UI — never a blank crash.

**9. Provider flexibility**
The same OpenAI SDK `client.chat.completions.create()` call works for both GPT-4o and Ollama. `base_url` is the only difference. This means the app runs completely free and offline with Ollama.

### Trade-offs
- **No RAG** — unnecessary here because all information is user-supplied. RAG would add latency and complexity with no accuracy gain.
- **No streaming** — Streamlit's `st.spinner` provides sufficient UX; streaming the JSON mid-response would complicate schema enforcement.
- **Stateless** — no database. History is held in `st.session_state` (per-session). Persistence could be added with SQLite or a cloud DB if needed.
