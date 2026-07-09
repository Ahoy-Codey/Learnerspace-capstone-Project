"""Multi-provider LLM configuration."""

import os
from dataclasses import dataclass, field
from typing import Dict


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


@dataclass
class Settings:
    """Application settings."""
    
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    CEREBRAS_API_KEY: str = os.getenv("CEREBRAS_API_KEY", "")
    MISTRAL_API_KEY: str = os.getenv("MISTRAL_API_KEY", "")
    COHERE_API_KEY: str = os.getenv("COHERE_API_KEY", "")
    
    MEMORY_BANK_PATH: str = "data/memory_bank.json"
    
    AGENTS: Dict[str, AgentConfig] = field(default_factory=lambda: {
        "coordinator": AgentConfig(
            name="Coordinator Agent",
            emoji="🧠",
            color="#5B9BD5",
            description="Routes queries to specialists",
            provider="gemini",
            model="gemini-2.5-flash",
            temperature=0.2,
            max_tokens=1024,
            rpm_limit=15,
        ),
        "explainer": AgentConfig(
            name="Explainer Agent",
            emoji="👨‍🏫",
            color="#70AD47",
            description="Teaches concepts clearly",
            provider="groq",
            model="llama-3.3-70b-versatile",
            temperature=0.6,
            max_tokens=2048,
            rpm_limit=30,
        ),
        "knowledge_assessor": AgentConfig(
            name="Knowledge Assessor",
            emoji="🔍",
            color="#5B9BD5",
            description="Diagnoses knowledge gaps",
            provider="cerebras",
            model="zai-glm-4.7",
            temperature=0.3,
            max_tokens=1536,
            rpm_limit=30,
        ),
        "resource_finder": AgentConfig(
            name="Resource Finder",
            emoji="🔎",
            color="#ED7D31",
            description="Suggests learning resources",
            provider="mistral",
            model="mistral-medium-latest",
            temperature=0.4,
            max_tokens=1536,
            rpm_limit=60,
        ),
        "quiz_generator": AgentConfig(
            name="Quiz Generator",
            emoji="📝",
            color="#ED7D31",
            description="Creates practice quizzes",
            provider="cohere",
            model="command-a-03-2025",
            temperature=0.7,
            max_tokens=2048,
            rpm_limit=20,
        ),
    })
    
    ROUTING_OPTIONS = ["assess", "explain", "quiz", "resources", "general"]


def get_settings() -> Settings:
    return Settings()