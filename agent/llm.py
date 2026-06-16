"""
Dynamic LLM Provider Configuration for the Data Analyst Agent.

Supports dynamic selection of Gemini, Grok (xAI), OpenRouter, and Anthropic
based on environment variables.
"""

import os
import logging
from typing import Any

logger = logging.getLogger(__name__)

def initialize_llm() -> Any:
    """
    Initializes and returns the appropriate LangChain ChatModel based on the
    configured PROVIDER environment variable.
    """
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    # Read the provider name, standardizing on lowercase.
    # Checks both PROVIDER and LLM_PROVIDER.
    provider = os.getenv("PROVIDER", os.getenv("LLM_PROVIDER", "anthropic")).lower().strip()
    logger.info("Initializing LLM with provider: %s", provider)

    if provider == "gemini":
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as e:
            raise ImportError(
                "langchain-google-genai is required when PROVIDER=gemini. "
                "Please run `pip install langchain-google-genai`."
            ) from e

        # Support both standard GOOGLE_API_KEY and provider-specific GEMINI_API_KEY
        api_key = os.getenv("GEMINI_API_KEY", os.getenv("GOOGLE_API_KEY", ""))
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

        logger.info("Using Gemini model: %s", model)
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=0,
        )

    elif provider in ("grok", "xai"):
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as e:
            raise ImportError(
                "langchain-openai is required when PROVIDER=grok. "
                "Please run `pip install langchain-openai`."
            ) from e

        api_key = os.getenv("GROK_API_KEY", os.getenv("XAI_API_KEY", ""))
        model = os.getenv("GROK_MODEL", os.getenv("XAI_MODEL", "grok-2-1212"))

        logger.info("Using Grok (xAI) model: %s", model)
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url="https://api.x.ai/v1",
            temperature=0,
        )

    elif provider == "openrouter":
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as e:
            raise ImportError(
                "langchain-openai is required when PROVIDER=openrouter. "
                "Please run `pip install langchain-openai`."
            ) from e

        api_key = os.getenv("OPENROUTER_API_KEY", "")
        model = os.getenv("OPENROUTER_MODEL", "openrouter/auto")

        logger.info("Using OpenRouter model: %s", model)
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            temperature=0,
        )

    else:
        # Default or fallback to Anthropic
        try:
            from langchain_anthropic import ChatAnthropic
        except ImportError as e:
            raise ImportError(
                "langchain-anthropic is required when PROVIDER=anthropic. "
                "Please run `pip install langchain-anthropic`."
            ) from e

        model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
        api_key = os.getenv("ANTHROPIC_API_KEY", "")

        logger.info("Using Anthropic model: %s (fallback/default)", model)
        return ChatAnthropic(
            model=model,
            api_key=api_key,
            temperature=0,
            max_tokens=4096,
        )


class LazyLLM:
    """
    A lazy-loaded LLM proxy class that delegates all calls to the underlying ChatModel.
    Ensures environment variables (including those from dotenv) are fully loaded
    before instantiation occurs, and retains compatibility with standard langchain imports.
    """
    def __init__(self) -> None:
        self._llm = None

    @property
    def llm(self) -> Any:
        if self._llm is None:
            self._llm = initialize_llm()
        return self._llm

    def __getattr__(self, name: str) -> Any:
        return getattr(self.llm, name)

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        return self.llm.invoke(*args, **kwargs)


# Shared dynamic LLM proxy instance
llm = LazyLLM()
