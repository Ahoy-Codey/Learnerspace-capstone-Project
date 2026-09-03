"""Factory for creating LangChain LLM instances for each provider.

FIXES vs. original:
  * Gemini: removed the deprecated `convert_system_message_to_human=True`
    (Gemini supports system instructions natively) and added
    `thinking_budget=0`. gemini-2.5-flash "thinks" by default and those tokens
    are billed against max_output_tokens; with 1024 tokens the routing JSON
    frequently came back EMPTY, so the Coordinator silently fell back to
    keyword routing on almost every query.
  * Every provider now gets an explicit request timeout + bounded retries so
    a stalled upstream cannot hang the Streamlit script forever (the Render
    health check would then mark the service unhealthy and restart it).
  * RateLimiter was a class-level dict mutated from multiple Streamlit
    sessions/threads with no lock -> race conditions. Now guarded by a Lock,
    and the sleep happens *outside* the lock so other providers are not
    blocked.
  * `response.content` can be a list of content blocks (Gemini / Cohere).
    `invoke_llm_with_rate_limit` now always returns a plain string, which the
    agents' regex/JSON parsing assumes.
  * Uses settings.MEMORY/LLM_TIMEOUT config instead of duplicating os.getenv.
"""

import os
import threading
import time
from typing import Any, Dict, List

from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_cerebras import ChatCerebras
from langchain_mistralai import ChatMistralAI
from langchain_cohere import ChatCohere

from config.settings import get_settings, AgentConfig


class RateLimiter:
    """Thread-safe in-memory sliding-window rate limiter per provider."""

    _last_calls: Dict[str, List[float]] = {}
    _lock = threading.Lock()

    @classmethod
    def wait_if_needed(cls, provider: str, rpm_limit: int) -> None:
        while True:
            with cls._lock:
                now = time.time()
                window_start = now - 60
                calls = [t for t in cls._last_calls.get(provider, []) if t > window_start]
                cls._last_calls[provider] = calls

                if len(calls) < rpm_limit:
                    calls.append(now)
                    return

                sleep_for = 60 - (now - calls[0]) + 0.5

            # Sleep outside the lock so other providers keep flowing.
            if sleep_for > 0:
                print(f"⏱️ Rate limit for {provider}. Sleeping {sleep_for:.1f}s...")
                time.sleep(sleep_for)


class LLMFactory:
    """Creates and caches LangChain chat-model instances for each agent."""

    _cache: Dict[str, BaseChatModel] = {}
    _lock = threading.Lock()

    @classmethod
    def get_llm(cls, agent_id: str) -> BaseChatModel:
        """Get (or create + cache) an LLM instance for an agent."""
        with cls._lock:
            if agent_id in cls._cache:
                return cls._cache[agent_id]

            settings = get_settings()
            if agent_id not in settings.AGENTS:
                raise ValueError(f"Unknown agent: {agent_id}")

            config = settings.AGENTS[agent_id]
            llm = cls._create_llm(config, timeout=settings.LLM_TIMEOUT_SECONDS)
            cls._cache[agent_id] = llm
            return llm

    @classmethod
    def clear_cache(cls) -> None:
        """Clear the LLM cache (call when API keys change)."""
        with cls._lock:
            cls._cache.clear()

    @staticmethod
    def _require_key(env_name: str) -> str:
        api_key = os.getenv(env_name, "").strip()
        if not api_key:
            raise ValueError(
                f"Missing {env_name}. Add it under Render → Environment → "
                "Environment Variables (or in a local .env file)."
            )
        return api_key

    @classmethod
    def _create_llm(cls, config: AgentConfig, timeout: int = 60) -> BaseChatModel:
        """Instantiate the correct LangChain chat model for the provider."""
        provider = config.provider

        if provider == "gemini":
            return ChatGoogleGenerativeAI(
                model=config.model,
                google_api_key=cls._require_key("GOOGLE_API_KEY"),
                temperature=config.temperature,
                max_output_tokens=config.max_tokens,
                # gemini-2.5-* think by default; thinking tokens eat the output
                # budget. Routing/JSON tasks do not need it.
                thinking_budget=0,
                timeout=timeout,
                max_retries=2,
            )

        if provider == "groq":
            return ChatGroq(
                model=config.model,
                groq_api_key=cls._require_key("GROQ_API_KEY"),
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                timeout=timeout,
                max_retries=2,
            )

        if provider == "cerebras":
            return ChatCerebras(
                model=config.model,
                cerebras_api_key=cls._require_key("CEREBRAS_API_KEY"),
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                timeout=timeout,
                max_retries=2,
            )

        if provider == "mistral":
            return ChatMistralAI(
                model=config.model,
                mistral_api_key=cls._require_key("MISTRAL_API_KEY"),
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                timeout=timeout,
                max_retries=2,
            )

        if provider == "cohere":
            return ChatCohere(
                model=config.model,
                cohere_api_key=cls._require_key("COHERE_API_KEY"),
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                timeout_seconds=timeout,
                max_retries=2,
            )

        raise ValueError(f"Unknown provider: {provider}")


def _content_to_text(content: Any) -> str:
    """Normalise LangChain message content (str | list[block]) to a string."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                # Skip provider "thinking"/"reasoning" blocks; keep text.
                if block.get("type") in (None, "text") and block.get("text"):
                    parts.append(str(block["text"]))
        return "".join(parts)
    return str(content)


def invoke_llm_with_rate_limit(agent_id: str, messages) -> str:
    """Invoke an agent's LLM with automatic rate limiting; always returns str."""
    settings = get_settings()
    config = settings.AGENTS[agent_id]
    RateLimiter.wait_if_needed(config.provider, config.rpm_limit)

    llm = LLMFactory.get_llm(agent_id)
    response = llm.invoke(messages)
    text = _content_to_text(getattr(response, "content", response))
    if not text.strip():
        raise RuntimeError(
            f"{config.provider}/{config.model} returned an empty response "
            "(check max_tokens / model availability)."
        )
    return text
