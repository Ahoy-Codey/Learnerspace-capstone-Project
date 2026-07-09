"""
Page views for Study Buddy AI.

Uses the new three-pane layout (roster · main · analytics) that reflects
the multi-agent orchestration structure of the product.
"""

import time
import streamlit as st

from ui.components import (
    render_agent_roster,
    render_quick_actions,
    render_routing_ribbon,
    render_response,
    render_empty_state,
    render_thinking,
    render_analytics_panel,
    render_interactive_quiz,
    render_section_label,
)
from ui.theme import get_agent_color, COLORS
from config.settings import get_settings
from core.memory_bank import MemoryBank
from core.graph import run_study_buddy


# Map agent_used string back to agent_id (for roster highlighting)
_AGENT_STRING_TO_ID = {
    "🧠 Coordinator":       "coordinator",
    "🔍 Knowledge Assessor": "knowledge_assessor",
    "👨‍🏫 Explainer Agent":    "explainer",
    "📝 Quiz Generator":     "quiz_generator",
    "🔎 Resource Finder":    "resource_finder",
}


def chat_page(memory_bank: MemoryBank):
    """Main chat page — three-pane layout."""
    student_id = st.session_state.get("student_id", "default_student")
    profile = memory_bank.get_or_create_student(student_id)
    
    # Determine which agent (if any) was last used, for roster highlight
    last_result = st.session_state.get("last_result", {}) or {}
    last_agent_str = last_result.get("agent_used", "")
    active_agent_id = _AGENT_STRING_TO_ID.get(last_agent_str)
    
    # THREE-PANE LAYOUT
    col_roster, col_main, col_analytics = st.columns([1.15, 3, 1.3], gap="large")
    
    # ─── LEFT: Agent Roster ──────────────────────────────────
    with col_roster:
        render_agent_roster(active_agent_id=active_agent_id)
    
    # ─── CENTER: Query + Routing + Response ──────────────────
    with col_main:
        render_section_label("ask")
        
        # Quick action cards (returns a prompt seed if clicked)
        quick_seed = render_quick_actions()
        
        # Query form
        with st.form("query_form", clear_on_submit=False):
            query = st.text_area(
                "Your question",
                value=quick_seed if quick_seed else "",
                height=110,
                placeholder=(
                    "e.g., Explain the difference between mitosis and meiosis · "
                    "Quiz me on Python decorators · What should I study next?"
                ),
                label_visibility="collapsed",
            )
            
            fc1, fc2 = st.columns([3, 1])
            with fc1:
                subject = st.text_input(
                    "Subject",
                    placeholder="Subject (optional) — e.g., Biology, Calculus",
                    label_visibility="collapsed",
                )
            with fc2:
                submit = st.form_submit_button(
                    "Consult →",
                    type="primary",
                    use_container_width=True,
                )
        
        # Handle submission
        if submit and query.strip():
            st.session_state.quiz_answers = {}
            st.session_state.quiz_submitted = False
            st.session_state.quiz_saved = False
            
            # Show thinking state
            thinking_slot = st.empty()
            with thinking_slot.container():
                render_thinking("Coordinator routing · Gemini")
            
            t0 = time.time()
            try:
                result = run_study_buddy(
                    query=query,
                    student_id=student_id,
                    subject=subject if subject else None,
                    memory_bank=memory_bank,
                )
                elapsed_ms = int((time.time() - t0) * 1000)
                result["latency_ms"] = elapsed_ms
                st.session_state.last_result = result
                
                if result.get("quiz_data"):
                    st.session_state.current_quiz = result["quiz_data"]
                    st.session_state.quiz_topic = subject or query
                
                thinking_slot.empty()
                st.rerun()
            
            except Exception as e:
                thinking_slot.empty()
                st.error(f"Error: {e}")
                return
        
        # Display result or empty state
        if st.session_state.get("last_result"):
            result = st.session_state.last_result
            
            # ★ ROUTING RIBBON (signature element)
            agent_str = result.get("agent_used", "Study Buddy")
            provider = (result.get("provider_used") or "gemini").lower()
            agent_id = _AGENT_STRING_TO_ID.get(agent_str, "coordinator")
            model = get_settings().AGENTS[agent_id].model
            
            render_routing_ribbon(
                intent=result.get("intent", "general"),
                agent_name=agent_str,
                provider=provider,
                model=model,
                latency_ms=result.get("latency_ms"),
            )
            
            # Optional: routing reason expander
            with st.expander("routing rationale", expanded=False):
                st.markdown(f"**Intent:** `{result.get('intent', 'N/A')}`")
                st.markdown(f"**Subject:** `{result.get('subject', '—')}`")
                st.markdown(f"**Reason:** {result.get('routing_reason', '—')}")
            
            # Response (quiz or text)
            agent_color = get_agent_color(agent_id)
            if result.get("quiz_data") and st.session_state.get("current_quiz"):
                render_response(
                    f"Practice set generated for **{st.session_state.quiz_topic}**.",
                    agent_color=agent_color,
                )
                render_interactive_quiz(
                    st.session_state.current_quiz, student_id, memory_bank
                )
            else:
                render_response(
                    result.get("final_response", ""),
                    agent_color=agent_color,
                )
        else:
            render_empty_state()
    
    # ─── RIGHT: Analytics ────────────────────────────────────
    with col_analytics:
        render_analytics_panel(profile)


