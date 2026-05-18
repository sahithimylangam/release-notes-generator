import json
import os
import uuid
from datetime import date

import streamlit as st
from dotenv import load_dotenv

from generator import (
    generate_release_notes,
    estimate_tokens,
    OLLAMA_DEFAULT_MODEL,
    OLLAMA_BASE_URL,
    GROQ_DEFAULT_MODEL,
    GROQ_BASE_URL,
)
from models import Artifact, ArtifactType, ChangeCategory, GenerateResponse

load_dotenv()

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Release Notes Generator",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Global */
[data-testid="stAppViewContainer"] { background: #f8fafc; }
[data-testid="stSidebar"] { background: #1e293b; }
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
[data-testid="stSidebar"] .stButton button {
    background: #334155; border: 1px solid #475569;
    color: #e2e8f0; border-radius: 8px;
}
[data-testid="stSidebar"] .stButton button:hover { background: #475569; }
[data-testid="stSidebar"] hr { border-color: #334155; }

/* Main header */
.app-header {
    background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 50%, #2563eb 100%);
    border-radius: 16px; padding: 28px 32px; margin-bottom: 24px;
    color: white; display: flex; align-items: center; justify-content: space-between;
}
.app-header h1 { margin: 0; font-size: 26px; font-weight: 800; }
.app-header p  { margin: 4px 0 0; font-size: 14px; opacity: 0.85; }
.app-header .version-badge {
    background: rgba(255,255,255,0.2); border-radius: 99px;
    padding: 4px 14px; font-size: 13px; font-weight: 600;
}

/* Artifact card */
.artifact-card {
    background: white; border: 1px solid #e2e8f0; border-radius: 12px;
    padding: 16px; margin-bottom: 12px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}

/* Badges */
.badge {
    display:inline-block; padding:3px 10px; border-radius:99px;
    font-size:11px; font-weight:700; margin:2px; letter-spacing:0.3px;
}
.bug_fix         { background:#fee2e2; color:#991b1b; }
.enhancement     { background:#dbeafe; color:#1e40af; }
.breaking_change { background:#fff7ed; color:#c2410c; border: 1px solid #fed7aa; }
.new_feature     { background:#dcfce7; color:#166534; }
.deprecation     { background:#fef9c3; color:#854d0e; }
.security        { background:#f3e8ff; color:#6b21a8; }
.performance     { background:#cffafe; color:#155e75; }
.documentation   { background:#f1f5f9; color:#475569; }
.risk-low        { background:#dcfce7; color:#166534; }
.risk-medium     { background:#fef9c3; color:#854d0e; }
.risk-high       { background:#fee2e2; color:#991b1b; border: 1px solid #fca5a5; }

/* Metric cards */
.metric-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 16px 0; }
.metric-card {
    background: white; border: 1px solid #e2e8f0; border-radius: 12px;
    padding: 16px; text-align: center; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}
.metric-card .value { font-size: 28px; font-weight: 800; color: #1e293b; }
.metric-card .label { font-size: 12px; color: #64748b; margin-top: 2px; font-weight: 500; }

/* Highlight card */
.highlight-card {
    background: linear-gradient(135deg, #eef2ff, #f5f3ff);
    border-left: 4px solid #6366f1; border-radius: 10px;
    padding: 12px 16px; margin-bottom: 8px; font-size: 14px; color: #1e293b;
}

/* Result section */
.result-header {
    background: white; border: 1px solid #e2e8f0; border-radius: 12px;
    padding: 20px 24px; margin-bottom: 16px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}
.summary-line {
    background: #f0fdf4; border-left: 4px solid #22c55e; border-radius: 8px;
    padding: 10px 14px; font-size: 14px; color: #166534;
    margin: 12px 0;
}

/* Action items */
.action-item {
    background: #fff7ed; border-left: 3px solid #f97316;
    border-radius: 6px; padding: 8px 12px; margin: 4px 0;
    font-size: 13px;
}

/* Empty state */
.empty-state {
    background: white; border: 2px dashed #e2e8f0; border-radius: 16px;
    padding: 80px 20px; text-align: center; color: #94a3b8;
}

/* History badge */
.hist-item {
    background: #1e293b; border: 1px solid #334155;
    border-radius: 8px; padding: 8px 12px; margin-bottom: 6px;
    font-size: 12px; color: #94a3b8; cursor: pointer;
}

/* Warning banner */
.breaking-banner {
    background: #fff7ed; border: 1px solid #fed7aa; border-radius: 10px;
    padding: 12px 16px; margin: 8px 0; font-size: 13px; color: #c2410c;
}

/* Char counter */
.char-counter { font-size: 11px; color: #94a3b8; text-align: right; margin-top: 2px; }
.char-counter.warn { color: #f59e0b; }
.char-counter.danger { color: #ef4444; }
</style>
""", unsafe_allow_html=True)

# ── Constants ──────────────────────────────────────────────────────────────────
CATEGORY_LABELS = {
    ChangeCategory.bug_fix:         "🐛 Bug Fix",
    ChangeCategory.enhancement:     "✨ Enhancement",
    ChangeCategory.breaking_change: "⚠️ Breaking Change",
    ChangeCategory.new_feature:     "🚀 New Feature",
    ChangeCategory.deprecation:     "🗑️ Deprecated",
    ChangeCategory.security:        "🔒 Security",
    ChangeCategory.performance:     "⚡ Performance",
    ChangeCategory.documentation:   "📝 Docs",
}
RISK_ICONS  = {"low": "🟢", "medium": "🟡", "high": "🔴"}
RISK_LABELS = {"low": "Low Risk", "medium": "Medium Risk", "high": "High Risk"}
MAX_CHARS   = 3000
WARN_CHARS  = 2000

EXAMPLE_ARTIFACTS = [
    {
        "type": "jira",
        "content": (
            "PROJ-412: Fix infinite redirect loop on session timeout\n\n"
            "Severity: High\n"
            "When a user's JWT expires mid-session, the auth middleware silently fails "
            "to refresh the token and enters an infinite redirect loop to /login. "
            "Affects all users with sessions older than 24h. "
            "Root cause: TokenExpiredError not caught in AuthMiddleware.refresh()."
        ),
    },
    {
        "type": "commit",
        "content": (
            "feat(dashboard): add export to CSV for all report types (#388)\n\n"
            "- Adds CSV export button to Analytics, Revenue, and User reports\n"
            "- Uses streaming response for large datasets (>10k rows)\n"
            "- BREAKING: removes deprecated /api/v1/export endpoint (use /api/v2/export)\n"
            "- Adds rate limiting: 10 exports per user per hour"
        ),
    },
    {
        "type": "pr",
        "content": (
            "PR #501 – Upgrade payment provider SDK from v3 to v4\n\n"
            "Summary: Migrates Stripe integration to SDK v4.\n"
            "Changes:\n"
            "- Webhook signature verification now uses STRIPE_WEBHOOK_SECRET_V2\n"
            "- Checkout latency improved by ~120ms (measured in staging)\n"
            "- Legacy card tokens (tok_*) no longer accepted — use PaymentMethod IDs\n"
            "- All existing subscriptions unaffected\n"
            "Action required: Rotate STRIPE_WEBHOOK_SECRET env var before deployment."
        ),
    },
]

# ── Helpers ────────────────────────────────────────────────────────────────────
def make_artifact(atype: str = "jira", content: str = "") -> dict:
    return {"id": str(uuid.uuid4()), "type": atype, "content": content}

def migrate_artifacts(arts: list) -> list:
    for a in arts:
        if "id" not in a:
            a["id"] = str(uuid.uuid4())
    return arts

def badge(css: str, label: str) -> str:
    return f'<span class="badge {css}">{label}</span>'

def export_combined(r: GenerateResponse) -> str:
    return f"""# Release Notes — v{r.version}
**Date:** {r.release_date} | **Overall Risk:** {r.overall_risk.capitalize()}

{f"> {r.summary_line}" if r.summary_line else ""}

---

## 👤 Customer-Facing Notes

{r.customer_notes}

---

## 🔧 Internal / Support Notes

{r.internal_notes}
"""

# ── Session state ──────────────────────────────────────────────────────────────
defaults = {
    "artifacts": [make_artifact()],
    "result":    None,
    "history":   [],
    "error":     None,
    "generating": False,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v
st.session_state.artifacts = migrate_artifacts(st.session_state.artifacts)

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ⚙️ Configuration")
    st.divider()

    provider = st.radio(
        "AI Provider",
        options=["groq", "ollama", "openai"],
        format_func=lambda x: {
            "groq":   "⚡ Groq (free, fast — recommended)",
            "ollama": "🦙 Ollama (local / hosted)",
            "openai": "☁️ OpenAI GPT-4o",
        }[x],
    )

    api_key      = ""
    ollama_model = OLLAMA_DEFAULT_MODEL

    if provider == "groq":
        env_key = os.getenv("GROQ_API_KEY", "")
        if env_key:
            st.success("Groq API key loaded ✓", icon="🔑")
            api_key = env_key
        else:
            api_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")
            st.caption("Free key at [console.groq.com](https://console.groq.com)")
    elif provider == "openai":
        env_key = os.getenv("OPENAI_API_KEY", "")
        if env_key:
            st.success("API key loaded ✓", icon="🔑")
            api_key = env_key
        else:
            api_key = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
    else:
        ollama_model = st.text_input("Model name", value=OLLAMA_DEFAULT_MODEL, help="Run `ollama list` to see available models")
        st.caption(f"Endpoint: `{OLLAMA_BASE_URL}`")

    st.divider()
    st.markdown("## 📦 Release Info")

    version      = st.text_input("Version", value="1.0.0", placeholder="e.g. 2.4.0")
    release_date = st.date_input("Release Date", value=date.today())

    st.divider()

    # Token estimate — guard against invalid art["type"] values in session state
    filled_arts = [a for a in st.session_state.artifacts if a["content"].strip()]
    if filled_arts:
        try:
            arts_for_est = [
                Artifact(type=ArtifactType(a.get("type", "other")), content=a["content"])
                for a in filled_arts
            ]
            est = estimate_tokens(arts_for_est)
            st.caption(f"~{est:,} input tokens estimated")
        except (ValueError, KeyError):
            pass  # skip estimate on corrupted state

    st.divider()

    # History
    if st.session_state.history:
        st.markdown(f"## 🕓 History ({len(st.session_state.history)})")
        for idx, h in enumerate(st.session_state.history):
            risk_icon = RISK_ICONS[h.overall_risk]
            lbl = f"v{h.version} · {h.release_date} · {risk_icon}"
            if st.button(lbl, key=f"hist_{idx}", use_container_width=True):
                st.session_state.result = h
                st.rerun()
        if st.button("🗑 Clear history", use_container_width=True):
            st.session_state.history = []
            st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════════════════════
st.markdown(f"""
<div class="app-header">
  <div>
    <h1>🚀 Release Notes Generator</h1>
    <p>Convert engineering artifacts into clear, role-specific release notes</p>
  </div>
  <div class="version-badge">v{version} · {release_date}</div>
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# LAYOUT
# ══════════════════════════════════════════════════════════════════════════════
left, right = st.columns([1, 1], gap="large")

# ══════════════════════════════════════════════════════════════════════════════
# LEFT — Input
# ══════════════════════════════════════════════════════════════════════════════
with left:
    # Toolbar
    tc1, tc2, tc3, tc4 = st.columns([3, 1.1, 1.1, 1.1])
    with tc1:
        st.markdown("### 📝 Engineering Artifacts")
    with tc2:
        if st.button("📋 Example", use_container_width=True, help="Load sample artifacts"):
            st.session_state.artifacts = [{**make_artifact(a["type"], a["content"])} for a in EXAMPLE_ARTIFACTS]
            st.session_state.result = None
            st.session_state.error  = None
            st.rerun()
    with tc3:
        if st.button("➕ Add", use_container_width=True, help="Add new artifact"):
            st.session_state.artifacts.append(make_artifact())
            st.rerun()
    with tc4:
        if st.button("🔄 Clear", use_container_width=True, help="Reset all"):
            st.session_state.artifacts = [make_artifact()]
            st.session_state.result = None
            st.session_state.error  = None
            st.rerun()

    TYPE_OPTIONS  = ["jira", "commit", "pr", "other"]
    TYPE_LABELS   = {"jira": "🎫 Jira", "commit": "🔧 Commit", "pr": "🔀 PR", "other": "📄 Other"}
    PLACEHOLDERS  = {
        "jira":   "PROJ-123: Title\n\nDescribe the issue, root cause, and impact...",
        "commit": "fix(auth): short description (#PR)\n\n- Detail 1\n- Detail 2",
        "pr":     "PR #88 – Title\n\nSummary of changes, breaking changes, testing notes...",
        "other":  "Paste any engineering note, changelog entry, or change description...",
    }

    remove_id = None
    for i, art in enumerate(st.session_state.artifacts):
        uid   = art["id"]
        chars = len(art["content"])
        char_cls = "danger" if chars > MAX_CHARS else "warn" if chars > WARN_CHARS else ""

        with st.container(border=True):
            r1c1, r1c2, r1c3 = st.columns([0.4, 2, 0.5])
            with r1c1:
                st.markdown(f"**#{i+1}**")
            with r1c2:
                art["type"] = st.selectbox(
                    "type", TYPE_OPTIONS,
                    index=TYPE_OPTIONS.index(art["type"]) if art.get("type") in TYPE_OPTIONS else 0,
                    format_func=lambda t: TYPE_LABELS[t],
                    key=f"type_{uid}", label_visibility="collapsed",
                )
            with r1c3:
                if len(st.session_state.artifacts) > 1:
                    if st.button("✕ Remove", key=f"rm_{uid}", help="Remove this artifact"):
                        remove_id = uid

            art["content"] = st.text_area(
                "content", value=art["content"],
                height=150, key=f"content_{uid}",
                placeholder=PLACEHOLDERS[art["type"]],
                label_visibility="collapsed",
                max_chars=MAX_CHARS,
            )
            st.markdown(
                f'<div class="char-counter {char_cls}">{chars:,} / {MAX_CHARS:,} chars</div>',
                unsafe_allow_html=True,
            )

    if remove_id:
        st.session_state.artifacts = [a for a in st.session_state.artifacts if a["id"] != remove_id]
        st.rerun()

    st.divider()

    # Status
    n_filled = sum(1 for a in st.session_state.artifacts if a["content"].strip())
    n_total  = len(st.session_state.artifacts)
    if n_filled == 0:
        st.warning("Add content to at least one artifact to generate.", icon="⚠️")
    else:
        st.info(f"**{n_filled}** of **{n_total}** artifact(s) ready to process.", icon="✅")

    if st.session_state.error:
        st.error(f"**Generation failed:** {st.session_state.error}", icon="🚨")
        if st.button("Dismiss error"):
            st.session_state.error = None
            st.rerun()

    generate_clicked = st.button(
        "✨  Generate Release Notes",
        use_container_width=True, type="primary",
        disabled=(n_filled == 0),
    )

# ── Trigger generation ─────────────────────────────────────────────────────────
if generate_clicked:
    artifacts_in = [
        Artifact(type=ArtifactType(a.get("type", "other")), content=a["content"])
        for a in st.session_state.artifacts if a["content"].strip()
    ]
    st.session_state.error = None

    with right:
        model_label = {
                "groq":   f"Groq ({GROQ_DEFAULT_MODEL})",
                "openai": "OpenAI GPT-4o",
                "ollama": f"Ollama ({ollama_model})",
            }.get(provider, provider)
        with st.spinner(f"⏳ Generating with {model_label}…"):
            try:
                result = generate_release_notes(
                    artifacts=artifacts_in,
                    version=version,
                    release_date=release_date.isoformat(),
                    api_key=api_key,
                    provider=provider,
                    ollama_model=ollama_model,
                )
                st.session_state.result  = result
                st.session_state.history = [result] + st.session_state.history[:9]
                st.rerun()
            except Exception as e:
                st.session_state.error  = str(e)
                st.session_state.result = None
                st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
# RIGHT — Output
# ══════════════════════════════════════════════════════════════════════════════
with right:
    r = st.session_state.result

    if r is None:
        st.markdown("""
        <div class="empty-state">
            <div style="font-size:56px">📋</div>
            <div style="font-size:18px; font-weight:700; color:#374151; margin-top:16px;">
                Release notes will appear here
            </div>
            <div style="font-size:13px; color:#94a3b8; margin-top:8px;">
                Fill in your engineering artifacts and click <strong>✨ Generate</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # ── Result header ──────────────────────────────────────────────────
        risk     = r.overall_risk
        risk_b   = badge(f"risk-{risk}", f"{RISK_ICONS[risk]} {RISK_LABELS[risk]}")

        st.markdown(f"""
        <div class="result-header">
            <div style="display:flex; justify-content:space-between; align-items:start; flex-wrap:wrap; gap:8px;">
                <div>
                    <div style="font-size:20px; font-weight:800; color:#1e293b;">
                        Release {r.version}
                    </div>
                    <div style="font-size:13px; color:#64748b; margin-top:2px;">{r.release_date}</div>
                </div>
                <div>{risk_b}</div>
            </div>
            {"<div class='summary-line'>" + r.summary_line + "</div>" if r.summary_line else ""}
        </div>
        """, unsafe_allow_html=True)

        # ── Breaking change banner ─────────────────────────────────────────
        if r.breaking_count > 0:
            st.markdown(f"""
            <div class="breaking-banner">
                ⚠️ <strong>This release contains {r.breaking_count} breaking change(s).</strong>
                Review the Internal / Support tab for required actions before deploying.
            </div>
            """, unsafe_allow_html=True)

        # ── Metrics ────────────────────────────────────────────────────────
        avg_conf = (
            sum(c.confidence for c in r.classifications) / len(r.classifications)
            if r.classifications else 0
        )
        mc1, mc2, mc3, mc4 = st.columns(4)
        mc1.metric("📦 Changes",          len(r.classifications))
        mc2.metric("⚠️ Breaking",          r.breaking_count)
        mc3.metric("🎯 Avg Confidence",    f"{avg_conf*100:.0f}%")
        mc4.metric("🔔 Action Items",      "Yes" if r.has_action_items else "No")

        # ── Highlights ─────────────────────────────────────────────────────
        if r.highlights:
            st.markdown("#### ⭐ Top Highlights")
            for i, h in enumerate(r.highlights[:3], 1):
                st.markdown(
                    f'<div class="highlight-card"><strong>{i}.</strong> {h}</div>',
                    unsafe_allow_html=True,
                )

        st.divider()

        # ── Tabs ───────────────────────────────────────────────────────────
        tabs = st.tabs([
            "👤 Customer", "🔧 Internal", "📊 Breakdown",
            "🌐 HTML Preview", "📥 Export",
        ])

        # ── Tab 1: Customer ────────────────────────────────────────────────
        with tabs[0]:
            st.markdown(r.customer_notes)
            if st.button("📋 Copy Customer Notes", key="copy_cust"):
                st.code(r.customer_notes, language="markdown")

        # ── Tab 2: Internal ────────────────────────────────────────────────
        with tabs[1]:
            st.markdown(r.internal_notes)

            # Action items callout
            all_actions = [
                (c.summary, ai)
                for c in r.classifications
                for ai in c.action_items
            ]
            if all_actions:
                st.divider()
                st.markdown("#### 🔔 Required Actions")
                for change_summary, ai in all_actions:
                    urgency_b = badge(f"risk-{ai.urgency}", f"{RISK_ICONS[ai.urgency]} {ai.urgency.capitalize()}")
                    st.markdown(f"""
                    <div class="action-item">
                        <strong>{ai.owner}</strong> — {ai.action}
                        &nbsp; {urgency_b}
                        <div style="font-size:11px; color:#9a3412; margin-top:2px;">
                            Re: {change_summary}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

            if st.button("📋 Copy Internal Notes", key="copy_int"):
                st.code(r.internal_notes, language="markdown")

        # ── Tab 3: Breakdown ───────────────────────────────────────────────
        with tabs[2]:
            # Summary table
            rows = ""
            for c in r.classifications:
                cat_b  = badge(c.category.value, CATEGORY_LABELS.get(c.category, c.category.value))
                risk_b = badge(f"risk-{c.risk_level}", f"{RISK_ICONS[c.risk_level]} {c.risk_level.capitalize()}")
                pct    = int(c.confidence * 100)
                areas  = ", ".join(c.affected_areas) if c.affected_areas else "—"
                rows  += f"| {c.summary} | {cat_b} | {risk_b} | {pct}% | {areas} |\n"

            st.markdown(
                f"| Change | Category | Risk | Confidence | Affected Areas |\n"
                f"|---|---|---|---|---|\n{rows}",
                unsafe_allow_html=True,
            )
            st.divider()

            # Detailed cards
            for c in r.classifications:
                with st.container(border=True):
                    col_a, col_b = st.columns([3, 1])
                    with col_a:
                        st.markdown(f"**{c.summary}**")
                        st.caption(c.technical_detail)
                        if c.affected_areas:
                            st.markdown(
                                " ".join(badge("documentation", a) for a in c.affected_areas),
                                unsafe_allow_html=True,
                            )
                    with col_b:
                        st.markdown(
                            badge(c.category.value, CATEGORY_LABELS.get(c.category, c.category.value)) +
                            "<br>" +
                            badge(f"risk-{c.risk_level}", f"{RISK_ICONS[c.risk_level]} {c.risk_level.capitalize()}"),
                            unsafe_allow_html=True,
                        )
                    st.progress(c.confidence, text=f"Confidence: {int(c.confidence*100)}%")

                    if c.action_items:
                        for ai in c.action_items:
                            st.markdown(
                                f'<div class="action-item">'
                                f'<strong>{ai.owner}</strong>: {ai.action} '
                                f'{badge(f"risk-{ai.urgency}", RISK_ICONS[ai.urgency] + " " + ai.urgency.capitalize())}'
                                f'</div>',
                                unsafe_allow_html=True,
                            )

        # ── Tab 4: HTML Preview ────────────────────────────────────────────
        with tabs[3]:
            if r.html_notes:
                st.markdown("**Rendered HTML Preview:**")
                st.components.v1.html(r.html_notes, height=500, scrolling=True)
                st.divider()
                if st.button("📋 Copy HTML", key="copy_html"):
                    st.code(r.html_notes, language="html")
            else:
                # Fallback: render markdown as HTML info
                st.info("HTML output was not returned by the model. Showing rendered markdown instead.", icon="ℹ️")
                st.markdown(r.customer_notes)

        # ── Tab 5: Export ──────────────────────────────────────────────────
        with tabs[4]:
            st.markdown("#### 📥 Download Release Notes")
            ec1, ec2, ec3 = st.columns(3)
            with ec1:
                st.download_button(
                    "⬇ Customer (.md)", data=r.customer_notes,
                    file_name=f"v{r.version}-customer.md", mime="text/markdown",
                    use_container_width=True,
                )
            with ec2:
                st.download_button(
                    "⬇ Internal (.md)", data=r.internal_notes,
                    file_name=f"v{r.version}-internal.md", mime="text/markdown",
                    use_container_width=True,
                )
            with ec3:
                st.download_button(
                    "⬇ Combined (.md)", data=export_combined(r),
                    file_name=f"v{r.version}-release-notes.md", mime="text/markdown",
                    use_container_width=True,
                )
            if r.html_notes:
                st.download_button(
                    "⬇ Download HTML", data=r.html_notes,
                    file_name=f"v{r.version}-release-notes.html", mime="text/html",
                    use_container_width=True,
                )

            st.divider()
            with st.expander("🔍 Raw JSON Response"):
                st.code(json.dumps(r.model_dump(), indent=2, default=str), language="json")
