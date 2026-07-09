"""Factory for creating LangChain LLM instances for each provider."""

import os
import time
from typing import Dict, List
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_cerebras import ChatCerebras
from langchain_mistralai import ChatMistralAI
from langchain_cohere import ChatCohere

from config.settings import get_settings, AgentConfig


class RateLimiter:
    """Simple in-memory rate limiter per provider."""
    _last_calls: Dict[str, List[float]] = {}
    
    @classmethod
    def wait_if_needed(cls, provider: str, rpm_limit: int):
        now = time.time()
        window_start = now - 60
        
        cls._last_calls.setdefault(provider, [])
        cls._last_calls[provider] = [
            t for t in cls._last_calls[provider] if t > window_start
        ]
        
        if len(cls._last_calls[provider]) >= rpm_limit:
            oldest = cls._last_calls[provider][0]
            sleep_time = 60 - (now - oldest) + 0.5
            if sleep_time > 0:
                print(f"⏱️ Rate limit for {provider}. Sleeping {sleep_time:.1f}s...")
                time.sleep(sleep_time)
        
        cls._last_calls[provider].append(time.time())


class LLMFactory:
    """Creates LangChain LLM instances for each configured agent."""
    
    _cache: Dict[str, BaseChatModel] = {}
    
    @classmethod
    def get_llm(cls, agent_id: str) -> BaseChatModel:
        """Get (or create + cache) an LLM instance for an agent."""
        if agent_id in cls._cache:
            return cls._cache[agent_id]
        
        settings = get_settings()
        if agent_id not in settings.AGENTS:
            raise ValueError(f"Unknown agent: {agent_id}")
        
        config = settings.AGENTS[agent_id]
        llm = cls._create_llm(config)
        cls._cache[agent_id] = llm
        return llm
    
    @classmethod
    def clear_cache(cls):
        """Clear the LLM cache (call when API keys change)."""
        cls._cache.clear()
    
    @classmethod
    def _create_llm(cls, config: AgentConfig) -> BaseChatModel:
        """Instantiate the correct LangChain LLM based on provider."""
        provider = config.provider
        
        if provider == "gemini":
            api_key = os.getenv("GOOGLE_API_KEY", "")
            if not api_key:
                raise ValueError("Missing GOOGLE_API_KEY")
            return ChatGoogleGenerativeAI(
                model=config.model,
                google_api_key=api_key,
                temperature=config.temperature,
                max_output_tokens=config.max_tokens,
                convert_system_message_to_human=True,
            )
        
        elif provider == "groq":
            api_key = os.getenv("GROQ_API_KEY", "")
            if not api_key:
                raise ValueError("Missing GROQ_API_KEY")
            return ChatGroq(
                model=config.model,
                groq_api_key=api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        
        elif provider == "cerebras":
            api_key = os.getenv("CEREBRAS_API_KEY", "")
            if not api_key:
                raise ValueError("Missing CEREBRAS_API_KEY")
            return ChatCerebras(
                model=config.model,
                cerebras_api_key=api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        
        elif provider == "mistral":
            api_key = os.getenv("MISTRAL_API_KEY", "")
            if not api_key:
                raise ValueError("Missing MISTRAL_API_KEY")
            return ChatMistralAI(
                model=config.model,
                mistral_api_key=api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        
        elif provider == "cohere":
            api_key = os.getenv("COHERE_API_KEY", "")
            if not api_key:
                raise ValueError("Missing COHERE_API_KEY")
            return ChatCohere(
                model=config.model,
                cohere_api_key=api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        
        else:
            raise ValueError(f"Unknown provider: {provider}")


def invoke_llm_with_rate_limit(agent_id: str, messages):
    """Invoke an agent's LLM with automatic rate limiting."""
    settings = get_settings()
    config = settings.AGENTS[agent_id]
    RateLimiter.wait_if_needed(config.provider, config.rpm_limit)
    
    llm = LLMFactory.get_llm(agent_id)
    response = llm.invoke(messages)
    return response.content