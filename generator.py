import json
import os
import re
import time
from datetime import date
from typing import Literal

from openai import OpenAI, APIError, RateLimitError, APITimeoutError
from models import Artifact, GenerateResponse, ClassifiedChange, ActionItem
from prompts import SYSTEM_PROMPT, build_user_prompt

Provider = Literal["openai", "ollama", "groq"]

OLLAMA_BASE_URL      = "http://localhost:11434/v1"
OLLAMA_DEFAULT_MODEL = "llama3.2:1b"
OPENAI_DEFAULT_MODEL = "gpt-4o"
GROQ_BASE_URL        = "https://api.groq.com/openai/v1"
GROQ_DEFAULT_MODEL   = "llama-3.3-70b-versatile"   # free, fast, high quality

VALID_CATEGORIES = {
    "bug_fix", "enhancement", "breaking_change", "new_feature",
    "deprecation", "security", "performance", "documentation",
}
VALID_RISKS = {"low", "medium", "high"}
MAX_RETRIES  = 3
RETRY_DELAY  = 2


# ── Preprocessing ──────────────────────────────────────────────────────────────
def preprocess_content(content: str) -> str:
    """Normalize whitespace and strip boilerplate noise from artifacts."""
    content = re.sub(r'\r\n', '\n', content)
    content = re.sub(r'\n{3,}', '\n\n', content)
    content = content.strip()
    return content


def preprocess_artifacts(artifacts: list[Artifact]) -> list[Artifact]:
    return [
        Artifact(type=a.type, content=preprocess_content(a.content))
        for a in artifacts
        if a.content.strip()
    ]


def estimate_tokens(artifacts: list[Artifact]) -> int:
    """Rough token estimate: ~4 chars per token."""
    total_chars = sum(len(a.content) for a in artifacts)
    return total_chars // 4


# ── Client ─────────────────────────────────────────────────────────────────────
def build_client(provider: Provider, api_key: str = "") -> tuple[OpenAI, str]:
    if provider == "ollama":
        return OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama"), OLLAMA_DEFAULT_MODEL

    if provider == "groq":
        key = api_key or os.getenv("GROQ_API_KEY", "")
        if not key:
            raise ValueError(
                "No Groq API key found. "
                "Get a free key at https://console.groq.com and enter it in the sidebar."
            )
        return OpenAI(base_url=GROQ_BASE_URL, api_key=key), GROQ_DEFAULT_MODEL

    # OpenAI
    key = api_key or os.getenv("OPENAI_API_KEY", "")
    if not key:
        raise ValueError(
            "No OpenAI API key found. "
            "Set OPENAI_API_KEY in your .env file or provide it in the UI sidebar."
        )
    return OpenAI(api_key=key), OPENAI_DEFAULT_MODEL


