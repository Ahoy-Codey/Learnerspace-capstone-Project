"""LangGraph workflow for Study Buddy AI.

FIXES vs. original:
  * `run_study_buddy` called `create_study_buddy_graph()` on EVERY request,
    re-instantiating all five agents and recompiling the graph each time.
    The compiled graph is now cached per MemoryBank instance.
  * Specialist nodes had no error boundary: an exception from a provider
    (rate limit, missing key, model retired) bubbled up as a raw stack trace
    in the UI. Nodes now catch, record `error`, and still produce a
    `final_response`, so `save_memory` and the UI keep working.
  * `subject` from the coordinator is normalised (LLMs return the *string*
    "null" surprisingly often).
"""

import threading
from typing import Any, Callable, Dict, Literal, Optional

from langgraph.graph import StateGraph, END

from core.state import StudyBuddyState
from core.memory_bank import MemoryBank
from agents import (
    CoordinatorAgent, KnowledgeAssessor, ExplainerAgent,
    QuizGenerator, ResourceFinder,
)

_GRAPH_CACHE: Dict[int, Any] = {}
_GRAPH_LOCK = threading.Lock()


def _clean_subject(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"null", "none", "n/a", "unknown"}:
        return None
    return text


def _guarded(node_name: str, fn: Callable[[StudyBuddyState], Dict[str, Any]]):
    """Wrap a node so provider failures become a graceful response."""

    def wrapper(state: StudyBuddyState) -> Dict[str, Any]:
        try:
            return fn(state)
        except Exception as exc:  # noqa: BLE001 - surface any provider error
            msg = str(exc)
            print(f"[{node_name}] error: {msg}")
            return {
                "error": msg,
                "final_response": (
                    "⚠️ I couldn't complete that request right now.\n\n"
                    f"`{node_name}` failed: {msg}\n\n"
                    "Check that the provider API key is set on Render and that "
                    "the configured model is still available."
                ),
                "agent_used": state.get("agent_used") or node_name,
            }

    return wrapper


