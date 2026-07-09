"""Coordinator Agent - powered by GEMINI via LangChain."""

import json
import re
from typing import Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from core.llm_factory import invoke_llm_with_rate_limit


class CoordinatorAgent:
    """Uses Gemini through langchain-google-genai."""
    
    AGENT_ID = "coordinator"
    
    def __init__(self):
        self.system_prompt = """You are the Coordinator Agent for Study Buddy AI.

Your job: Analyze the student's query and route it to the correct specialist.

AVAILABLE SPECIALISTS:
1. **assess** - Knowledge Assessor: Diagnoses knowledge gaps and current understanding.
2. **explain** - Explainer Agent: Teaches concepts with examples.
3. **quiz** - Quiz Generator: Creates practice multiple-choice questions.
4. **resources** - Resource Finder: Suggests learning resources (books, courses, videos).
5. **general** - Direct answer: Greetings, thanks, meta-questions about the system.

Respond in EXACT JSON format:
{"intent": "<option>", "subject": "<topic or null>", "reason": "<brief reason>"}

Return ONLY the JSON object, nothing else."""
    
    def route(self, query: str, student_context: str = "") -> Dict[str, Any]:
        ctx = f"\n\nSTUDENT CONTEXT:\n{student_context}\n" if student_context else ""
        prompt = f'STUDENT QUERY: "{query}"{ctx}\nReturn only the JSON.'
        
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt),
        ]
        
        try:
            response = invoke_llm_with_rate_limit(self.AGENT_ID, messages)
            content = response.strip()
            content = re.sub(r'^```(?:json)?\s*', '', content)
            content = re.sub(r'\s*```$', '', content)
            
            match = re.search(r'\{.*\}', content, re.DOTALL)
            if match:
                result = json.loads(match.group())
                intent = result.get("intent", "general")
                if intent not in ["assess", "explain", "quiz", "resources", "general"]:
                    intent = "general"
                return {
                    "intent": intent,
                    "subject": result.get("subject"),
                    "routing_reason": result.get("reason", "Coordinator routed"),
                }
        except Exception as e:
            print(f"Coordinator error: {e}")
        
        return self._fallback(query)
    
    def _fallback(self, query: str) -> Dict[str, Any]:
        q = query.lower()
        if any(w in q for w in ["quiz", "test", "practice", "question"]):
            intent = "quiz"
        elif any(w in q for w in ["resource", "book", "video", "course"]):
            intent = "resources"
        elif any(w in q for w in ["assess", "diagnose", "check my", "level"]):
            intent = "assess"
        elif any(w in q for w in ["what", "how", "why", "explain", "define"]):
            intent = "explain"
        else:
            intent = "general"
        return {"intent": intent, "subject": None, "routing_reason": "Fallback keyword routing"}
    
    def general_response(self, query: str, context: str = "") -> str:
        messages = [
            SystemMessage(content=(
                "You are Study Buddy AI, a friendly educational assistant. "
                "Respond warmly and concisely."
            )),
            HumanMessage(content=f"Context: {context}\n\nQuery: {query}"),
        ]
        try:
            return invoke_llm_with_rate_limit(self.AGENT_ID, messages)
        except Exception as e:
            return f"Hello! I'm Study Buddy AI. How can I help you learn today? (Error: {e})"