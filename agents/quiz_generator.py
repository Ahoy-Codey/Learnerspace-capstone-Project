"""Quiz Generator - powered by COHERE via LangChain."""

import json
import re
from typing import List, Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage
from core.llm_factory import invoke_llm_with_rate_limit


class QuizGenerator:
    """Uses Cohere (command-r-plus) through langchain-cohere."""
    
    AGENT_ID = "quiz_generator"
    
    def __init__(self):
        self.system_prompt = """You are the Quiz Generator for Study Buddy AI.
Create high-quality multiple choice questions that test understanding.

Return ONLY valid JSON in this EXACT format:
{
  "topic": "<topic>",
  "difficulty": "<easy|medium|hard>",
  "questions": [
    {
      "question": "<clear question text>",
      "options": ["<option A>", "<option B>", "<option C>", "<option D>"],
      "correct_answer": "<exact text of correct option>",
      "explanation": "<why this is correct and others are wrong>",
      "difficulty": "<easy|medium|hard>"
    }
  ]
}

Rules:
- Test conceptual understanding, not memorization
- Include plausible distractors (wrong answers)
- Provide clear, unambiguous questions
- correct_answer must EXACTLY match one of the options
- Return ONLY the JSON object, no markdown code fences, no other text"""
    
    def generate(self, topic: str, num_questions: int = 5,
                 difficulty: str = "medium",
                 student_context: str = "") -> List[Dict[str, Any]]:
        prompt = f"""Create a {num_questions}-question multiple choice quiz.

TOPIC: {topic}
DIFFICULTY: {difficulty}
STUDENT CONTEXT: {student_context or "General student"}

Requirements:
- Exactly {num_questions} questions
- Each with exactly 4 options
- Test conceptual understanding
- Detailed explanations for each answer

Return ONLY the JSON object."""
        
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
                data = json.loads(match.group())
                questions = data.get("questions", [])
                valid = []
                for q in questions:
                    if all(k in q for k in ["question", "options", "correct_answer", "explanation"]):
                        if len(q["options"]) >= 2 and q["correct_answer"] in q["options"]:
                            q.setdefault("difficulty", difficulty)
                            valid.append(q)
                return valid[:num_questions]
        except Exception as e:
            print(f"Quiz gen error: {e}")
        
        return self._fallback(topic)
    
    def _fallback(self, topic: str) -> List[Dict[str, Any]]:
        return [{
            "question": f"What is a key concept in {topic}?",
            "options": ["Try again", "Error occurred", "Refresh page", "Contact support"],
            "correct_answer": "Try again",
            "explanation": "Quiz generation failed. Please try again.",
            "difficulty": "easy",
        }]
    
    def format_display(self, questions: List[Dict[str, Any]]) -> str:
        if not questions:
            return "No quiz generated."
        output = "## 📝 Practice Quiz\n\n"
        for i, q in enumerate(questions, 1):
            output += f"### Question {i} ({q.get('difficulty', 'medium')})\n"
            output += f"**{q['question']}**\n\n"
            for j, opt in enumerate(q['options']):
                letter = chr(65 + j)
                output += f"- {letter}. {opt}\n"
            output += f"\n<details><summary>Show Answer</summary>\n\n"
            output += f"**Correct:** {q['correct_answer']}\n\n"
            output += f"**Explanation:** {q['explanation']}\n\n</details>\n\n---\n\n"
        return output