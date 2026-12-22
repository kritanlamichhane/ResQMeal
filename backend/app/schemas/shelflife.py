"""
ShelfLife API Schemas
=====================
Pydantic v2 request and response contracts for the ShelfLife Predictive Food
Waste Prevention & Rescue endpoints (``/api/v1/shelflife/*``).
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.food_listing import FoodCategory
from app.models.inventory_batch import LifecycleStage
from app.models.flash_special import FlashSpecialStatus
from app.models.rescue_escalation import EscalationStatus, EscalationTrigger


class InventoryBatchCreate(BaseModel):
    """Payload to register a new perishable inventory batch for ShelfLife tracking."""

    item_name: str = Field(..., min_length=2, max_length=255)
    sku_code: Optional[str] = Field(default=None, max_length=64)
    category: FoodCategory = FoodCategory.MEALS
    quantity_initial: int = Field(..., gt=0)
    quantity_remaining: Optional[int] = Field(default=None, ge=0)
    unit: str = Field(default="portions", max_length=50)
    unit_cost: float = Field(default=0.0, ge=0.0)
    retail_price: float = Field(..., gt=0.0)
    prepared_at: Optional[datetime] = None
    expires_at: datetime
    storage_temp_c: float = Field(default=4.0)
    allergens: List[str] = Field(default_factory=list)


class InventoryBatchResponse(BaseModel):
    """Serialized InventoryBatch with latest ML spoilage score and lifecycle stage."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    provider_id: int
    item_name: str
    sku_code: Optional[str] = None
    category: FoodCategory
    quantity_initial: int
    quantity_remaining: int
    unit: str
    unit_cost: float
    retail_price: float
    prepared_at: datetime
    expires_at: datetime
    storage_temp_c: float
    allergens: List[str] = Field(default_factory=list)
    spoilage_risk_score: float
    predicted_unsold_units: int
    lifecycle_stage: LifecycleStage
    last_forecast_at: Optional[datetime] = None
    created_at: datetime


class FlashSpecialResponse(BaseModel):
    """Serialized AI-generated Flash Special."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_id: int
    provider_id: int
    listing_id: Optional[int] = None
    special_title: str
    promotional_copy: str
    suggested_recipe_note: Optional[str] = None
    allergen_warnings: List[str] = Field(default_factory=list)
    original_price: float
    dynamic_price: float
    discount_percentage: float
    target_quantity: int
    units_sold: int
    status: FlashSpecialStatus
    valid_until: datetime
    created_at: datetime


class ApproveFlashSpecialRequest(BaseModel):
    """Options when a merchant approves a DRAFT Flash Special."""

    publish_to_marketplace: bool = Field(
        default=True,
        description="When true, automatically creates an ACTIVE SALE FoodListing on ResQMeal.",
    )
    custom_price: Optional[float] = Field(
        default=None, gt=0.0, description="Optional merchant price override."
    )


class RescueEscalationRequest(BaseModel):
    """Request to escalate a batch (or unsold Flash Special) to ResQMeal NGO rescue."""

    batch_id: int
    flash_special_id: Optional[int] = None
    trigger_reason: EscalationTrigger = EscalationTrigger.MANUAL


class RescueEscalationResponse(BaseModel):
    """Serialized Phase 2 Rescue Escalation audit record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_id: int
    flash_special_id: Optional[int] = None
    food_listing_id: Optional[int] = None
    safety_check_passed: bool
    safety_rag_citations: List[str] = Field(default_factory=list)
    safety_notes: Optional[str] = None
    escalated_quantity: int
    trigger_reason: EscalationTrigger
    status: EscalationStatus
    created_at: datetime


class ForecastRunRequest(BaseModel):
    """Contextual signals for running ShelfLife ML + LangGraph triage."""

    batch_id: Optional[int] = Field(
        default=None,
        description="If omitted, runs forecast across all active batches for the provider.",
    )
    weather_condition: str = Field(default="Clear", description="Clear, Cloudy, Rain, Storm")
    is_holiday: bool = Field(default=False)
    auto_escalate_tier2: bool = Field(
        default=True,
        description="Automatically run Food-Safety RAG and list Tier 2 batches on ResQMeal.",
    )


class ForecastBatchResult(BaseModel):
    """Per-batch result returned from a forecast + triage run."""

    batch_id: int
    item_name: str
    spoilage_risk_score: float
    predicted_unsold_units: int
    triage_tier: str
    triage_reason: str
    top_risk_factors: List[str] = Field(default_factory=list)
    flash_special_id: Optional[int] = None
    rescue_escalation_id: Optional[int] = None


class ForecastRunResponse(BaseModel):
    """Aggregate response for POST /api/v1/shelflife/forecast."""

    processed_count: int
    tier1_flagged_count: int
    tier2_escalated_count: int
    results: List[ForecastBatchResult]


class LifecycleKPIs(BaseModel):
    """Top-level financial and sustainability KPIs for the ShelfLife dashboard."""

    revenue_saved: float
    meals_rescued: int
    at_risk_batches: int
    active_flash_specials: int
    rescue_escalations_active: int


class LifecyclePipelineSummaryResponse(BaseModel):
    """Complete snapshot for the Frontend Spoilage Radar and Lifecycle Pipeline."""

    kpis: LifecycleKPIs
    batches: List[InventoryBatchResponse]
    flash_specials: List[FlashSpecialResponse]
    rescue_escalations: List[RescueEscalationResponse]
