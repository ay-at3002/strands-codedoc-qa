"""
Model provider configurations for Strands Agents
"""

import os
from typing import Optional
from enum import Enum

from strands import Agent

# Model providers imported conditionally to handle missing dependencies
try:
    from strands.models.ollama import OllamaModel
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

# Bedrock removed - it was placeholder and doesn't exist
# LiteLLM removed - not used in current implementation

from ..config.settings import settings


class ModelProvider(Enum):
    """Available model providers"""
    OLLAMA = "ollama"
    # Bedrock and LiteLLM removed - not implemented


def get_model_provider(provider: Optional[ModelProvider] = None) -> Agent:
    """
    Get a configured model provider with fallback logic

    Priority: Ollama (local) -> Default Agent (fallback)
    """
    if (provider == ModelProvider.OLLAMA or provider is None) and OLLAMA_AVAILABLE:
        try:
            model = OllamaModel(
                host=settings.ollama_host,
                model_id=settings.ollama_model,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
            )
            return model
        except Exception as e:
            print(f"Ollama not available: {e}")
            if provider == ModelProvider.OLLAMA:
                raise

    # No Bedrock fallback - Bedrock is placeholder and doesn't exist
    # Final fallback - create a basic agent without specific model
    print("Using default agent (Ollama not available)")
    return Agent()


def create_agent_with_fallback(
    name: str,
    system_prompt: str,
    tools: Optional[list] = None,
    provider: Optional[ModelProvider] = None
) -> Agent:
    """
    Create an agent with automatic fallback between model providers
    """
    model = get_model_provider(provider)

    return Agent(
        name=name,
        model=model,
        system_prompt=system_prompt,
        tools=tools or []
    )
