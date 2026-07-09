"""LangGraph state definitions."""

from typing import TypedDict, List, Dict, Any, Optional, Literal


class QuizQuestion(TypedDict):
    question: str
    options: List[str]
    correct_answer: str
    explanation: str
    difficulty: str


class StudyBuddyState(TypedDict):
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