# ============================================================
# PROFILE PAGE
# ============================================================

def profile_page(memory_bank: MemoryBank):
    student_id = st.session_state.get("student_id", "default_student")
    profile = memory_bank.get_or_create_student(student_id)
    
    render_section_label("student profile")
    
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Subjects", len(profile.get("subjects", [])))
    with c2:
        st.metric("Quizzes", len(profile.get("quiz_history", [])))
    with c3:
        qh = profile.get("quiz_history", [])
        avg = sum(q.get("percentage", 0) for q in qh) / len(qh) if qh else 0
        st.metric("Avg Score", f"{avg:.0f}%")
    with c4:
        st.metric("Sessions", len(profile.get("interaction_history", [])))
    
    st.markdown("")
    
    with st.expander("edit profile"):
        with st.form("profile_form"):
            name = st.text_input("Name", value=profile.get("name", ""))
            grades = ["Elementary", "Middle School", "High School",
                      "College", "Graduate", "Professional"]
            current = profile.get("grade_level", "College")
            if current not in grades:
                current = "College"
            grade = st.selectbox("Grade Level", grades, index=grades.index(current))
            
            styles = ["visual", "auditory", "reading", "kinesthetic"]
            current_style = profile.get("learning_style", "visual")
            if current_style not in styles:
                current_style = "visual"
            style = st.selectbox("Learning Style", styles,
                                 index=styles.index(current_style))
            
            if st.form_submit_button("Save", type="primary"):
                memory_bank.update_student(student_id, {
                    "name": name, "grade_level": grade, "learning_style": style,
                })
                st.success("Profile updated.")
                st.rerun()
    
    col_s, col_w = st.columns(2)
    with col_s:
        render_section_label("strengths")
        strengths = profile.get("strengths", [])
        if strengths:
            for s in strengths:
                st.markdown(f"— {s}")
        else:
            st.markdown(
                "<div style='color: var(--muted); font-size: 0.85rem;'>"
                "Complete some quizzes to build this list.</div>",
                unsafe_allow_html=True,
            )
    with col_w:
        render_section_label("areas to improve")
        weaknesses = profile.get("weaknesses", [])
        if weaknesses:
            for w in weaknesses:
                st.markdown(f"— {w}")
        else:
            st.markdown(
                "<div style='color: var(--muted); font-size: 0.85rem;'>"
                "Nothing flagged yet.</div>",
                unsafe_allow_html=True,
            )
    
    render_section_label("quiz history")
    history = profile.get("quiz_history", [])
    if history:
        for q in reversed(history[-10:]):
            with st.expander(f"{q['topic']}  ·  {q['percentage']:.0f}%"):
                st.caption(f"{q['timestamp'][:19].replace('T', ' ')}")
                st.markdown(f"**Subject:** {q['subject']}")
                st.markdown(f"**Score:** {q['score']} / {q['total']}")
    else:
        st.markdown(
            "<div style='color: var(--muted);'>No quiz history yet.</div>",
            unsafe_allow_html=True,
        )


# ============================================================
# ANALYTICS PAGE
# ============================================================

def analytics_page(memory_bank: MemoryBank):
    import pandas as pd
    
    student_id = st.session_state.get("student_id", "default_student")
    profile = memory_bank.get_or_create_student(student_id)
    history = profile.get("quiz_history", [])
    
    render_section_label("learning analytics")
    
    if not history:
        st.markdown("""
        <div class="sb-empty">
            <div class="sb-empty-mark">No data yet.</div>
            <div class="sb-empty-text">
                Take a few quizzes to see trends, subject breakdowns, and progress over time.
            </div>
        </div>
        """, unsafe_allow_html=True)
        return
    
    c1, c2, c3 = st.columns(3)
    avg = sum(q.get("percentage", 0) for q in history) / len(history)
    best = max(q.get("percentage", 0) for q in history)
    with c1:
        st.metric("Total Quizzes", len(history))
    with c2:
        st.metric("Average", f"{avg:.1f}%")
    with c3:
        st.metric("Best Score", f"{best:.1f}%")
    
    df = pd.DataFrame([
        {"Quiz #": i + 1, "Score %": q["percentage"],
         "Topic": q["topic"], "Date": q["timestamp"][:10]}
        for i, q in enumerate(history)
    ])
    
    render_section_label("score trend")
    st.line_chart(df.set_index("Quiz #")["Score %"], height=280)
    
    render_section_label("performance by subject")
    subj_scores = {}
    for q in history:
        s = q.get("subject", "Unknown")
        subj_scores.setdefault(s, []).append(q["percentage"])
    subj_df = pd.DataFrame([
        {"Subject": s, "Average": sum(v) / len(v)}
        for s, v in subj_scores.items()
    ])
    st.bar_chart(subj_df.set_index("Subject"), height=260)
    
    render_section_label("recent activity")
    st.dataframe(df.tail(10), use_container_width=True, hide_index=True)