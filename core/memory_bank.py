"""Memory Bank - persistent student storage."""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime


class MemoryBank:
    def __init__(self, storage_path: str = "data/memory_bank.json"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()
    
    def _load(self) -> Dict[str, Any]:
        if self.storage_path.exists():
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {"students": {}}
        return {"students": {}}
    
    def _save(self):
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)
    
    def get_student(self, student_id: str) -> Optional[Dict[str, Any]]:
        return self._data.get("students", {}).get(student_id)
    
    def create_student(self, student_id: str, name: str = "Student",
                       grade_level: str = "General",
                       learning_style: str = "visual") -> Dict[str, Any]:
        profile = {
            "student_id": student_id,
            "name": name,
            "grade_level": grade_level,
            "learning_style": learning_style,
            "subjects": [],
            "strengths": [],
            "weaknesses": [],
            "quiz_history": [],
            "interaction_history": [],
            "created_at": datetime.now().isoformat(),
        }
        self._data.setdefault("students", {})[student_id] = profile
        self._save()
        return profile
    
    def get_or_create_student(self, student_id: str, name: str = "Student") -> Dict[str, Any]:
        student = self.get_student(student_id)
        if not student:
            student = self.create_student(student_id, name)
        return student
    
    def update_student(self, student_id: str, updates: Dict[str, Any]):
        if student_id in self._data.get("students", {}):
            self._data["students"][student_id].update(updates)
            self._save()
    
    def add_interaction(self, student_id: str, query: str, response: str,
                        agent: str, subject: Optional[str] = None):
        student = self.get_or_create_student(student_id)
        student["interaction_history"].append({
            "timestamp": datetime.now().isoformat(),
            "query": query,
            "response": response[:500],
            "agent": agent,
            "subject": subject,
        })
        student["interaction_history"] = student["interaction_history"][-50:]
        self._save()
    
    def add_quiz_result(self, student_id: str, subject: str, topic: str,
                        score: float, total_questions: int,
                        answers: List[Dict[str, Any]]):
        student = self.get_or_create_student(student_id)
        percentage = (score / total_questions * 100) if total_questions > 0 else 0
        record = {
            "timestamp": datetime.now().isoformat(),
            "subject": subject,
            "topic": topic,
            "score": score,
            "total": total_questions,
            "percentage": percentage,
            "answers": answers,
        }
        student["quiz_history"].append(record)
        student["quiz_history"] = student["quiz_history"][-30:]
        
        if subject and subject not in student["subjects"]:
            student["subjects"].append(subject)
        
        if percentage >= 80 and topic not in student["strengths"]:
            student["strengths"].append(topic)
            if topic in student["weaknesses"]:
                student["weaknesses"].remove(topic)
        elif percentage < 60 and topic not in student["weaknesses"]:
            student["weaknesses"].append(topic)
        
        self._save()
    
    def get_context_summary(self, student_id: str) -> str:
        student = self.get_student(student_id)
        if not student:
            return "No prior information about this student."
        parts = [
            f"Student: {student.get('name', 'Unknown')}",
            f"Grade: {student.get('grade_level', 'Unknown')}",
            f"Learning Style: {student.get('learning_style', 'Unknown')}",
        ]
        if student.get("subjects"):
            parts.append(f"Studied Subjects: {', '.join(student['subjects'])}")
        if student.get("strengths"):
            parts.append(f"Strengths: {', '.join(student['strengths'])}")
        if student.get("weaknesses"):
            parts.append(f"Areas to Improve: {', '.join(student['weaknesses'])}")
        recent = student.get("quiz_history", [])[-3:]
        if recent:
            parts.append("\nRecent Quiz Performance:")
            for q in recent:
                parts.append(f"  - {q['topic']}: {q['percentage']:.1f}%")
        return "\n".join(parts)
    
    def get_all_students(self) -> List[Dict[str, Any]]:
        return list(self._data.get("students", {}).values())