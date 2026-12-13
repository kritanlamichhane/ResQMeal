"""
Rescue Escalation Model (ResQMeal Rescue Phase)
===============================================
Tracks Phase 2 escalations where critically expiring batches (6-12h out) or
unsold Flash Specials are validated against Food-Safety RAG rules and
auto-listed on ResQMeal as DONATION listings for nearby NGOs/shelters.
"""

import enum
from sqlalchemy import Column, Integer, ForeignKey, DateTime, Boolean, Enum, Text, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class EscalationTrigger(str, enum.Enum):
    """Reason a batch was escalated to ResQMeal donation rescue."""
    CRITICAL_EXPIRY_WINDOW = "CRITICAL_EXPIRY_WINDOW"
    UNSOLD_FLASH_SPECIAL = "UNSOLD_FLASH_SPECIAL"
    MANUAL = "MANUAL"


class EscalationStatus(str, enum.Enum):
    """Status of the food-safety check and ResQMeal donation listing."""
    PENDING_REVIEW = "PENDING_REVIEW"
    LISTED_ON_RESQMEAL = "LISTED_ON_RESQMEAL"
    CLAIMED_BY_NGO = "CLAIMED_BY_NGO"
    REJECTED_SAFETY = "REJECTED_SAFETY"


class RescueEscalation(Base):
    """Audit and orchestration record for Phase 2 NGO rescue escalation."""
    __tablename__ = "rescue_escalations"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("inventory_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    flash_special_id = Column(Integer, ForeignKey("flash_specials.id", ondelete="SET NULL"), nullable=True, index=True)
    food_listing_id = Column(Integer, ForeignKey("food_listings.id", ondelete="SET NULL"), nullable=True, index=True)

    safety_check_passed = Column(Boolean, default=False, nullable=False)
    safety_rag_citations = Column(JSON, default=list, nullable=False)
    safety_notes = Column(Text, nullable=True)

    escalated_quantity = Column(Integer, nullable=False)
    trigger_reason = Column(
        Enum(EscalationTrigger),
        default=EscalationTrigger.CRITICAL_EXPIRY_WINDOW,
        nullable=False,
    )
    status = Column(
        Enum(EscalationStatus),
        default=EscalationStatus.PENDING_REVIEW,
        nullable=False,
        index=True,
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    batch = relationship("InventoryBatch", back_populates="rescue_escalations")
    flash_special = relationship("FlashSpecial", back_populates="rescue_escalations")
    food_listing = relationship("FoodListing")
