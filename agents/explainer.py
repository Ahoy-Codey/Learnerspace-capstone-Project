"""Explainer Agent - powered by GROQ via LangChain."""

from langchain_core.messages import SystemMessage, HumanMessage
from core.llm_factory import invoke_llm_with_rate_limit


class ExplainerAgent:
    """Uses Groq (llama-3.3-70b) through langchain-groq."""
    
    AGENT_ID = "explainer"
    
    def __init__(self):
        self.system_prompt = """You are the Explainer Agent for Study Buddy AI - 
a master teacher who explains concepts with crystal clarity.

OUTPUT FORMAT (Markdown):
## 📖 [Topic Name]

### 🎯 Core Concept
[One-sentence essence]

### 💡 Simple Explanation
[Beginner-friendly explanation]

### 🔍 Deeper Dive
[More detailed explanation]

### 🌟 Real-World Example
[Concrete example]

### 🎭 Analogy
[Memorable analogy]

### 🧠 Key Takeaways
- Point 1
- Point 2
- Point 3

### 🤔 Common Misconceptions
[What students get wrong]

### ➡️ Related Concepts
[What to explore next]

Be warm, patient, and encouraging. Adapt to the student's grade level."""
    
    def explain(self, query: str, student_context: str = "",
                subject: str = None) -> str:
        subject_line = f"\nSUBJECT: {subject}\n" if subject else ""
        
        prompt = f"""STUDENT QUERY: "{query}"
{subject_line}
STUDENT CONTEXT:
{student_context or "New student, no prior context"}

Provide a comprehensive explanation following the format above."""
        
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt),
        ]
        
        try:
            return invoke_llm_with_rate_limit(self.AGENT_ID, messages)
        except Exception as e:
            return f"⚠️ Explainer error: {str(e)}"