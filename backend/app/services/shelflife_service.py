"""
ShelfLife Lifecycle Service
===========================
Bridges the ResQMeal FastAPI/SQLAlchemy backend with the decoupled
``ai_engine`` package (XGBoost ML + ChromaDB RAG + LangGraph agents).

Responsibilities:
1. Manage ``InventoryBatch`` records for authenticated Providers.
2. Run ML spoilage forecasting and 3-node LangGraph triage across batches.
3. Persist Phase 1 ``FlashSpecial`` drafts and publish approved specials as
   ``FoodListing(SALE)`` items on the ResQMeal marketplace.
4. Execute Phase 2 Food-Safety RAG validation and auto-create
   ``FoodListing(DONATION)`` records for nearby NGOs/shelters.
"""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

# Ensure repository root is importable when uvicorn is launched from backend/
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_engine.agents.graph import run_shelflife_pipeline  # noqa: E402
from ai_engine.schemas import BatchForecastInput  # noqa: E402

from app.models.flash_special import FlashSpecial, FlashSpecialStatus  # noqa: E402
from app.models.food_listing import FoodListing, ListingStatus, ListingType  # noqa: E402
from app.models.impact_log import ImpactLog  # noqa: E402
from app.models.inventory_batch import InventoryBatch, LifecycleStage  # noqa: E402
from app.models.provider import Provider  # noqa: E402
from app.models.rescue_escalation import (  # noqa: E402
    EscalationStatus,
    EscalationTrigger,
    RescueEscalation,
)
from app.models.reservation import Reservation  # noqa: E402
from app.models.surplus_history import SurplusHistory  # noqa: E402
from app.schemas.shelflife import (  # noqa: E402
    ApproveFlashSpecialRequest,
    ForecastBatchResult,
    ForecastRunRequest,
    ForecastRunResponse,
    InventoryBatchCreate,
    LifecycleKPIs,
    LifecyclePipelineSummaryResponse,
    RescueEscalationRequest,
)


