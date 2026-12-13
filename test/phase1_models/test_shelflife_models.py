"""Unit tests for Phase 1: ShelfLife SQLAlchemy models (InventoryBatch, FlashSpecial, RescueEscalation)."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4
from app.core.database import Base, engine, SessionLocal
from app.core.security import get_password_hash
from app.models import (
    User,
    UserRole,
    Provider,
    FoodCategory,
    InventoryBatch,
    LifecycleStage,
    FlashSpecial,
    FlashSpecialStatus,
    RescueEscalation,
    EscalationTrigger,
    EscalationStatus,
)


def test_shelflife_models_crud():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = User(
            email=f"shelflife_test_{uuid4().hex[:8]}@resqmeal.com",
            hashed_password=get_password_hash("Test@1234"),
            full_name="Test Chef",
            role=UserRole.PROVIDER,
            is_active=True,
        )
        db.add(user)
        db.flush()

        provider = Provider(
            user_id=user.id,
            business_name="Test Kitchen",
            business_type="Bakery",
            address="123 Test St",
            city="Bangalore",
            latitude=12.97,
            longitude=77.64,
        )
        db.add(provider)
        db.flush()

        now = datetime.now(timezone.utc)
        batch = InventoryBatch(
            provider_id=provider.id,
            item_name="Test Croissant Batch",
            sku_code="TST-01",
            category=FoodCategory.BAKERY,
            quantity_initial=30,
            quantity_remaining=20,
            unit="pieces",
            unit_cost=40.0,
            retail_price=120.0,
            prepared_at=now - timedelta(hours=2),
            expires_at=now + timedelta(hours=36),
            storage_temp_c=19.0,
            allergens=["gluten", "dairy"],
            spoilage_risk_score=0.72,
            predicted_unsold_units=11,
            lifecycle_stage=LifecycleStage.AT_RISK_48H,
        )
        db.add(batch)
        db.flush()

        special = FlashSpecial(
            batch_id=batch.id,
            provider_id=provider.id,
            special_title="Warm Croissant Evening Bundle",
            promotional_copy="Freshly baked artisan croissants at 35% off!",
            suggested_recipe_note="Pair with espresso or re-crisp at 180C for 3 mins.",
            allergen_warnings=["gluten", "dairy"],
            original_price=120.0,
            dynamic_price=78.0,
            discount_percentage=35.0,
            target_quantity=11,
            status=FlashSpecialStatus.DRAFT,
            valid_until=now + timedelta(hours=24),
        )
        db.add(special)
        db.flush()

        escalation = RescueEscalation(
            batch_id=batch.id,
            flash_special_id=special.id,
            safety_check_passed=True,
            safety_rag_citations=["FSSAI-BAKERY-01"],
            safety_notes="Ambient baked goods safe within 48h window.",
            escalated_quantity=5,
            trigger_reason=EscalationTrigger.UNSOLD_FLASH_SPECIAL,
            status=EscalationStatus.PENDING_REVIEW,
        )
        db.add(escalation)
        db.commit()

        assert batch.id is not None
        assert special.batch_id == batch.id
        assert escalation.flash_special_id == special.id
    finally:
        db.close()
