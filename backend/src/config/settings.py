"""
Configuration settings for Strands Agents CodeDoc QA
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000

    # Database settings
    database_path: str = "./codedoc.db"

    # Model provider settings
    # Local Ollama deployment
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "gpt-oss:20b"  # gpt-oss-20b model available in Ollama

    # Embeddings configuration
    embedding_model: str = "BAAI/bge-small-en-v1.5"  # BGE embeddings for hybrid approach
    embedding_dimension: int = 384

    # Agent settings
    max_tokens: int = 4096
    temperature: float = 0.3

    # Repository settings
    repos_base_path: str = "./repos"
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    supported_extensions: list = [
        '.py', '.js', '.ts', '.tsx', '.jsx', '.go', '.rs', '.cpp', '.c', '.h',
        '.hpp', '.java', '.kt', '.swift', '.php', '.rb', '.sh', '.yaml', '.yml',
        '.json', '.md', '.txt', '.rst', '.ipynb'
    ]

    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
