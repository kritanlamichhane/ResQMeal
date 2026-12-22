"""
Inventory Triage Agent (Node 1)
===============================
Evaluates ML spoilage predictions and time-to-expiry windows to route
each inventory batch into:
- ``TIER_1_FLASH_SPECIAL`` (12-48h out with elevated spoilage/unsold risk)
- ``TIER_2_RESCUE_ESCALATION`` (<=12h out or unsold Flash Special escalation)
- ``HEALTHY`` (no intervention required)
"""

from ai_engine.agents.state import ShelfLifeGraphState
from ai_engine.config import ai_settings
from ai_engine.ml.predictor import spoilage_predictor


def run_triage_agent(state: ShelfLifeGraphState) -> ShelfLifeGraphState:
    """Classify an inventory batch using XGBoost ML forecast + lifecycle rules."""
    batch = state["batch_input"]
    force_rescue = bool(state.get("force_rescue_escalation", False))
    trace = list(state.get("execution_trace", []))

    forecast = state.get("forecast") or spoilage_predictor.predict(batch)

    if batch.quantity_remaining <= 0:
        tier = "HEALTHY"
        reason = "No remaining units to triage."
    elif force_rescue or batch.hours_to_expiry <= ai_settings.TIER2_MAX_HOURS_TO_EXPIRY:
        tier = "TIER_2_RESCUE_ESCALATION"
        reason = (
            "Manual or unsold Flash Special escalation triggered."
            if force_rescue
            else f"Critical expiry window ({batch.hours_to_expiry:.1f}h <= {ai_settings.TIER2_MAX_HOURS_TO_EXPIRY:.0f}h)."
        )
    elif (
        batch.hours_to_expiry <= ai_settings.TIER1_MAX_HOURS_TO_EXPIRY
        and (
            forecast.spoilage_risk_score >= ai_settings.SPOILAGE_RISK_THRESHOLD
            or forecast.predicted_unsold_units >= 3
        )
    ):
        tier = "TIER_1_FLASH_SPECIAL"
        reason = (
            f"Preventive 48h window ({batch.hours_to_expiry:.1f}h remaining) with "
            f"spoilage_risk={forecast.spoilage_risk_score:.2f} and "
            f"predicted_unsold={forecast.predicted_unsold_units}."
        )
    else:
        tier = "HEALTHY"
        reason = (
            f"Batch within safe velocity (risk={forecast.spoilage_risk_score:.2f}, "
            f"hours_to_expiry={batch.hours_to_expiry:.1f}h)."
        )

    trace.append(f"triage_agent -> {tier}")
    return {
        **state,
        "forecast": forecast,
        "triage_tier": tier,
        "triage_reason": reason,
        "execution_trace": trace,
    }
