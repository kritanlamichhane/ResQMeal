"""
ShelfLife AI Engine Configuration
==================================
Environment-driven configuration using Pydantic Settings with zero hardcoded
machine paths. All artifact and knowledge-base paths resolve relative to
AI_ENGINE_ROOT unless overridden via environment variables.
"""

from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

AI_ENGINE_ROOT = Path(__file__).resolve().parent


class AIEngineSettings(BaseSettings):
    """Configuration for ML artifacts, RAG vector store, and agent thresholds."""

    # Artifact & storage paths (resolved dynamically)
    ML_ARTIFACTS_DIR: Path = AI_ENGINE_ROOT / "ml" / "artifacts"
    CHROMA_PERSIST_DIR: Path = AI_ENGINE_ROOT / "rag" / "chroma_db"
    KNOWLEDGE_BASE_DIR: Path = AI_ENGINE_ROOT / "data" / "knowledge_base"

    # Spoilage & Triage thresholds
    TIER1_MIN_HOURS_TO_EXPIRY: float = 12.0
    TIER1_MAX_HOURS_TO_EXPIRY: float = 48.0
    TIER2_MAX_HOURS_TO_EXPIRY: float = 12.0
    SPOILAGE_RISK_THRESHOLD: float = 0.50

    # Optional external LLM / Embedding keys (deterministic fallbacks work offline)
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(
        env_prefix="SHELFLIFE_",
        env_file=(".env", "backend/.env"),
        extra="ignore",
    )


ai_settings = AIEngineSettings()
