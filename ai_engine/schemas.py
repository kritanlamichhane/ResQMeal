"""
ShelfLife AI Engine Schemas
===========================
Shared Pydantic v2 contracts for ML spoilage forecasting, RAG retrieval,
and multi-agent lifecycle orchestration.
"""

from datetime import datetime
from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field


class BatchForecastInput(BaseModel):
    """Input payload describing an inventory batch and contextual demand signals."""

    batch_id: Optional[int] = Field(default=None, description="Optional DB batch ID")
    item_name: str = Field(..., min_length=1, description="Name of food item or ingredient")
    category: str = Field(..., description="FoodCategory e.g. BAKERY, MEALS, PRODUCE, DAIRY")
    quantity_initial: int = Field(..., gt=0, description="Initial batch quantity")
    quantity_remaining: int = Field(..., ge=0, description="Current unsold quantity")
    retail_price: float = Field(..., gt=0, description="Standard retail price per unit")
    unit_cost: float = Field(default=0.0, ge=0.0, description="Unit cost for margin protection")
    hours_to_expiry: float = Field(..., ge=0.0, description="Remaining hours until expiry")
    storage_temp_c: float = Field(default=4.0, description="Current storage temperature in Celsius")
    day_of_week: int = Field(default=0, ge=0, le=6, description="0=Monday .. 6=Sunday")
    is_holiday: bool = Field(default=False)
    weather_condition: str = Field(default="Clear", description="Clear, Cloudy, Rain, Storm")
    avg_daily_pos_sales: float = Field(
        default=15.0, ge=0.0, description="Historical average daily POS sales velocity"
    )
    allergens: List[str] = Field(default_factory=list)


class MLModelMetrics(BaseModel):
    """Evaluation metrics recorded during ML model training."""

    model_backend: str
    risk_roc_auc: float
    risk_brier_score: float
    unsold_mae: float
    unsold_rmse: float
    unsold_r2: float
    sample_count: int
    trained_at: datetime


class BatchForecastOutput(BaseModel):
    """ML spoilage risk and unsold-units forecast for a single inventory batch."""

    batch_id: Optional[int] = None
    spoilage_risk_score: float = Field(..., ge=0.0, le=1.0, description="Probability of spoilage (0-1)")
    predicted_unsold_units: int = Field(..., ge=0, description="Expected unsold units by expiry")
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    recommended_tier: Literal["HEALTHY", "TIER_1_FLASH_SPECIAL", "TIER_2_RESCUE_ESCALATION"]
    top_risk_factors: List[str] = Field(default_factory=list)
    metrics: Optional[Dict[str, Any]] = None


class RAGDocumentChunk(BaseModel):
    """A single retrieved knowledge-base document with metadata and similarity score."""

    doc_id: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    score: float = Field(default=0.0, ge=0.0, le=1.0)


class RecipeSuggestionResult(BaseModel):
    """Structured recipe, substitution, and allergen context retrieved for Flash Specials."""

    recipes: List[RAGDocumentChunk] = Field(default_factory=list)
    allergen_guidance: List[RAGDocumentChunk] = Field(default_factory=list)


class SafetyValidationResult(BaseModel):
    """Structured food-safety compliance decision from Food-Safety RAG rules."""

    passed: bool
    citations: List[str] = Field(default_factory=list)
    notes: str
    matched_rules: List[RAGDocumentChunk] = Field(default_factory=list)
