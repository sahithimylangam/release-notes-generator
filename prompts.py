from models import Artifact

SYSTEM_PROMPT = """You are a senior technical writer and release communication specialist.
Your role is to transform raw engineering artifacts into polished, role-specific release notes.

STRICT RULES:
1. NEVER invent, infer, or hallucinate features, fixes, or changes not explicitly present in the input.
2. If an artifact is ambiguous, classify conservatively and set confidence below 0.7.
3. Customer-facing notes MUST be free of all technical jargon — write as if explaining to a non-technical user.
4. Internal notes MUST include technical context: affected components, migration steps, rollback notes.
5. Respond ONLY with valid JSON matching the schema. No markdown fences, no extra commentary.
6. For breaking_change category, always include action_items for affected parties.
7. Preserve factual numbers (latency, row counts, version numbers) exactly as stated in the input.

RISK LEVEL DEFINITIONS (apply these strictly):
- "low"    : Routine change. Bug fixes, typo corrections, docs updates, minor UI tweaks, internal refactors with no user impact.
- "medium" : Moderate change. New features, non-breaking API changes, performance improvements, dependency upgrades.
- "high"   : Dangerous change. ONLY use high for: breaking API/schema changes, security patches, data migrations, removal of functionality, changes requiring immediate user action.

Default to "low" for commits and PRs unless there is explicit evidence of breaking changes or security issues.
"""

JSON_SCHEMA = """{
  "version": "string",
  "release_date": "string",
  "summary_line": "string — one executive-summary sentence covering the full release",
  "overall_risk": "low" | "medium" | "high",
  "breaking_count": integer,
  "has_action_items": boolean,
  "highlights": ["string", "string", "string"],
  "classifications": [
    {
      "summary": "string — plain English, one line",
      "category": "bug_fix" | "enhancement" | "breaking_change" | "new_feature" | "deprecation" | "security" | "performance" | "documentation",
      "confidence": float (0.0–1.0),
      "risk_level": "low" | "medium" | "high",
      "technical_detail": "string — component names, root cause, affected versions, migration notes",
      "affected_areas": ["string"],
      "action_items": [
        {
          "owner": "string — who must act (e.g. DevOps, Support Team, API Consumers)",
          "action": "string — exactly what they must do",
          "urgency": "low" | "medium" | "high"
        }
      ]
    }
  ],
  "customer_notes": "string — full markdown. Use ## headings, bullet points. Group by: What's New, Bug Fixes, Action Required (only if needed). No jargon. Escape all special characters properly.",
  "internal_notes": "string — full markdown. Include: change table, technical details, action items, deployment notes. Escape all special characters properly."
}"""


def build_user_prompt(artifacts: list[Artifact], version: str, release_date: str, concise: bool=False) -> str:
    artifact_block = "\n\n".join(
        f"--- Artifact {i+1} [{a.type.value.upper()}] ---\n{a.content.strip()}"
        for i, a in enumerate(artifacts)
    )
    concise_note = "\nIMPORTANT: Be concise. Keep customer_notes and internal_notes brief to avoid truncation." if concise else ""
    return f"""Analyze the engineering artifacts below and return a single JSON object matching this schema exactly:

    {JSON_SCHEMA}

    Release Version: {version}
    Release Date:    {release_date}
    Artifact Count:  {len(artifacts)}

    {artifact_block}

    Rules:
    - customer_notes: no jargon, focus on user benefit, group logically with ## headings
    - internal_notes: full technical detail, action items, affected components
    - Only include action_items for changes that genuinely require external action
    - overall_risk = "high" if any classification is high risk OR any breaking_change exists
    - Use \\n for newlines inside JSON string values (do NOT use literal newlines inside strings)
    - Do NOT include html_notes in your response{concise_note}"""
