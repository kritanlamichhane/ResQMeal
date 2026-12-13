"""
Flash Special Model (ShelfLife Preventive Phase)
================================================
Represents a dynamically priced, RAG-assisted Flash Special generated for an
at-risk inventory batch (typically 24-48h before expiry) to recover merchant
revenue before donation escalation is needed.
"""

import enum
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, Text, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class FlashSpecialStatus(str, enum.Enum):
    """Approval and lifecycle status of a generated Flash Special."""
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    ACTIVE = "ACTIVE"
    SOLD_OUT = "SOLD_OUT"
    ESCALATED = "ESCALATED"
    EXPIRED = "EXPIRED"


class FlashSpecial(Base):
    """AI-generated Flash Special linked to an InventoryBatch and optionally a FoodListing."""
    __tablename__ = "flash_specials"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("inventory_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id = Column(Integer, ForeignKey("providers.id", ondelete="CASCADE"), nullable=False, index=True)
    listing_id = Column(Integer, ForeignKey("food_listings.id", ondelete="SET NULL"), nullable=True, index=True)

    special_title = Column(String(255), nullable=False)
    promotional_copy = Column(Text, nullable=False)
    suggested_recipe_note = Column(Text, nullable=True)
    allergen_warnings = Column(JSON, default=list, nullable=False)

    original_price = Column(Float, nullable=False)
    dynamic_price = Column(Float, nullable=False)
    discount_percentage = Column(Float, nullable=False)
    target_quantity = Column(Integer, nullable=False)
    units_sold = Column(Integer, default=0, nullable=False)

    status = Column(
        Enum(FlashSpecialStatus),
        default=FlashSpecialStatus.DRAFT,
        nullable=False,
        index=True,
    )
    valid_until = Column(DateTime(timezone=True), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    batch = relationship("InventoryBatch", back_populates="flash_specials")
    provider = relationship("Provider")
    listing = relationship("FoodListing")
    rescue_escalations = relationship("RescueEscalation", back_populates="flash_special")
