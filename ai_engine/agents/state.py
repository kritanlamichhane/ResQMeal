"""
LangGraph Shared State for ShelfLife Multi-Agent Pipeline
=========================================================
Defines the typed state dictionary passed between:
1. Inventory Triage Agent
2. Flash Special Agent (Phase 1 Preventive)
3. Rescue Escalation Agent (Phase 2 Rescue)
"""

from typing import List, Optional, TypedDict
from ai_engine.schemas import (
    BatchForecastInput,
    BatchForecastOutput,
    FlashSpecialProposal,
    RescueListingProposal,
)


class ShelfLifeGraphState(TypedDict, total=False):
    """Mutable state carried through the 3-node ShelfLife agent graph."""

    batch_input: BatchForecastInput
    force_rescue_escalation: bool
    forecast: BatchForecastOutput
    triage_tier: str  # "HEALTHY" | "TIER_1_FLASH_SPECIAL" | "TIER_2_RESCUE_ESCALATION"
    triage_reason: str
    flash_special: Optional[FlashSpecialProposal]
    rescue_proposal: Optional[RescueListingProposal]
    execution_trace: List[str]