def create_study_buddy_graph(memory_bank: Optional[MemoryBank] = None):
    """Build and compile the LangGraph workflow."""
    coordinator = CoordinatorAgent()
    assessor = KnowledgeAssessor()
    explainer = ExplainerAgent()
    quiz_gen = QuizGenerator()
    resource_finder = ResourceFinder()
    memory = memory_bank or MemoryBank()

    def load_context(state: StudyBuddyState) -> Dict[str, Any]:
        sid = state.get("student_id") or "default_student"
        profile = memory.get_or_create_student(sid)
        return {"student_id": sid, "student_profile": profile}

    def route(state: StudyBuddyState) -> Dict[str, Any]:
        ctx = memory.get_context_summary(state["student_id"])
        routing = coordinator.route(state["user_query"], ctx)
        return {
            "intent": routing.get("intent", "general"),
            "subject": _clean_subject(routing.get("subject")) or _clean_subject(state.get("subject")),
            "routing_reason": routing.get("routing_reason", "Coordinator routed"),
        }

    def run_assessor(state: StudyBuddyState) -> Dict[str, Any]:
        ctx = memory.get_context_summary(state["student_id"])
        result = assessor.assess(state["user_query"], ctx, state.get("subject"))
        return {
            "assessment": result,
            "final_response": result,
            "agent_used": "🔍 Knowledge Assessor",
            "provider_used": "Cerebras",
        }

    def run_explainer(state: StudyBuddyState) -> Dict[str, Any]:
        ctx = memory.get_context_summary(state["student_id"])
        result = explainer.explain(state["user_query"], ctx, state.get("subject"))
        return {
            "explanation": result,
            "final_response": result,
            "agent_used": "👨‍🏫 Explainer Agent",
            "provider_used": "Groq",
        }

    def run_quiz(state: StudyBuddyState) -> Dict[str, Any]:
        ctx = memory.get_context_summary(state["student_id"])
        topic = state.get("subject") or state["user_query"]
        questions = quiz_gen.generate(topic, num_questions=5, student_context=ctx)
        return {
            "quiz_data": questions,
            "final_response": quiz_gen.format_display(questions),
            "agent_used": "📝 Quiz Generator",
            "provider_used": "Cohere",
        }

    def run_resources(state: StudyBuddyState) -> Dict[str, Any]:
        ctx = memory.get_context_summary(state["student_id"])
        result = resource_finder.find(state["user_query"], state.get("subject"), ctx)
        return {
            "resources": result,
            "final_response": result,
            "agent_used": "🔎 Resource Finder",
            "provider_used": "Mistral",
        }

    def run_general(state: StudyBuddyState) -> Dict[str, Any]:
        ctx = memory.get_context_summary(state["student_id"])
        response = coordinator.general_response(state["user_query"], ctx)
        return {
            "final_response": response,
            "agent_used": "🧠 Coordinator",
            "provider_used": "Gemini",
        }

    def save_memory(state: StudyBuddyState) -> Dict[str, Any]:
        try:
            memory.add_interaction(
                state["student_id"],
                state["user_query"],
                state.get("final_response", ""),
                state.get("agent_used") or "unknown",
                state.get("subject"),
            )
        except Exception as e:  # noqa: BLE001
            print(f"Memory save error: {e}")
        return {}

    def router(state: StudyBuddyState) -> Literal[
        "assessor", "explainer", "quiz_gen", "resource_finder", "general"
    ]:
        mapping = {
            "assess": "assessor",
            "explain": "explainer",
            "quiz": "quiz_gen",
            "resources": "resource_finder",
            "general": "general",
        }
        return mapping.get(state.get("intent") or "general", "general")

    workflow = StateGraph(StudyBuddyState)
    workflow.add_node("load_context", load_context)
    workflow.add_node("coordinator", _guarded("coordinator", route))
    workflow.add_node("assessor", _guarded("assessor", run_assessor))
    workflow.add_node("explainer", _guarded("explainer", run_explainer))
    workflow.add_node("quiz_gen", _guarded("quiz_gen", run_quiz))
    workflow.add_node("resource_finder", _guarded("resource_finder", run_resources))
    workflow.add_node("general", _guarded("general", run_general))
    workflow.add_node("save_memory", save_memory)

    workflow.set_entry_point("load_context")
    workflow.add_edge("load_context", "coordinator")
    workflow.add_conditional_edges("coordinator", router, {
        "assessor": "assessor",
        "explainer": "explainer",
        "quiz_gen": "quiz_gen",
        "resource_finder": "resource_finder",
        "general": "general",
    })
    for n in ["assessor", "explainer", "quiz_gen", "resource_finder", "general"]:
        workflow.add_edge(n, "save_memory")
    workflow.add_edge("save_memory", END)

    return workflow.compile()


def get_graph(memory_bank: Optional[MemoryBank] = None):
    """Return a cached compiled graph for this MemoryBank instance."""
    key = id(memory_bank) if memory_bank is not None else 0
    with _GRAPH_LOCK:
        graph = _GRAPH_CACHE.get(key)
        if graph is None:
            graph = create_study_buddy_graph(memory_bank)
            _GRAPH_CACHE[key] = graph
        return graph


def clear_graph_cache() -> None:
    with _GRAPH_LOCK:
        _GRAPH_CACHE.clear()


def run_study_buddy(query: str, student_id: str, subject: Optional[str] = None,
                    memory_bank: Optional[MemoryBank] = None) -> Dict[str, Any]:
    """Run the full LangGraph workflow."""
    graph = get_graph(memory_bank)
    state: StudyBuddyState = {
        "user_query": query, "student_id": student_id, "subject": _clean_subject(subject),
        "intent": None, "routing_reason": None, "student_profile": None,
        "assessment": None, "explanation": None, "quiz_data": None,
        "resources": None, "final_response": "", "agent_used": None,
        "provider_used": None, "error": None,
    }
    return graph.invoke(state)
