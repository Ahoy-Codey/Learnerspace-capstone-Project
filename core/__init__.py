"""Core package.

FIX vs. original:
  * `core/__init__.py` eagerly imported `core.graph`, which imports `agents`,
    which imports `core.llm_factory` -> back into this package while it is
    still initialising. That is a circular import: it only worked because
    app.py happened to import `core.memory_bank` first. Importing `agents`
    first (tests, scripts, a Render one-off job) raised
    "cannot import name 'CoordinatorAgent' from partially initialized module".

    Only leaf modules (no `agents` dependency) are imported eagerly; graph
    helpers are resolved lazily on attribute access.
"""

from .state import StudyBuddyState, QuizQuestion
from .memory_bank import MemoryBank
from .llm_factory import LLMFactory, RateLimiter, invoke_llm_with_rate_limit

__all__ = [
    "create_study_buddy_graph", "run_study_buddy", "get_graph",
    "StudyBuddyState", "QuizQuestion", "MemoryBank",
    "LLMFactory", "RateLimiter", "invoke_llm_with_rate_limit",
]

_LAZY = {"create_study_buddy_graph", "run_study_buddy", "get_graph", "clear_graph_cache"}


def __getattr__(name: str):
    if name in _LAZY:
        from . import graph as _graph
        return getattr(_graph, name)
    raise AttributeError(f"module 'core' has no attribute {name!r}")
