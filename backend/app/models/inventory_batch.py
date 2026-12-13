"""
Inventory Batch Model (ShelfLife Phase 1 & 2)
=============================================
Tracks raw or prepared kitchen inventory batches prior to surplus listing.
Each batch flows through the two-stage ShelfLife -> ResQMeal lifecycle:
HEALTHY -> AT_RISK_48H -> FLASH_SPECIAL -> RESCUE_ESCALATED -> CLEARED / EXPIRED.
"""

import enum
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.food_listing import FoodCategory


class LifecycleStage(str, enum.Enum):
    """Lifecycle stages for a tracked inventory batch."""
    HEALTHY = "HEALTHY"
    AT_RISK_48H = "AT_RISK_48H"
    FLASH_SPECIAL = "FLASH_SPECIAL"
    RESCUE_ESCALATED = "RESCUE_ESCALATED"
    CLEARED = "CLEARED"
    EXPIRED = "EXPIRED"


class InventoryBatch(Base):
    """Represents a perishable food/ingredient batch managed by a Provider."""
    __tablename__ = "inventory_batches"

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey("providers.id", ondelete="CASCADE"), nullable=False, index=True)

    item_name = Column(String(255), nullable=False, index=True)
    sku_code = Column(String(64), nullable=True, index=True)
    category = Column(Enum(FoodCategory), default=FoodCategory.MEALS, nullable=False, index=True)

    quantity_initial = Column(Integer, nullable=False)
    quantity_remaining = Column(Integer, nullable=False, index=True)
    unit = Column(String(50), default="portions", nullable=False)

    unit_cost = Column(Float, nullable=False, default=0.0)
    retail_price = Column(Float, nullable=False)

    # Storage & safety metadata used by ML & Food-Safety RAG
    prepared_at = Column(DateTime(timezone=True), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    storage_temp_c = Column(Float, default=4.0, nullable=False)
    allergens = Column(JSON, default=list, nullable=False)

    # Latest ShelfLife ML predictions
    spoilage_risk_score = Column(Float, default=0.0, nullable=False, index=True)
    predicted_unsold_units = Column(Integer, default=0, nullable=False)
    lifecycle_stage = Column(
        Enum(LifecycleStage),
        default=LifecycleStage.HEALTHY,
        nullable=False,
        index=True,
    )
    last_forecast_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    provider = relationship("Provider", back_populates="inventory_batches")
    flash_specials = relationship("FlashSpecial", back_populates="batch", cascade="all, delete-orphan")
    rescue_escalations = relationship("RescueEscalation", back_populates="batch", cascade="all, delete-orphan")
