"""
Rescue Escalation Agent (Node 3 — Phase 2 Rescue)
================================================
Validates Tier 2 or unsold Flash Special batches against Food-Safety RAG rules
and produces a structured ResQMeal DONATION listing payload if compliant.
"""

from ai_engine.agents.state import ShelfLifeGraphState
from ai_engine.rag.retriever import kb_retriever
from ai_engine.schemas import RescueListingProposal


def run_rescue_escalation_agent(state: ShelfLifeGraphState) -> ShelfLifeGraphState:
    """Run Food-Safety RAG compliance check and prepare ResQMeal donation payload."""
    batch = state["batch_input"]
    trace = list(state.get("execution_trace", []))

    safety = kb_retriever.validate_donation_safety(
        category=batch.category,
        storage_temp_c=batch.storage_temp_c,
        hours_to_expiry=batch.hours_to_expiry,
    )

    if not safety.passed:
        proposal = RescueListingProposal(
            safety_check_passed=False,
            safety_rag_citations=safety.citations,
            safety_notes=safety.notes,
            escalated_quantity=0,
            status="REJECTED_SAFETY",
        )
        trace.append("rescue_escalation_agent -> REJECTED_SAFETY")
        return {
            **state,
            "rescue_proposal": proposal,
            "execution_trace": trace,
        }

    allergens_str = ", ".join(batch.allergens) if batch.allergens else "None declared"
    listing_title = f"[NGO Rescue] {batch.item_name}"
    listing_description = (
        f"Auto-escalated surplus batch verified via ShelfLife Food-Safety RAG "
        f"({', '.join(safety.citations)}). Stored at {batch.storage_temp_c:.1f}C. "
        f"Allergens: {allergens_str}."
    )

    proposal = RescueListingProposal(
        safety_check_passed=True,
        safety_rag_citations=safety.citations,
        safety_notes=safety.notes,
        escalated_quantity=batch.quantity_remaining,
        listing_title=listing_title,
        listing_description=listing_description,
        status="READY_FOR_RESQMEAL",
    )

    trace.append("rescue_escalation_agent -> READY_FOR_RESQMEAL")
    return {
        **state,
        "rescue_proposal": proposal,
        "execution_trace": trace,
    }