# ── Response cleaning ──────────────────────────────────────────────────────────
def _strip_fences(raw: str) -> str:
    """Remove markdown code fences that some models wrap around JSON."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r'^```[a-zA-Z]*\n?', '', raw)
        raw = re.sub(r'\n?```$', '', raw)
    return raw.strip()


def _close_truncated_json(raw: str) -> str:
    """
    Attempt to close a truncated JSON string by:
    1. Trimming trailing incomplete tokens (bare key, partial string, trailing comma)
    2. Closing all open braces/brackets
    """
    trimmed = raw.rstrip()

    # Remove trailing incomplete patterns (order matters — most specific first)
    patterns = [
        r',\s*"[^"]*":\s*"[^"]*$',   # incomplete string value:  , "key": "partial
        r',\s*"[^"]*":\s*$',          # key with no value:        , "key":
        r',\s*"[^"]*"$',              # bare key (no colon):      , "key"
        r':\s*"[^"]*$',               # string value mid-token:   : "partial
        r',\s*$',                      # trailing comma
    ]
    for pattern in patterns:
        trimmed = re.sub(pattern, '', trimmed)

    # Count open braces/brackets to determine closing sequence
    stack = []
    in_string = False
    escape_next = False
    for ch in trimmed:
        if escape_next:
            escape_next = False
            continue
        if ch == '\\':
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch == '{':
                stack.append('}')
            elif ch == '[':
                stack.append(']')
            elif ch in ('}', ']'):
                if stack and stack[-1] == ch:
                    stack.pop()

    return trimmed + ''.join(reversed(stack))


def _extract_json(raw: str) -> dict:
    """
    Robust JSON extraction with 4 strategies:
    1. Direct parse (clean response)
    2. Extract outermost { } block (model added prefix/suffix text)
    3. Parse truncated JSON by closing open braces (response cut off mid-output)
    4. Raise with helpful error showing the raw content
    """
    raw = _strip_fences(raw)

    # Strategy 1: direct parse
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # Find outermost JSON object bounds
    start = raw.find('{')
    if start == -1:
        raise ValueError(f"No JSON object found in model response.\n\nRaw (first 500 chars):\n{raw[:500]}")

    end = raw.rfind('}')

    # Strategy 2: extract outermost block (handles prefix/suffix text)
    if end != -1 and end > start:
        candidate = raw[start:end + 1]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    # Strategy 3: response was truncated — try to close open structures
    partial = raw[start:]  # from first { to end of string
    try:
        recovered = _close_truncated_json(partial)
        data = json.loads(recovered)
        # Mark that we recovered a partial response so sanitizer can handle gracefully
        data['_partial_recovery'] = True
        return data
    except (json.JSONDecodeError, Exception):
        pass

    raise ValueError(
        f"Could not parse model response as JSON after 3 strategies.\n\n"
        f"Raw (first 500 chars):\n{raw[:500]}"
    )


def _sanitize_action_items(items: list) -> list[dict]:
    result = []
    for item in items:
        if not isinstance(item, dict):
            continue
        result.append({
            "owner":   str(item.get("owner", "Team")),
            "action":  str(item.get("action", "Review this change.")),
            "urgency": item.get("urgency", "low") if item.get("urgency") in VALID_RISKS else "low",
        })
    return result


def _sanitize_classification(item: dict) -> dict:
    if item.get("category") not in VALID_CATEGORIES:
        item["category"] = "enhancement"
    if item.get("risk_level") not in VALID_RISKS:
        item["risk_level"] = "low"
    try:
        item["confidence"] = max(0.0, min(1.0, float(item.get("confidence", 0.7))))
    except (TypeError, ValueError):
        item["confidence"] = 0.7
    item["summary"]          = str(item.get("summary") or "Unclassified change")
    item["technical_detail"] = str(item.get("technical_detail") or "No additional detail provided.")
    item["affected_areas"]   = [str(x) for x in (item.get("affected_areas") or [])]
    item["action_items"]     = _sanitize_action_items(item.get("action_items") or [])
    return item


def _sanitize(data: dict, version: str, release_date: str) -> dict:
    data["version"]      = version
    data["release_date"] = release_date
    data.pop("_partial_recovery", None)  # internal flag — remove before Pydantic

    data["classifications"] = [
        _sanitize_classification(c) for c in (data.get("classifications") or [])
        if isinstance(c, dict)
    ]

    # Derive overall_risk from classifications:
    # Only auto-elevate to "high" for breaking_change or security — not just any "high" risk_level
    # This prevents routine commits from getting overall "high" due to model over-classification
    DANGEROUS_CATEGORIES = {"breaking_change", "security"}
    has_dangerous = any(c["category"] in DANGEROUS_CATEGORIES for c in data["classifications"])
    has_high_risk = any(c["risk_level"] == "high" for c in data["classifications"])

    if has_dangerous:
        data["overall_risk"] = "high"
    elif has_high_risk:
        # Trust model's high-risk signal only if it flagged multiple items or medium is the model's overall
        model_overall = data.get("overall_risk")
        data["overall_risk"] = model_overall if model_overall in VALID_RISKS else "medium"
    elif data.get("overall_risk") not in VALID_RISKS:
        data["overall_risk"] = "medium" if data["classifications"] else "low"

    highlights = data.get("highlights")
    data["highlights"] = (
        [str(h) for h in highlights[:3] if h]
        if isinstance(highlights, list) and highlights
        else ["See release notes for full details."]
    )

    data.setdefault("customer_notes", "_No customer notes generated. The model response may have been truncated — try again._")
    data.setdefault("internal_notes", "_No internal notes generated._")
    data.setdefault("html_notes", None)
    data.setdefault("summary_line", "")
    data["breaking_count"]   = sum(1 for c in data["classifications"] if c.get("category") == "breaking_change")
    data["has_action_items"] = any(c.get("action_items") for c in data["classifications"])
    return data


# ── Main entry point ───────────────────────────────────────────────────────────
def generate_release_notes(
    artifacts:     list[Artifact],
    version:       str      = "1.0.0",
    release_date:  str      = "",
    api_key:       str      = "",
    provider:      Provider = "openai",
    ollama_model:  str      = OLLAMA_DEFAULT_MODEL,
) -> GenerateResponse:
    if not release_date:
        release_date = date.today().isoformat()

    artifacts = preprocess_artifacts(artifacts)
    if not artifacts:
        raise ValueError("No valid artifacts provided (all were empty).")

    client, model = build_client(provider, api_key)
    if provider == "ollama" and ollama_model and ollama_model.strip():
        model = ollama_model.strip()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": build_user_prompt(artifacts, version, release_date)},
    ]
    max_tokens = 8192
    kwargs: dict = {"model": model, "temperature": 0.2, "messages": messages, "max_tokens": max_tokens}
    # Both OpenAI and Groq support JSON mode
    if provider in ("openai", "groq"):
        kwargs["response_format"] = {"type": "json_object"}

    last_error: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        # On later attempts, ask model to be more concise to avoid truncation
        if attempt > 1:
            messages[1]["content"] = build_user_prompt(
                artifacts, version, release_date, concise=True
            )
        try:
            completion = client.chat.completions.create(**kwargs)
            # Bug fix #4: guard against empty choices list
            if not completion.choices:
                raise ValueError("AI returned an empty response (no choices). Try again.")
            raw = completion.choices[0].message.content or "{}"

            finish_reason = completion.choices[0].finish_reason
            # On length truncation: attempt JSON recovery rather than hard-failing
            if finish_reason == "length":
                try:
                    data = _extract_json(raw)
                    data = _sanitize(data, version, release_date)
                    result = GenerateResponse(**data)
                    result.html_notes = _generate_html_notes(client, model, result.customer_notes, version, release_date)
                    return result
                except Exception:
                    raise ValueError(
                        "Response was truncated and could not be recovered. "
                        "Try fewer or shorter artifacts."
                    )

            data = _extract_json(raw)
            data = _sanitize(data, version, release_date)
            result = GenerateResponse(**data)

            # Generate HTML notes as a separate call (avoids JSON escaping issues)
            result.html_notes = _generate_html_notes(client, model, result.customer_notes, version, release_date)
            return result

        except (RateLimitError, APITimeoutError) as e:
            last_error = e
            if attempt < MAX_RETRIES:
                wait = RETRY_DELAY * (attempt * 3)  # 6s, 12s — longer wait for rate limits
                time.sleep(wait)

        except ValueError as e:
            last_error = e
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)

        except APIError as e:
            raise RuntimeError(f"AI API error: {e}") from e

    raise RuntimeError(f"Failed after {MAX_RETRIES} attempts. Last error: {last_error}")


def _generate_html_notes(client: OpenAI, model: str, customer_notes_md: str, version: str, release_date: str) -> str | None:
    """
    Generate HTML version of customer notes as a plain-text response
    (separate from JSON call to avoid escaping issues).
    Returns None silently on failure — HTML is optional.
    """
    try:
        prompt = (
            f"Convert the following markdown release notes to clean, self-contained HTML.\n"
            f"Use only inline styles. Include a styled header showing version '{version}' and date '{release_date}'.\n"
            f"Output ONLY the HTML, no explanation, no markdown fences.\n\n"
            f"{customer_notes_md}"
        )
        resp = client.chat.completions.create(
            model=model,
            temperature=0.1,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )
        html = resp.choices[0].message.content or ""
        html = html.strip()
        # Strip any accidental fences
        if html.startswith("```"):
            html = re.sub(r'^```[a-zA-Z]*\n?', '', html)
            html = re.sub(r'\n?```$', '', html).strip()
        return html if html else None
    except Exception:
        return None
