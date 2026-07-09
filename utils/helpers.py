"""Utilities."""

import hashlib
import time


def generate_student_id(name: str = "") -> str:
    seed = f"{name}_{time.time()}"
    return "stu_" + hashlib.md5(seed.encode()).hexdigest()[:10]