"""Multi-provider LLM configuration.

FIXES vs. original:
  * `os.getenv(...)` was used as dataclass *default values*, i.e. evaluated
    once at import time. Env vars set later (Streamlit secrets loader, tests)
    were never picked up. Now resolved lazily via default_factory.
  * `MEMORY_BANK_PATH` existed but nothing read it; MemoryBank() was always
    built with a hard-coded relative path. It is now env-driven so it can be
    pointed at the Render disk mount (/app/data/memory_bank.json).
  * Model ids can be overridden per agent through env vars, so a retired /
    renamed provider model can be swapped without a redeploy of code.
  * Added LLM_TIMEOUT_SECONDS so a hung provider cannot block the Streamlit
    worker forever (free-tier Render kills unresponsive services).
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class AgentConfig:
    """Configuration for an agent."""
    name: str
    emoji: str
    color: str
    description: str
    provider: str
    model: str
    temperature: float
    max_tokens: int
    rpm_limit: int


def _env(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


def _build_agents() -> Dict[str, AgentConfig]:
    return {
        "coordinator": AgentConfig(
            name="Coordinator Agent",
            emoji="🧠",
            color="#5B9BD5",
            description="Routes queries to specialists",
            provider="gemini",
            model=_env("COORDINATOR_MODEL", "gemini-2.5-flash"),
            temperature=0.2,
            max_tokens=1024,
            rpm_limit=int(_env("COORDINATOR_RPM", "15")),
        ),
        "explainer": AgentConfig(
            name="Explainer Agent",
            emoji="👨‍🏫",
            color="#70AD47",
            description="Teaches concepts clearly",
            provider="groq",
            model=_env("EXPLAINER_MODEL", "llama-3.3-70b-versatile"),
            temperature=0.6,
            max_tokens=2048,
            rpm_limit=int(_env("EXPLAINER_RPM", "30")),
        ),
        "knowledge_assessor": AgentConfig(
            name="Knowledge Assessor",
            emoji="🔍",
            color="#5B9BD5",
            description="Diagnoses knowledge gaps",
            provider="cerebras",
            # zai-glm-4.7 is a *preview* model on Cerebras (deprecation announced
            # for 2026-08-17). Override with ASSESSOR_MODEL=gpt-oss-120b if needed.
            model=_env("ASSESSOR_MODEL", "zai-glm-4.7"),
            temperature=0.3,
            max_tokens=1536,
            rpm_limit=int(_env("ASSESSOR_RPM", "30")),
        ),
        "resource_finder": AgentConfig(
            name="Resource Finder",
            emoji="🔎",
            color="#ED7D31",
            description="Suggests learning resources",
            provider="mistral",
            model=_env("RESOURCE_FINDER_MODEL", "mistral-medium-latest"),
            temperature=0.4,
            max_tokens=1536,
            rpm_limit=int(_env("RESOURCE_FINDER_RPM", "60")),
        ),
        "quiz_generator": AgentConfig(
            name="Quiz Generator",
            emoji="📝",
            color="#ED7D31",
            description="Creates practice quizzes",
            provider="cohere",
            model=_env("QUIZ_GENERATOR_MODEL", "command-a-03-2025"),
            temperature=0.7,
            max_tokens=2048,
            rpm_limit=int(_env("QUIZ_GENERATOR_RPM", "20")),
        ),
    }


@dataclass
class Settings:
    """Application settings (resolved lazily from the environment)."""

    GOOGLE_API_KEY: str = field(default_factory=lambda: _env("GOOGLE_API_KEY"))
    GROQ_API_KEY: str = field(default_factory=lambda: _env("GROQ_API_KEY"))
    CEREBRAS_API_KEY: str = field(default_factory=lambda: _env("CEREBRAS_API_KEY"))
    MISTRAL_API_KEY: str = field(default_factory=lambda: _env("MISTRAL_API_KEY"))
    COHERE_API_KEY: str = field(default_factory=lambda: _env("COHERE_API_KEY"))

    # Render disk mount is /app/data -> set MEMORY_BANK_PATH=/app/data/memory_bank.json
    MEMORY_BANK_PATH: str = field(
        default_factory=lambda: _env("MEMORY_BANK_PATH", "data/memory_bank.json")
    )

    LLM_TIMEOUT_SECONDS: int = field(
        default_factory=lambda: int(_env("LLM_TIMEOUT_SECONDS", "60"))
    )

    AGENTS: Dict[str, AgentConfig] = field(default_factory=_build_agents)

    ROUTING_OPTIONS: List[str] = field(
        default_factory=lambda: ["assess", "explain", "quiz", "resources", "general"]
    )

    # Map provider -> env var so the UI / health checks can tell which keys are missing.
    PROVIDER_KEY_ENV: Dict[str, str] = field(default_factory=lambda: {
        "gemini": "GOOGLE_API_KEY",
        "groq": "GROQ_API_KEY",
        "cerebras": "CEREBRAS_API_KEY",
        "mistral": "MISTRAL_API_KEY",
        "cohere": "COHERE_API_KEY",
    })

    def missing_keys(self) -> List[str]:
        """Return the names of provider env vars that are not set."""
        return [env for env in self.PROVIDER_KEY_ENV.values() if not _env(env)]


def get_settings() -> Settings:
    return Settings()
