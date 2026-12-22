"""Unit tests for Phase 3: ShelfLife 3-node LangGraph multi-agent orchestration."""

from ai_engine.agents.graph import run_shelflife_pipeline
from ai_engine.schemas import BatchForecastInput


def test_pipeline_healthy_route():
    res = run_shelflife_pipeline(
        BatchForecastInput(
            batch_id=10,
            item_name="Farmhouse Greek Yogurt Cups",
            category="DAIRY",
            quantity_initial=40,
            quantity_remaining=5,
            retail_price=110.0,
            unit_cost=35.0,
            hours_to_expiry=90.0,
            storage_temp_c=2.5,
            weather_condition="Clear",
            avg_daily_pos_sales=22.0,
            allergens=["dairy"],
        )
    )
    assert res.triage_tier == "HEALTHY"
    assert res.flash_special is None
    assert res.rescue_proposal is None
    assert res.execution_trace == ["triage_agent -> HEALTHY"]


def test_pipeline_tier1_flash_special_route():
    res = run_shelflife_pipeline(
        BatchForecastInput(
            batch_id=11,
            item_name="Artisan Butter Croissants",
            category="BAKERY",
            quantity_initial=40,
            quantity_remaining=34,
            retail_price=140.0,
            unit_cost=45.0,
            hours_to_expiry=36.0,
            storage_temp_c=20.0,
            weather_condition="Storm",
            avg_daily_pos_sales=8.0,
            allergens=["gluten", "dairy"],
        )
    )
    assert res.triage_tier == "TIER_1_FLASH_SPECIAL"
    assert res.flash_special is not None
    assert res.rescue_proposal is None
    assert res.flash_special.dynamic_price >= 45.0 * 1.15  # Margin protection
    assert res.flash_special.dynamic_price < 140.0
    assert "gluten" in res.flash_special.allergen_warnings
    assert len(res.flash_special.rag_citations) >= 1
    assert res.execution_trace == [
        "triage_agent -> TIER_1_FLASH_SPECIAL",
        "flash_special_agent -> proposed",
    ]


def test_pipeline_tier2_rescue_safe_and_unsafe():
    # Safe bakery batch 8h out -> READY_FOR_RESQMEAL
    safe_res = run_shelflife_pipeline(
        BatchForecastInput(
            batch_id=12,
            item_name="Sourdough Country Loaves",
            category="BAKERY",
            quantity_initial=24,
            quantity_remaining=14,
            retail_price=220.0,
            unit_cost=60.0,
            hours_to_expiry=8.0,
            storage_temp_c=20.0,
            weather_condition="Clear",
            avg_daily_pos_sales=10.0,
            allergens=["gluten"],
        )
    )
    assert safe_res.triage_tier == "TIER_2_RESCUE_ESCALATION"
    assert safe_res.rescue_proposal is not None
    assert safe_res.rescue_proposal.safety_check_passed is True
    assert safe_res.rescue_proposal.status == "READY_FOR_RESQMEAL"
    assert "FSSAI-BAK-01" in safe_res.rescue_proposal.safety_rag_citations

    # Unsafe dairy batch at 14C -> REJECTED_SAFETY
    unsafe_res = run_shelflife_pipeline(
        BatchForecastInput(
            batch_id=13,
            item_name="Greek Yogurt Cups",
            category="DAIRY",
            quantity_initial=20,
            quantity_remaining=10,
            retail_price=110.0,
            unit_cost=35.0,
            hours_to_expiry=8.0,
            storage_temp_c=14.0,
            weather_condition="Clear",
            avg_daily_pos_sales=12.0,
            allergens=["dairy"],
        )
    )
    assert unsafe_res.triage_tier == "TIER_2_RESCUE_ESCALATION"
    assert unsafe_res.rescue_proposal is not None
    assert unsafe_res.rescue_proposal.safety_check_passed is False
    assert unsafe_res.rescue_proposal.status == "REJECTED_SAFETY"
    assert unsafe_res.rescue_proposal.escalated_quantity == 0
    assert "FSSAI-DAI-01" in unsafe_res.rescue_proposal.safety_notes
