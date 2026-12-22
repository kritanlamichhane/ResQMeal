"""
ShelfLife API Router
====================
Exposes Provider endpoints for the Two-Stage Food Lifecycle:
- Inventory batch registration & listing
- XGBoost + LangGraph spoilage forecast & triage
- Flash Special approval & marketplace publishing (Phase 1 Preventive)
- Food-Safety RAG validation & ResQMeal NGO rescue escalation (Phase 2 Rescue)
- Lifecycle pipeline summary & KPI aggregation
"""

from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_provider
from app.core.database import get_db
from app.models.provider import Provider
from app.schemas.shelflife import (
    ApproveFlashSpecialRequest,
    FlashSpecialResponse,
    ForecastRunRequest,
    ForecastRunResponse,
    InventoryBatchCreate,
    InventoryBatchResponse,
    LifecyclePipelineSummaryResponse,
    RescueEscalationRequest,
    RescueEscalationResponse,
)
from app.services.shelflife_service import ShelfLifeService

router = APIRouter()


@router.get("/batches", response_model=List[InventoryBatchResponse])
def list_inventory_batches(
    provider: Provider = Depends(get_current_provider),
    db: Session = Depends(get_db),
):
    """List all tracked perishable inventory batches for the authenticated provider."""
    return ShelfLifeService.list_batches(db, provider)


@router.post(
    "/batches",
    response_model=InventoryBatchResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_inventory_batch(
    payload: InventoryBatchCreate,
    provider: Provider = Depends(get_current_provider),
    db: Session = Depends(get_db),
):
    """Register a new perishable inventory batch for ShelfLife monitoring."""
    return ShelfLifeService.create_batch(db, provider, payload)


@router.post("/forecast", response_model=ForecastRunResponse)
def run_spoilage_forecast(
    req: ForecastRunRequest,
    provider: Provider = Depends(get_current_provider),
    db: Session = Depends(get_db),
):
    """
    Run XGBoost spoilage prediction and 3-node LangGraph triage across
    active batches, generating Draft Flash Specials (Tier 1) and/or
    Food-Safety validated Rescue Escalations (Tier 2).
    """
    return ShelfLifeService.run_forecast_and_triage(db, provider, req)


@router.post("/specials/{special_id}/approve", response_model=FlashSpecialResponse)
def approve_flash_special(
    special_id: int,
    req: ApproveFlashSpecialRequest,
    provider: Provider = Depends(get_current_provider),
    db: Session = Depends(get_db),
):
    """Approve a DRAFT Flash Special and optionally publish it as a ResQMeal SALE listing."""
    return ShelfLifeService.approve_flash_special(db, provider, special_id, req)


@router.post("/escalate", response_model=RescueEscalationResponse)
def escalate_to_rescue(
    req: RescueEscalationRequest,
    provider: Provider = Depends(get_current_provider),
    db: Session = Depends(get_db),
):
    """
    Validate a batch (or unsold Flash Special) against Food-Safety RAG rules
    and auto-create a ResQMeal DONATION listing if compliant.
    """
    return ShelfLifeService.escalate_batch_to_rescue(db, provider, req)


@router.get("/pipeline-summary", response_model=LifecyclePipelineSummaryResponse)
def get_lifecycle_pipeline_summary(
    provider: Provider = Depends(get_current_provider),
    db: Session = Depends(get_db),
):
    """Return KPIs, inventory batches, Flash Specials, and Rescue Escalations for the UI."""
    return ShelfLifeService.get_pipeline_summary(db, provider)
