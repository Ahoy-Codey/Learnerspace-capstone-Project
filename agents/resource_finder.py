"""Resource Finder - powered by MISTRAL via LangChain."""

from langchain_core.messages import SystemMessage, HumanMessage
from core.llm_factory import invoke_llm_with_rate_limit


class ResourceFinder:
    """Uses Mistral AI through langchain-mistralai."""
    
    AGENT_ID = "resource_finder"
    
    def __init__(self):
        self.system_prompt = """You are the Resource Finder for Study Buddy AI.

Your role: Recommend the best learning resources for students based on 
your knowledge of well-known educational platforms and content.

OUTPUT FORMAT (Markdown):
## 📚 Recommended Learning Resources

### 🌟 Top Picks
[2-3 best resources with why they're great]

### 📹 Video Content
[Video resources - YouTube channels, courses, etc.]

### 📖 Books & Reading
[Written resources - textbooks, articles, papers]

### 🎓 Online Courses
[Structured courses - Coursera, edX, Khan Academy, MIT OCW, etc.]

### 🛠️ Interactive & Practice
[Interactive tutorials, coding platforms, exercises]

### 💡 Study Tips
[How to use these resources effectively based on student's context]

For each resource:
- **Resource Name** — Brief description
- Difficulty: 🟢 Beginner / 🟡 Intermediate / 🔴 Advanced
- Format: 📹 Video / 📖 Text / 🎓 Course / 🛠️ Interactive

Prioritize FREE resources first. Recommend well-known, reputable sources."""
    
    def find(self, query: str, subject: str = None, 
             student_context: str = "") -> str:
        subject_line = f"\nSUBJECT: {subject}\n" if subject else ""
        
        prompt = f"""STUDENT QUERY: "{query}"
{subject_line}
STUDENT CONTEXT:
{student_context or "General student"}

Recommend learning resources following the format above. Draw from your 
knowledge of established educational platforms (Khan Academy, Coursera, 
edX, MIT OCW, YouTube channels like 3Blue1Brown, freeCodeCamp, etc.)."""
        
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt),
        ]
        
        try:
            return invoke_llm_with_rate_limit(self.AGENT_ID, messages)
        except Exception as e:
            return f"⚠️ Resource Finder error: {str(e)}"