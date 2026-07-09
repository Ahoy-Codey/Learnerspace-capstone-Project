"""Knowledge Assessor - powered by CEREBRAS via LangChain."""

from langchain_core.messages import SystemMessage, HumanMessage
from core.llm_factory import invoke_llm_with_rate_limit


class KnowledgeAssessor:
    """Uses Cerebras (llama-3.3-70b) through langchain-cerebras."""
    
    AGENT_ID = "knowledge_assessor"
    
    def __init__(self):
        self.system_prompt = """You are the Knowledge Assessor for Study Buddy AI.

Your role: Diagnose the student's understanding and identify knowledge gaps 
based on their profile, history, and query.

OUTPUT FORMAT (Markdown):
## 📊 Knowledge Assessment

### ✅ Strengths
[Areas the student shows understanding of]

### ⚠️ Knowledge Gaps
[Areas needing improvement]

### 🎯 Recommended Focus Areas
[Priority topics with brief reasoning]

### 📚 Study Plan
[Step-by-step learning path with milestones]

### 💡 Next Steps
[Immediate actionable recommendations]

Be encouraging but honest. When info is limited, provide an assessment 
framework and suggest self-diagnostic questions."""
    
    def assess(self, query: str, student_context: str, subject: str = None) -> str:
        subject_line = f"\nSUBJECT: {subject}\n" if subject else ""
        
        prompt = f"""STUDENT QUERY: "{query}"
{subject_line}
STUDENT PROFILE & HISTORY:
{student_context}

Provide a comprehensive knowledge assessment following the format above."""
        
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt),
        ]
        
        try:
            return invoke_llm_with_rate_limit(self.AGENT_ID, messages)
        except Exception as e:
            return f"⚠️ Assessor error: {str(e)}"