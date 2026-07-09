"""LangGraph workflow for Study Buddy AI."""

from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END

from core.state import StudyBuddyState
from core.memory_bank import MemoryBank
from agents import (
    CoordinatorAgent, KnowledgeAssessor, ExplainerAgent,
    QuizGenerator, ResourceFinder,
)


def create_study_buddy_graph(memory_bank: MemoryBank = None):
    """Build and compile the LangGraph workflow."""
    coordinator = CoordinatorAgent()
    assessor = KnowledgeAssessor()
    explainer = ExplainerAgent()
    quiz_gen = QuizGenerator()
    resource_finder = ResourceFinder()
    memory = memory_bank or MemoryBank()
    
    def load_context(state: StudyBuddyState) -> Dict[str, Any]:
        sid = state.get("student_id", "default_student")
        profile = memory.get_or_create_student(sid)
        return {"student_profile": profile}
    
    def route(state: StudyBuddyState) -> Dict[str, Any]:
        ctx = memory.get_context_summary(state["student_id"])
        routing = coordinator.route(state["user_query"], ctx)
        return {
            "intent": routing["intent"],
            "subject": routing.get("subject") or state.get("subject"),
            "routing_reason": routing["routing_reason"],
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
        result = explainer.explain(
            state["user_query"], ctx, state.get("subject")
        )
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
        result = resource_finder.find(
            state["user_query"], state.get("subject"), ctx
        )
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
                state.get("agent_used", "unknown"),
                state.get("subject"),
            )
        except Exception as e:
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
        return mapping.get(state.get("intent", "general"), "general")
    
    # Build LangGraph
    workflow = StateGraph(StudyBuddyState)
    workflow.add_node("load_context", load_context)
    workflow.add_node("coordinator", route)
    workflow.add_node("assessor", run_assessor)
    workflow.add_node("explainer", run_explainer)
    workflow.add_node("quiz_gen", run_quiz)
    workflow.add_node("resource_finder", run_resources)
    workflow.add_node("general", run_general)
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


def run_study_buddy(query: str, student_id: str, subject: str = None,
                    memory_bank: MemoryBank = None) -> Dict[str, Any]:
    """Run the full LangGraph workflow."""
    graph = create_study_buddy_graph(memory_bank)
    state: StudyBuddyState = {
        "user_query": query, "student_id": student_id, "subject": subject,
        "intent": None, "routing_reason": None, "student_profile": None,
        "assessment": None, "explanation": None, "quiz_data": None,
        "resources": None, "final_response": "", "agent_used": None,
        "provider_used": None, "error": None,
    }
    return graph.invoke(state)