"""Memory Bank - persistent student storage (JSON file).

FIXES vs. original:
  * The MemoryBank is a `st.cache_resource` singleton shared by EVERY browser
    session, but reads/writes had no lock and `_save()` truncated the file
    before writing. Two concurrent users -> torn/corrupt JSON. Now guarded by
    an RLock and written atomically (tmp file + os.replace).
  * A corrupt file used to be silently replaced by `{"students": {}}` and then
    overwritten on the next save -> permanent data loss. It is now backed up
    to `<file>.corrupt-<timestamp>` first.
  * Default path comes from MEMORY_BANK_PATH (Render disk mount), and the
    parent directory is created even if the disk is mounted empty.
  * `add_interaction` / `add_quiz_result` now tolerate legacy profiles that
    are missing keys (older JSON files) instead of raising KeyError.
  * Added `updated_at` bookkeeping and a `health()` helper for diagnostics.
"""

import json
import os
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

_DEFAULT_PATH = os.getenv("MEMORY_BANK_PATH", "data/memory_bank.json")

_PROFILE_DEFAULTS: Dict[str, Any] = {
    "subjects": [],
    "strengths": [],
    "weaknesses": [],
    "quiz_history": [],
    "interaction_history": [],
}


class MemoryBank:
    def __init__(self, storage_path: Optional[str] = None):
        self.storage_path = Path(storage_path or _DEFAULT_PATH)
        self._lock = threading.RLock()
        self._data: Dict[str, Any] = {"students": {}}
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    # ------------------------------------------------------------------ io
    def _load(self) -> Dict[str, Any]:
        if not self.storage_path.exists():
            return {"students": {}}
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("memory bank root is not an object")
            data.setdefault("students", {})
            return data
        except Exception as exc:  # corrupt / partial file
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup = self.storage_path.with_suffix(f".corrupt-{stamp}.json")
            try:
                os.replace(self.storage_path, backup)
                print(f"⚠️ memory bank unreadable ({exc}); backed up to {backup}")
            except OSError:
                print(f"⚠️ memory bank unreadable ({exc}); starting fresh")
            return {"students": {}}

    def _save(self) -> None:
        """Atomic write: never leaves a half-written file behind."""
        with self._lock:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.storage_path.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.storage_path)

    def _ensure_shape(self, student: Dict[str, Any]) -> Dict[str, Any]:
        for key, default in _PROFILE_DEFAULTS.items():
            if not isinstance(student.get(key), list):
                student[key] = list(default)
        return student

    # ------------------------------------------------------------ students
    def get_student(self, student_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            student = self._data.get("students", {}).get(student_id)
            return self._ensure_shape(student) if student else None

    def create_student(self, student_id: str, name: str = "Student",
                       grade_level: str = "General",
                       learning_style: str = "visual") -> Dict[str, Any]:
        now = datetime.now().isoformat()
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
            "created_at": now,
            "updated_at": now,
        }
        with self._lock:
            self._data.setdefault("students", {})[student_id] = profile
            self._save()
        return profile

    def get_or_create_student(self, student_id: str, name: str = "Student") -> Dict[str, Any]:
        with self._lock:
            student = self.get_student(student_id)
            if not student:
                student = self.create_student(student_id, name)
            return student

    def update_student(self, student_id: str, updates: Dict[str, Any]) -> None:
        with self._lock:
            students = self._data.get("students", {})
            if student_id in students:
                students[student_id].update(updates)
                students[student_id]["updated_at"] = datetime.now().isoformat()
                self._save()

    # --------------------------------------------------------- interactions
    def add_interaction(self, student_id: str, query: str, response: str,
                        agent: str, subject: Optional[str] = None) -> None:
        with self._lock:
            student = self.get_or_create_student(student_id)
            student["interaction_history"].append({
                "timestamp": datetime.now().isoformat(),
                "query": query,
                "response": (response or "")[:500],
                "agent": agent,
                "subject": subject,
            })
            student["interaction_history"] = student["interaction_history"][-50:]
            if subject and subject not in student["subjects"]:
                student["subjects"].append(subject)
            student["updated_at"] = datetime.now().isoformat()
            self._save()

    def add_quiz_result(self, student_id: str, subject: str, topic: str,
                        score: float, total_questions: int,
                        answers: List[Dict[str, Any]]) -> None:
        with self._lock:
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

            if percentage >= 80:
                if topic not in student["strengths"]:
                    student["strengths"].append(topic)
                if topic in student["weaknesses"]:
                    student["weaknesses"].remove(topic)
            elif percentage < 60 and topic not in student["weaknesses"]:
                student["weaknesses"].append(topic)

            student["updated_at"] = datetime.now().isoformat()
            self._save()

    # -------------------------------------------------------------- queries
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
                parts.append(f"  - {q.get('topic', '?')}: {q.get('percentage', 0):.1f}%")
        return "\n".join(parts)

    def get_all_students(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [self._ensure_shape(s) for s in self._data.get("students", {}).values()]

    def health(self) -> Dict[str, Any]:
        """Small diagnostics blob (path, writability, counts)."""
        with self._lock:
            writable = os.access(self.storage_path.parent, os.W_OK)
            return {
                "path": str(self.storage_path.resolve()),
                "exists": self.storage_path.exists(),
                "writable": writable,
                "students": len(self._data.get("students", {})),
            }