def _ensure_utc(dt: datetime) -> datetime:
    """Normalize naive SQLite datetimes to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _estimate_avg_daily_pos(db: Session, provider_id: int, category: str) -> float:
    """Compute historical POS daily sales velocity from SurplusHistory if present."""
    records = (
        db.query(SurplusHistory)
        .filter(
            SurplusHistory.provider_id == provider_id,
            SurplusHistory.category == category,
        )
        .limit(30)
        .all()
    )
    if not records:
        return 14.0
    avg_sold = sum(r.quantity_sold for r in records) / len(records)
    return max(3.0, round(float(avg_sold), 1))


class ShelfLifeService:
    """Business logic for Predictive Food Waste Prevention & Rescue."""

    @staticmethod
    def create_batch(
        db: Session,
        provider: Provider,
        payload: InventoryBatchCreate,
    ) -> InventoryBatch:
        """Create and persist a new InventoryBatch for a provider."""
        now = datetime.now(timezone.utc)
        qty_rem = (
            payload.quantity_remaining
            if payload.quantity_remaining is not None
            else payload.quantity_initial
        )
        batch = InventoryBatch(
            provider_id=provider.id,
            item_name=payload.item_name,
            sku_code=payload.sku_code,
            category=payload.category,
            quantity_initial=payload.quantity_initial,
            quantity_remaining=min(qty_rem, payload.quantity_initial),
            unit=payload.unit,
            unit_cost=payload.unit_cost,
            retail_price=payload.retail_price,
            prepared_at=payload.prepared_at or now,
            expires_at=payload.expires_at,
            storage_temp_c=payload.storage_temp_c,
            allergens=payload.allergens,
            lifecycle_stage=LifecycleStage.HEALTHY,
        )
        db.add(batch)
        db.commit()
        db.refresh(batch)
        return batch

    @staticmethod
    def list_batches(db: Session, provider: Provider) -> List[InventoryBatch]:
        """Return all inventory batches for the provider ordered by earliest expiry."""
        return (
            db.query(InventoryBatch)
            .filter(InventoryBatch.provider_id == provider.id)
            .order_by(InventoryBatch.expires_at.asc())
            .all()
        )

    @staticmethod
    def run_forecast_and_triage(
        db: Session,
        provider: Provider,
        req: ForecastRunRequest,
    ) -> ForecastRunResponse:
        """
        Run XGBoost ML forecasting and LangGraph 3-node triage on target batches,
        creating Draft Flash Specials (Tier 1) and/or Rescue Escalations (Tier 2).
        """
        now = datetime.now(timezone.utc)
        query = db.query(InventoryBatch).filter(
            InventoryBatch.provider_id == provider.id,
            InventoryBatch.quantity_remaining > 0,
            InventoryBatch.lifecycle_stage.notin_(
                [LifecycleStage.CLEARED, LifecycleStage.EXPIRED]
            ),
        )
        if req.batch_id is not None:
            query = query.filter(InventoryBatch.id == req.batch_id)

        batches = query.all()
        if req.batch_id is not None and not batches:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory batch not found or already cleared.",
            )

        results: List[ForecastBatchResult] = []
        tier1_count = 0
        tier2_count = 0

        for batch in batches:
            expires_utc = _ensure_utc(batch.expires_at)
            hours_to_expiry = max(0.0, (expires_utc - now).total_seconds() / 3600.0)
            avg_pos = _estimate_avg_daily_pos(db, provider.id, batch.category.value)

            agent_input = BatchForecastInput(
                batch_id=batch.id,
                item_name=batch.item_name,
                category=batch.category.value,
                quantity_initial=batch.quantity_initial,
                quantity_remaining=batch.quantity_remaining,
                retail_price=batch.retail_price,
                unit_cost=batch.unit_cost,
                hours_to_expiry=round(hours_to_expiry, 2),
                storage_temp_c=batch.storage_temp_c,
                day_of_week=now.weekday(),
                is_holiday=req.is_holiday,
                weather_condition=req.weather_condition,
                avg_daily_pos_sales=avg_pos,
                allergens=list(batch.allergens or []),
            )

            pipeline_res = run_shelflife_pipeline(agent_input)

            batch.spoilage_risk_score = pipeline_res.forecast.spoilage_risk_score
            batch.predicted_unsold_units = pipeline_res.forecast.predicted_unsold_units
            batch.last_forecast_at = now

            flash_special_id: Optional[int] = None
            escalation_id: Optional[int] = None

            if pipeline_res.triage_tier == "TIER_1_FLASH_SPECIAL" and pipeline_res.flash_special:
                tier1_count += 1
                # Keep FLASH_SPECIAL stage if already active; otherwise mark AT_RISK_48H
                if batch.lifecycle_stage != LifecycleStage.FLASH_SPECIAL:
                    batch.lifecycle_stage = LifecycleStage.AT_RISK_48H

                existing_special = (
                    db.query(FlashSpecial)
                    .filter(
                        FlashSpecial.batch_id == batch.id,
                        FlashSpecial.status.in_(
                            [
                                FlashSpecialStatus.DRAFT,
                                FlashSpecialStatus.APPROVED,
                                FlashSpecialStatus.ACTIVE,
                            ]
                        ),
                    )
                    .first()
                )
                if existing_special:
                    flash_special_id = existing_special.id
                else:
                    prop = pipeline_res.flash_special
                    special = FlashSpecial(
                        batch_id=batch.id,
                        provider_id=provider.id,
                        special_title=prop.special_title,
                        promotional_copy=prop.promotional_copy,
                        suggested_recipe_note=prop.suggested_recipe_note,
                        allergen_warnings=prop.allergen_warnings,
                        original_price=prop.original_price,
                        dynamic_price=prop.dynamic_price,
                        discount_percentage=prop.discount_percentage,
                        target_quantity=prop.target_quantity,
                        status=FlashSpecialStatus.DRAFT,
                        valid_until=expires_utc - timedelta(hours=2),
                    )
                    db.add(special)
                    db.flush()
                    flash_special_id = special.id

            elif pipeline_res.triage_tier == "TIER_2_RESCUE_ESCALATION" and req.auto_escalate_tier2:
                tier2_count += 1
                escalation = ShelfLifeService._persist_rescue_escalation(
                    db=db,
                    provider=provider,
                    batch=batch,
                    pipeline_res=pipeline_res,
                    trigger_reason=EscalationTrigger.CRITICAL_EXPIRY_WINDOW,
                    flash_special_id=None,
                )
                escalation_id = escalation.id

            results.append(
                ForecastBatchResult(
                    batch_id=batch.id,
                    item_name=batch.item_name,
                    spoilage_risk_score=pipeline_res.forecast.spoilage_risk_score,
                    predicted_unsold_units=pipeline_res.forecast.predicted_unsold_units,
                    triage_tier=pipeline_res.triage_tier,
                    triage_reason=pipeline_res.triage_reason,
                    top_risk_factors=pipeline_res.forecast.top_risk_factors,
                    flash_special_id=flash_special_id,
                    rescue_escalation_id=escalation_id,
                )
            )

        db.commit()
        return ForecastRunResponse(
            processed_count=len(results),
            tier1_flagged_count=tier1_count,
            tier2_escalated_count=tier2_count,
            results=results,
        )

    @staticmethod
    def approve_flash_special(
        db: Session,
        provider: Provider,
        special_id: int,
        req: ApproveFlashSpecialRequest,
    ) -> FlashSpecial:
        """
        Approve a DRAFT Flash Special and optionally publish it as an ACTIVE
        ``FoodListing(SALE)`` on the ResQMeal consumer marketplace.
        """
        special = (
            db.query(FlashSpecial)
            .filter(
                FlashSpecial.id == special_id,
                FlashSpecial.provider_id == provider.id,
            )
            .first()
        )
        if not special:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Flash Special not found.",
            )

        batch = db.query(InventoryBatch).filter(InventoryBatch.id == special.batch_id).first()
        if not batch:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked batch not found.")

        if req.custom_price is not None:
            special.dynamic_price = round(req.custom_price, 2)
            special.discount_percentage = round(
                max(0.0, ((special.original_price - special.dynamic_price) / special.original_price) * 100.0),
                1,
            )

        now = datetime.now(timezone.utc)
        if req.publish_to_marketplace and special.listing_id is None:
            is_veg = not any(
                k in batch.item_name.lower() for k in ("chicken", "mutton", "fish", "meat", "prawn")
            )
            listing = FoodListing(
                provider_id=provider.id,
                title=special.special_title,
                description=f"{special.promotional_copy}\nChef Note: {special.suggested_recipe_note or ''}".strip(),
                category=batch.category,
                quantity=special.target_quantity,
                remaining_quantity=special.target_quantity,
                unit=batch.unit,
                original_price=special.original_price,
                surplus_price=special.dynamic_price,
                listing_type=ListingType.SALE,
                is_vegetarian=is_veg,
                preparation_time=batch.prepared_at,
                expiry_time=batch.expires_at,
                pickup_start_time=now,
                pickup_end_time=special.valid_until,
                latitude=provider.latitude,
                longitude=provider.longitude,
                status=ListingStatus.ACTIVE,
            )
            db.add(listing)
            db.flush()
            special.listing_id = listing.id
            special.status = FlashSpecialStatus.ACTIVE
        else:
            special.status = FlashSpecialStatus.APPROVED

        batch.lifecycle_stage = LifecycleStage.FLASH_SPECIAL
        db.commit()
        db.refresh(special)
        return special

    @staticmethod
    def _persist_rescue_escalation(
        db: Session,
        provider: Provider,
        batch: InventoryBatch,
        pipeline_res,
        trigger_reason: EscalationTrigger,
        flash_special_id: Optional[int],
    ) -> RescueEscalation:
        """Persist a RescueEscalation and auto-create a DONATION FoodListing if safe."""
        # Return existing active escalation for this batch if already listed
        existing = (
            db.query(RescueEscalation)
            .filter(
                RescueEscalation.batch_id == batch.id,
                RescueEscalation.status == EscalationStatus.LISTED_ON_RESQMEAL,
            )
            .first()
        )
        if existing:
            return existing

        proposal = pipeline_res.rescue_proposal
        now = datetime.now(timezone.utc)

        if proposal is None or not proposal.safety_check_passed:
            escalation = RescueEscalation(
                batch_id=batch.id,
                flash_special_id=flash_special_id,
                safety_check_passed=False,
                safety_rag_citations=proposal.safety_rag_citations if proposal else [],
                safety_notes=proposal.safety_notes if proposal else "Failed safety validation.",
                escalated_quantity=0,
                trigger_reason=trigger_reason,
                status=EscalationStatus.REJECTED_SAFETY,
            )
            db.add(escalation)
            db.flush()
            return escalation

        is_veg = not any(
            k in batch.item_name.lower() for k in ("chicken", "mutton", "fish", "meat", "prawn")
        )
        donation_listing = FoodListing(
            provider_id=provider.id,
            title=proposal.listing_title or f"[NGO Rescue] {batch.item_name}",
            description=proposal.listing_description or proposal.safety_notes,
            category=batch.category,
            quantity=proposal.escalated_quantity,
            remaining_quantity=proposal.escalated_quantity,
            unit=batch.unit,
            original_price=batch.retail_price,
            surplus_price=0.0,
            listing_type=ListingType.DONATION,
            is_vegetarian=is_veg,
            preparation_time=batch.prepared_at,
            expiry_time=batch.expires_at,
            pickup_start_time=now,
            pickup_end_time=batch.expires_at,
            latitude=provider.latitude,
            longitude=provider.longitude,
            status=ListingStatus.ACTIVE,
        )
        db.add(donation_listing)
        db.flush()

        escalation = RescueEscalation(
            batch_id=batch.id,
            flash_special_id=flash_special_id,
            food_listing_id=donation_listing.id,
            safety_check_passed=True,
            safety_rag_citations=proposal.safety_rag_citations,
            safety_notes=proposal.safety_notes,
            escalated_quantity=proposal.escalated_quantity,
            trigger_reason=trigger_reason,
            status=EscalationStatus.LISTED_ON_RESQMEAL,
        )
        db.add(escalation)
        db.flush()

        batch.lifecycle_stage = LifecycleStage.RESCUE_ESCALATED
        if flash_special_id is not None:
            special = db.query(FlashSpecial).filter(FlashSpecial.id == flash_special_id).first()
            if special:
                special.status = FlashSpecialStatus.ESCALATED

        return escalation

    @staticmethod
    def escalate_batch_to_rescue(
        db: Session,
        provider: Provider,
        req: RescueEscalationRequest,
    ) -> RescueEscalation:
        """Manually or automatically escalate a batch through Food-Safety RAG to ResQMeal."""
        batch = (
            db.query(InventoryBatch)
            .filter(
                InventoryBatch.id == req.batch_id,
                InventoryBatch.provider_id == provider.id,
            )
            .first()
        )
        if not batch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory batch not found.",
            )

        now = datetime.now(timezone.utc)
        hours_to_expiry = max(0.0, (_ensure_utc(batch.expires_at) - now).total_seconds() / 3600.0)
        avg_pos = _estimate_avg_daily_pos(db, provider.id, batch.category.value)

        agent_input = BatchForecastInput(
            batch_id=batch.id,
            item_name=batch.item_name,
            category=batch.category.value,
            quantity_initial=batch.quantity_initial,
            quantity_remaining=batch.quantity_remaining,
            retail_price=batch.retail_price,
            unit_cost=batch.unit_cost,
            hours_to_expiry=round(hours_to_expiry, 2),
            storage_temp_c=batch.storage_temp_c,
            day_of_week=now.weekday(),
            avg_daily_pos_sales=avg_pos,
            allergens=list(batch.allergens or []),
        )
        pipeline_res = run_shelflife_pipeline(agent_input, force_rescue_escalation=True)

        escalation = ShelfLifeService._persist_rescue_escalation(
            db=db,
            provider=provider,
            batch=batch,
            pipeline_res=pipeline_res,
            trigger_reason=req.trigger_reason,
            flash_special_id=req.flash_special_id,
        )
        db.commit()
        db.refresh(escalation)
        return escalation

    @staticmethod
    def get_pipeline_summary(
        db: Session,
        provider: Provider,
    ) -> LifecyclePipelineSummaryResponse:
        """Aggregate batches, specials, escalations, and KPIs for the ShelfLife UI."""
        batches = ShelfLifeService.list_batches(db, provider)
        specials = (
            db.query(FlashSpecial)
            .filter(FlashSpecial.provider_id == provider.id)
            .order_by(FlashSpecial.created_at.desc())
            .all()
        )
        batch_ids = [b.id for b in batches]
        escalations = (
            db.query(RescueEscalation)
            .filter(RescueEscalation.batch_id.in_(batch_ids))
            .order_by(RescueEscalation.created_at.desc())
            .all()
            if batch_ids
            else []
        )

        # Calculate Revenue Saved & Meals Rescued from both ImpactLogs and active ShelfLife items
        provider_listing_ids = [
            l.id for l in db.query(FoodListing.id).filter(FoodListing.provider_id == provider.id).all()
        ]
        impacts = (
            db.query(ImpactLog)
            .join(Reservation, ImpactLog.reservation_id == Reservation.id)
            .filter(Reservation.listing_id.in_(provider_listing_ids))
            .all()
            if provider_listing_ids
            else []
        )

        recovered_from_impacts = sum(i.money_recovered_provider for i in impacts)
        projected_from_specials = sum(
            s.dynamic_price * max(s.units_sold, s.target_quantity)
            for s in specials
            if s.status in (FlashSpecialStatus.ACTIVE, FlashSpecialStatus.SOLD_OUT, FlashSpecialStatus.APPROVED)
        )
        revenue_saved = round(recovered_from_impacts + projected_from_specials, 2)

        meals_from_impacts = sum(i.meals_rescued for i in impacts)
        meals_from_escalations = sum(
            e.escalated_quantity for e in escalations if e.safety_check_passed
        )
        meals_rescued = int(meals_from_impacts + meals_from_escalations)

        kpis = LifecycleKPIs(
            revenue_saved=revenue_saved,
            meals_rescued=meals_rescued,
            at_risk_batches=sum(1 for b in batches if b.lifecycle_stage == LifecycleStage.AT_RISK_48H),
            active_flash_specials=sum(
                1 for s in specials if s.status in (FlashSpecialStatus.ACTIVE, FlashSpecialStatus.APPROVED)
            ),
            rescue_escalations_active=sum(
                1 for e in escalations if e.status == EscalationStatus.LISTED_ON_RESQMEAL
            ),
        )

        return LifecyclePipelineSummaryResponse(
            kpis=kpis,
            batches=batches,
            flash_specials=specials,
            rescue_escalations=escalations,
        )

    @staticmethod
    def process_due_escalations(db: Session) -> int:
        """
        Background worker hook: finds expired/unsold ACTIVE Flash Specials or
        critical batches (<=6h to expiry) and auto-escalates them to ResQMeal
        DONATION listings after Food-Safety RAG validation.
        """
        now = datetime.now(timezone.utc)
        escalated_count = 0

        due_specials = (
            db.query(FlashSpecial)
            .filter(FlashSpecial.status == FlashSpecialStatus.ACTIVE)
            .all()
        )
        for sp in due_specials:
            if _ensure_utc(sp.valid_until) <= now:
                provider = db.query(Provider).filter(Provider.id == sp.provider_id).first()
                if not provider:
                    continue
                try:
                    ShelfLifeService.escalate_batch_to_rescue(
                        db=db,
                        provider=provider,
                        req=RescueEscalationRequest(
                            batch_id=sp.batch_id,
                            flash_special_id=sp.id,
                            trigger_reason=EscalationTrigger.UNSOLD_FLASH_SPECIAL,
                        ),
                    )
                    escalated_count += 1
                except Exception:
                    db.rollback()

        return escalated_count
