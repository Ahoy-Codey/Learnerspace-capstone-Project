"""
UI Components — Study Buddy AI.

Each component is a small, focused function. HTML is used where Streamlit's
native widgets can't achieve the required visual identity; native widgets are
used everywhere else.
"""

import os
import streamlit as st
from typing import List, Dict, Any, Optional
from config.settings import get_settings
from ui.theme import get_agent_color, get_provider_color, COLORS


# ============================================================
# HEADER
# ============================================================

def render_header(student_name: str = "Guest"):
    """Slim brand bar — no gradient banner."""
    st.markdown(f"""
    <div class="sb-header">
        <div class="sb-brand">
            <div class="sb-brand-mark">Study<span>·</span>Buddy</div>
            <div class="sb-brand-tag">multi-agent · orchestrated learning</div>
        </div>
        <div class="sb-brand-tag">student · {student_name}</div>
    </div>
    """, unsafe_allow_html=True)


def render_section_label(text: str):
    """Small-caps section divider with hairline rule."""
    st.markdown(
        f'<div class="sb-section-label">{text}</div>',
        unsafe_allow_html=True,
    )


# ============================================================
# AGENT ROSTER (left column) — signature element part 1
# ============================================================

def render_agent_roster(active_agent_id: Optional[str] = None):
    """
    Render the vertical agent team roster.
    
    Args:
        active_agent_id: If provided, that agent is shown as 'active' (pulsing).
    """
    settings = get_settings()
    render_section_label("agent team")
    
    for agent_id, cfg in settings.AGENTS.items():
        color = get_agent_color(agent_id)
        is_active = active_agent_id == agent_id
        active_class = "is-active" if is_active else ""
        
        st.markdown(f"""
        <div class="sb-agent {active_class}" style="--agent-color: {color};">
            <div class="sb-agent-header">
                <div class="sb-agent-name">
                    <span class="sb-agent-icon">{cfg.emoji}</span>
                    {cfg.name.replace(' Agent', '')}
                </div>
            </div>
            <div class="sb-agent-role">{cfg.description}</div>
            <div class="sb-agent-meta">
                <span class="provider">{cfg.provider}</span>
                <span>{cfg.rpm_limit} rpm</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ============================================================
# QUICK ACTIONS — differentiated icon-forward cards
# ============================================================

# Each action = (id, icon, title, description, color_key, prompt_seed)
QUICK_ACTIONS = [
    ("assess",    "◎",  "Diagnose",   "Find gaps in what I know",
     "amber", "Please assess my current knowledge and suggest what to study"),
    ("explain",   "❋",  "Explain",    "Teach me a concept clearly",
     "sage",  "Explain the concept of "),
    ("quiz",      "◈",  "Practice",   "Quiz me on a topic",
     "rust",  "Give me a quiz on "),
    ("resources", "❖",  "Resources",  "Curated learning material",
     "rust",  "Recommend learning resources for "),
]


def render_quick_actions() -> Optional[str]:
    """
    Render 4 differentiated action cards.
    Returns the prompt seed if any action was clicked, else None.
    """
    render_section_label("quick consults")
    
    cols = st.columns(4, gap="small")
    seed = None
    
    color_map = {
        "amber": COLORS["amber"],
        "sage":  COLORS["sage"],
        "rust":  COLORS["rust"],
    }
    
    for i, (aid, icon, title, desc, color_key, prompt_seed) in enumerate(QUICK_ACTIONS):
        with cols[i]:
            # Render the visual card
            st.markdown(f"""
            <div class="sb-action" style="--action-color: {color_map[color_key]};">
                <div class="sb-action-icon">{icon}</div>
                <div class="sb-action-title">{title}</div>
                <div class="sb-action-desc">{desc}</div>
            </div>
            """, unsafe_allow_html=True)
            # Overlay a real button for the click (styled minimally)
            if st.button(
                f"Use {title}",
                key=f"qa_{aid}",
                use_container_width=True,
            ):
                seed = prompt_seed
    return seed


# ============================================================
# ★ SIGNATURE ELEMENT: ROUTING RIBBON ★
# ============================================================

def render_routing_ribbon(
    intent: str,
    agent_name: str,
    provider: str,
    model: str,
    latency_ms: Optional[int] = None,
):
    """
    Visual representation of the query's path through the system.
    This is the signature element.
    """
    provider_color = get_provider_color(provider)
    latency = f" · {latency_ms}ms" if latency_ms else ""
    
    st.markdown(f"""
    <div class="sb-routing sb-fade-in">
        <div class="sb-routing-node">
            <div class="label">query</div>
            <div class="name">You</div>
            <div class="meta">intent · {intent}</div>
        </div>
        <div class="sb-routing-arrow">→</div>
        <div class="sb-routing-node">
            <div class="label">router</div>
            <div class="name">🧠 Coordinator</div>
            <div class="meta">gemini{latency}</div>
        </div>
        <div class="sb-routing-arrow">→</div>
        <div class="sb-routing-node terminal">
            <div class="label">specialist</div>
            <div class="name">{agent_name}</div>
            <div class="meta" style="color: {provider_color};">{provider} · {model}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# RESPONSE PANEL
# ============================================================

def render_response(response_markdown: str, agent_color: str = COLORS["amber"]):
    """Render agent's response inside a themed container."""
    st.markdown(
        f'<div class="sb-response sb-fade-in" style="--agent-color: {agent_color};">',
        unsafe_allow_html=True,
    )
    st.markdown(response_markdown)
    st.markdown("</div>", unsafe_allow_html=True)


def render_empty_state():
    """Shown before any query — an intentional first impression."""
    st.markdown("""
    <div class="sb-empty">
        <div class="sb-empty-mark">Ask, and be routed.</div>
        <div class="sb-empty-text">
            Your question flows through the Coordinator, which decides which specialist
            answers. You'll see the routing path above the response — every hop, every
            model, every millisecond.
        </div>
        <div class="sb-empty-hint">try a quick consult above, or type below</div>
    </div>
    """, unsafe_allow_html=True)


def render_thinking(stage: str = "Coordinator routing your query"):
    """Loading state during graph execution."""
    st.markdown(f"""
    <div class="sb-thinking sb-fade-in">
        <div class="sb-thinking-dots"><span></span><span></span><span></span></div>
        <div class="sb-thinking-text">{stage}</div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# PROVIDER STATUS — pills, not checkmarks
# ============================================================
    # ============================================================
# ANALYTICS PANEL (right column)
# ============================================================

def render_analytics_panel(profile: Dict[str, Any]):
    """Compact stats + recent activity for the right column."""
    if not profile:
        return
    
    render_section_label("your progress")
    
    quiz_history = profile.get("quiz_history", [])
    quizzes = len(quiz_history)
    interactions = len(profile.get("interaction_history", []))
    subjects = len(profile.get("subjects", []))
    
    avg = 0
    if quiz_history:
        avg = sum(q.get("percentage", 0) for q in quiz_history) / len(quiz_history)
    
    col_a, col_b = st.columns(2)
    with col_a:
        st.metric("Quizzes", quizzes)
        st.metric("Subjects", subjects)
    with col_b:
        st.metric("Avg Score", f"{avg:.0f}%")
        st.metric("Sessions", interactions)
    
    if quiz_history:
        render_section_label("recent quizzes")
        for q in reversed(quiz_history[-4:]):
            pct = q.get("percentage", 0)
            pill_class = "ok" if pct >= 70 else ("info" if pct >= 50 else "err")
            st.markdown(f"""
            <div class="sb-provider-row" style="margin-bottom: 0.35rem;">
                <div class="name" style="font-size: 0.78rem;">{q['topic'][:24]}</div>
                <span class="sb-pill {pill_class}">{pct:.0f}%</span>
            </div>
            """, unsafe_allow_html=True)


# ============================================================
# INTERACTIVE QUIZ
# ============================================================

def render_interactive_quiz(
    questions: List[Dict[str, Any]],
    student_id: str,
    memory_bank,
):
    if not questions:
        st.warning("No quiz questions available.")
        return
    
    render_section_label(f"practice · {len(questions)} questions")
    
    if "quiz_answers" not in st.session_state:
        st.session_state.quiz_answers = {}
    if "quiz_submitted" not in st.session_state:
        st.session_state.quiz_submitted = False
    
    for i, q in enumerate(questions):
        st.markdown(f"""
        <div class="sb-quiz-card">
            <div class="sb-quiz-num">Q{i+1} · {q.get('difficulty', 'medium')}</div>
            <div class="sb-quiz-q">{q['question']}</div>
        </div>
        """, unsafe_allow_html=True)
        
        answer = st.radio(
            "Select an answer",
            q["options"],
            key=f"q_{i}",
            index=None,
            disabled=st.session_state.quiz_submitted,
            label_visibility="collapsed",
        )
        st.session_state.quiz_answers[i] = answer
    
    col_a, col_b = st.columns([1, 4])
    with col_a:
        if not st.session_state.quiz_submitted:
            if st.button("Submit", type="primary", use_container_width=True):
                st.session_state.quiz_submitted = True
                st.rerun()
        else:
            if st.button("New Quiz", use_container_width=True):
                st.session_state.quiz_answers = {}
                st.session_state.quiz_submitted = False
                st.session_state.current_quiz = None
                st.session_state.quiz_saved = False
                st.rerun()
    
    if st.session_state.quiz_submitted:
        score = 0
        results = []
        render_section_label("results")
        
        for i, q in enumerate(questions):
            user_ans = st.session_state.quiz_answers.get(i)
            correct = user_ans == q["correct_answer"]
            if correct:
                score += 1
                st.markdown(f"""
                <div class="sb-quiz-result correct">
                    <div class="sb-quiz-result-label">Q{i+1} · Correct</div>
                    <div><strong>Your answer:</strong> {user_ans}</div>
                    <div style="opacity: 0.85; margin-top: 0.3rem;">{q['explanation']}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="sb-quiz-result wrong">
                    <div class="sb-quiz-result-label">Q{i+1} · Incorrect</div>
                    <div><strong>Your answer:</strong> {user_ans or '—'}</div>
                    <div><strong>Correct:</strong> {q['correct_answer']}</div>
                    <div style="opacity: 0.85; margin-top: 0.3rem;">{q['explanation']}</div>
                </div>
                """, unsafe_allow_html=True)
            results.append({
                "question": q["question"],
                "user_answer": user_ans,
                "correct_answer": q["correct_answer"],
                "is_correct": correct,
            })
        
        pct = (score / len(questions)) * 100
        st.markdown(f"""
        <div class="sb-response" style="margin-top: 1rem; text-align: center;">
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.75rem;
                        color: var(--muted); letter-spacing: 0.15em; text-transform: uppercase;">
                final score
            </div>
            <div style="font-family: 'Fraunces', serif; font-size: 2.5rem;
                        color: var(--amber); font-weight: 600; margin-top: 0.3rem;">
                {score} / {len(questions)}
            </div>
            <div style="color: var(--muted); font-size: 0.9rem;">{pct:.1f}%</div>
        </div>
        """, unsafe_allow_html=True)
        
        if not st.session_state.get("quiz_saved"):
            topic = st.session_state.get("quiz_topic", "General")
            memory_bank.add_quiz_result(
                student_id, topic, topic, score, len(questions), results
            )
            st.session_state.quiz_saved = True