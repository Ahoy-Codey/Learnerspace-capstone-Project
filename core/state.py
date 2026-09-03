"""LangGraph state definitions.

FIX vs. original:
  * Used `typing.TypedDict`. On Python < 3.12 (the Docker image is 3.11)
    pydantic refuses to build schemas from `typing.TypedDict`
    ("Please use typing_extensions.TypedDict"), which breaks
    `graph.get_graph()` / schema introspection and LangGraph tooling.
    `typing_extensions` is already an installed transitive dependency.
"""

from typing import Any, Dict, List, Literal, Optional

from typing_extensions import TypedDict


class QuizQuestion(TypedDict, total=False):
    question: str
    options: List[str]
    correct_answer: str
    explanation: str
    difficulty: str


class StudyBuddyState(TypedDict, total=False):
    user_query: str
    student_id: str
    subject: Optional[str]
    intent: Optional[Literal["assess", "explain", "quiz", "resources", "general"]]
    routing_reason: Optional[str]
    student_profile: Optional[Dict[str, Any]]
    assessment: Optional[str]
    explanation: Optional[str]
    quiz_data: Optional[List[QuizQuestion]]
    resources: Optional[str]
    final_response: str
    agent_used: Optional[str]
    provider_used: Optional[str]
    error: Optional[str]
