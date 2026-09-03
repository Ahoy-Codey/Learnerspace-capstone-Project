"""
Study Buddy AI — Main application.
Multi-agent orchestration for learning.

FIXES vs. original:
  * MemoryBank is created with settings.MEMORY_BANK_PATH (env-driven) so it
    lands on the Render disk mount instead of a hard-coded relative path.
  * Missing provider API keys are surfaced in the sidebar at startup instead
    of surfacing as a stack trace on the first query.
"""

import os
from typing import Dict
import streamlit as st

# ── 1. Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="Study Buddy · Multi-Agent Learning",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── 2. Load Streamlit secrets → os.environ ──────────────────────
def _load_streamlit_secrets():
    from pathlib import Path
    paths = [
        Path.cwd() / ".streamlit" / "secrets.toml",
        Path.home() / ".streamlit" / "secrets.toml",
    ]
    if not any(p.exists() for p in paths):
        return
    try:
        for key in [
            "GOOGLE_API_KEY", "GROQ_API_KEY", "CEREBRAS_API_KEY",
            "MISTRAL_API_KEY", "COHERE_API_KEY",
        ]:
            val = st.secrets.get(key, "")
            if val and not os.environ.get(key, ""):
                os.environ[key] = val
    except Exception:
        pass

_load_streamlit_secrets()

# ── 3. Imports ──────────────────────────────────────────────────
from ui import (
    load_css,
    render_header,
    render_section_label,
    chat_page,
    profile_page,
    analytics_page,
)
from core.memory_bank import MemoryBank
from config.settings import get_settings
from utils.helpers import generate_student_id

# ── 4. Stylesheet ───────────────────────────────────────────────
st.markdown(load_css(), unsafe_allow_html=True)

# ── 5. Cached resources ─────────────────────────────────────────
@st.cache_resource
def get_memory_bank() -> MemoryBank:
    return MemoryBank(get_settings().MEMORY_BANK_PATH)

memory_bank = get_memory_bank()

# ── 6. Session state ────────────────────────────────────────────
_DEFAULTS: Dict = {
    "student_id":     "demo_student_001",
    "current_quiz":   None,
    "quiz_answers":   {},
    "quiz_submitted": False,
    "quiz_saved":     False,
    "last_result":    None,
}
for _k, _v in _DEFAULTS.items():
    st.session_state.setdefault(_k, _v)


# ── 7. Sidebar ──────────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:

        # Brand
        st.markdown("""
        <div style="padding:0.5rem 0 1rem;
                    border-bottom:1px solid var(--border);">
            <div style="font-family:'Fraunces',serif; font-size:1.15rem;
                        font-weight:600; letter-spacing:-0.01em;">
                Study<span style="color:var(--amber);">·</span>Buddy
            </div>
            <div style="font-family:'JetBrains Mono',monospace;
                        font-size:0.65rem; color:var(--muted);
                        text-transform:uppercase; letter-spacing:0.12em;
                        margin-top:0.2rem;">
                multi-agent · orchestrated learning
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Student selector
        render_section_label("student")
        students = memory_bank.get_all_students()
        options = ["+ new student"] + [
            f"{s.get('name', 'Unknown')} · {s['student_id'][-6:]}"
            for s in students
        ]
        selected = st.selectbox(
            "Active student",
            options,
            label_visibility="collapsed",
        )

        if selected == "+ new student":
            with st.form("new_student", clear_on_submit=True):
                new_name = st.text_input(
                    "Name", placeholder="e.g., Alex"
                )
                if st.form_submit_button(
                    "Create",
                    type="primary",
                    use_container_width=True,
                ):
                    if new_name.strip():
                        new_id = generate_student_id(new_name)
                        memory_bank.create_student(
                            new_id, name=new_name.strip()
                        )
                        st.session_state.student_id = new_id
                        st.rerun()
        else:
            for s in students:
                if s["student_id"][-6:] in selected:
                    st.session_state.student_id = s["student_id"]
                    break

        # Deployment diagnostics (missing keys / storage)
        missing = get_settings().missing_keys()
        if missing:
            st.warning(
                "Missing API keys: " + ", ".join(f"`{k}`" for k in missing)
                + ". Add them in Render → Environment.",
                icon="🔑",
            )

        # Footer
        st.markdown("---")
        st.markdown("""
        <div style="font-family:'JetBrains Mono',monospace;
                    font-size:0.65rem; color:var(--dim);
                    line-height:1.8; letter-spacing:0.05em;">
            5 providers · 5 agents<br>
            langchain · langgraph<br>
            v1.0 · study-buddy-ai
        </div>
        """, unsafe_allow_html=True)


# ── 8. Main ─────────────────────────────────────────────────────
def main():
    render_sidebar()
    profile = memory_bank.get_or_create_student(
        st.session_state.student_id
    )
    render_header(student_name=profile.get("name", "Guest"))

    tab1, tab2, tab3 = st.tabs(["Consult", "Profile", "Analytics"])
    with tab1:
        chat_page(memory_bank)
    with tab2:
        profile_page(memory_bank)
    with tab3:
        analytics_page(memory_bank)


if __name__ == "__main__":
    main()
