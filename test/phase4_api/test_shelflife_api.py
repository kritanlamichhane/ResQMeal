"""Integration tests for Phase 4: /api/v1/shelflife/* endpoints and ResQMeal FoodListing wiring."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import Base, engine, SessionLocal
from app.core.security import create_access_token, get_password_hash
from app.models import FoodListing, ListingType, Provider, User, UserRole


def _create_provider_auth_headers() -> tuple[dict, int]:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = User(
            email=f"api_provider_{uuid4().hex[:8]}@resqmeal.com",
            hashed_password=get_password_hash("Provider@1234"),
            full_name="API Test Chef",
            role=UserRole.PROVIDER,
            is_active=True,
        )
        db.add(user)
        db.flush()

        provider = Provider(
            user_id=user.id,
            business_name="API Test Bakery",
            business_type="Bakery",
            address="100 Test Ave",
            city="Bangalore",
            latitude=12.9784,
            longitude=77.6408,
        )
        db.add(provider)
        db.commit()
        db.refresh(provider)

        token = create_access_token(
            subject=user.id,
            role=user.role.value,
        )
        return {"Authorization": f"Bearer {token}"}, provider.id
    finally:
        db.close()


def test_shelflife_full_api_lifecycle():
    client = TestClient(app)
    headers, _ = _create_provider_auth_headers()
    now = datetime.now(timezone.utc)

    # 1. Create Tier 1 batch (36h out, high stock)
    r1 = client.post(
        "/api/v1/shelflife/batches",
        headers=headers,
        json={
            "item_name": "Artisan Croissants",
            "sku_code": "API-CRO-01",
            "category": "BAKERY",
            "quantity_initial": 40,
            "quantity_remaining": 34,
            "unit": "pieces",
            "unit_cost": 45.0,
            "retail_price": 140.0,
            "expires_at": (now + timedelta(hours=36)).isoformat(),
            "storage_temp_c": 20.0,
            "allergens": ["gluten", "dairy"],
        },
    )
    assert r1.status_code == 201, r1.text
    tier1_batch = r1.json()

    # 2. Create unsafe Tier 2 dairy batch (8h out, 14C -> fails FSSAI-DAI-01)
    r2 = client.post(
        "/api/v1/shelflife/batches",
        headers=headers,
        json={
            "item_name": "Warm Yogurt Cups",
            "sku_code": "API-YOG-02",
            "category": "DAIRY",
            "quantity_initial": 20,
            "quantity_remaining": 10,
            "unit": "cups",
            "unit_cost": 35.0,
            "retail_price": 110.0,
            "expires_at": (now + timedelta(hours=8)).isoformat(),
            "storage_temp_c": 14.0,
            "allergens": ["dairy"],
        },
    )
    assert r2.status_code == 201, r2.text
    unsafe_batch = r2.json()

    # 3. Run Forecast & Triage with Storm weather
    fc = client.post(
        "/api/v1/shelflife/forecast",
        headers=headers,
        json={"weather_condition": "Storm", "is_holiday": False, "auto_escalate_tier2": True},
    )
    assert fc.status_code == 200, fc.text
    fc_data = fc.json()
    assert fc_data["processed_count"] == 2
    assert fc_data["tier1_flagged_count"] >= 1
    assert fc_data["tier2_escalated_count"] >= 1

    tier1_res = next(x for x in fc_data["results"] if x["batch_id"] == tier1_batch["id"])
    assert tier1_res["flash_special_id"] is not None

    # 4. Approve Flash Special -> auto-creates FoodListing(SALE)
    app_res = client.post(
        f"/api/v1/shelflife/specials/{tier1_res['flash_special_id']}/approve",
        headers=headers,
        json={"publish_to_marketplace": True},
    )
    assert app_res.status_code == 200, app_res.text
    special = app_res.json()
    assert special["status"] == "ACTIVE"
    assert special["listing_id"] is not None

    # Verify FoodListing(SALE) exists in DB
    db = SessionLocal()
    try:
        sale_listing = db.query(FoodListing).filter(FoodListing.id == special["listing_id"]).first()
        assert sale_listing is not None
        assert sale_listing.listing_type == ListingType.SALE
    finally:
        db.close()

    # 5. Escalate Tier 1 batch manually to ResQMeal NGO Rescue -> creates FoodListing(DONATION)
    esc_res = client.post(
        "/api/v1/shelflife/escalate",
        headers=headers,
        json={
            "batch_id": tier1_batch["id"],
            "flash_special_id": special["id"],
            "trigger_reason": "UNSOLD_FLASH_SPECIAL",
        },
    )
    assert esc_res.status_code == 200, esc_res.text
    esc_data = esc_res.json()
    assert esc_data["safety_check_passed"] is True
    assert esc_data["status"] == "LISTED_ON_RESQMEAL"
    assert esc_data["food_listing_id"] is not None

    # 6. Check Pipeline Summary KPIs & safety rejection of unsafe dairy batch
    summary = client.get("/api/v1/shelflife/pipeline-summary", headers=headers)
    assert summary.status_code == 200, summary.text
    sum_data = summary.json()
    assert sum_data["kpis"]["meals_rescued"] >= 34
    assert any(
        e["batch_id"] == unsafe_batch["id"] and e["status"] == "REJECTED_SAFETY"
        for e in sum_data["rescue_escalations"]
    )
