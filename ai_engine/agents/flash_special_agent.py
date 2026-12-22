"""
Flash Special Agent (Node 2 — Phase 1 Preventive)
===============================================
Queries the Recipe & Allergen RAG knowledge base for Tier 1 items, calculates
a margin-protected dynamic price, and drafts promotional copy + allergen notes.
"""

from ai_engine.agents.state import ShelfLifeGraphState
from ai_engine.rag.retriever import kb_retriever
from ai_engine.schemas import FlashSpecialProposal


def _compute_margin_safe_price(
    retail_price: float,
    unit_cost: float,
    risk_score: float,
    hours_to_expiry: float,
) -> tuple[float, float]:
    """
    Calculate dynamic special price balancing sell-through urgency and merchant margin.
    Never drops below max(unit_cost * 1.15, retail_price * 0.45) when cost is known.
    """
    urgency_discount = 0.20 if hours_to_expiry > 30 else 0.30
    risk_discount = 0.15 * risk_score
    target_discount = min(0.50, max(0.20, urgency_discount + risk_discount))

    raw_price = retail_price * (1.0 - target_discount)
    cost_floor = unit_cost * 1.15 if unit_cost > 0 else retail_price * 0.45
    safe_price = round(max(raw_price, cost_floor, 1.0), 2)
    safe_price = min(safe_price, retail_price)

    actual_discount_pct = round(((retail_price - safe_price) / max(retail_price, 1.0)) * 100.0, 1)
    return safe_price, actual_discount_pct


def run_flash_special_agent(state: ShelfLifeGraphState) -> ShelfLifeGraphState:
    """Generate a RAG-grounded Flash Special proposal for a Tier 1 batch."""
    batch = state["batch_input"]
    forecast = state["forecast"]
    trace = list(state.get("execution_trace", []))

    rag_ctx = kb_retriever.retrieve_recipes_and_allergens(
        item_name=batch.item_name,
        category=batch.category,
        allergens=batch.allergens,
        top_k=2,
    )

    citations = [r.doc_id for r in rag_ctx.recipes] + [a.doc_id for a in rag_ctx.allergen_guidance]
    recipe_note = (
        rag_ctx.recipes[0].content
        if rag_ctx.recipes
        else f"Serve {batch.item_name} as a limited-time Chef's Flash Bundle to accelerate same-day sell-through."
    )

    dynamic_price, discount_pct = _compute_margin_safe_price(
        retail_price=batch.retail_price,
        unit_cost=batch.unit_cost,
        risk_score=forecast.spoilage_risk_score,
        hours_to_expiry=batch.hours_to_expiry,
    )

    target_qty = max(1, min(batch.quantity_remaining, forecast.predicted_unsold_units or batch.quantity_remaining))
    allergen_list = [a.strip().lower() for a in batch.allergens if a.strip()]
    allergen_text = f" Contains: {', '.join(allergen_list)}." if allergen_list else ""

    special_title = f"Flash Special: {batch.item_name} ({int(round(discount_pct))}% Off)"
    promotional_copy = (
        f"Limited {int(round(batch.hours_to_expiry))}h Chef's Special! Grab fresh {batch.item_name} "
        f"at {discount_pct:.0f}% off (only {dynamic_price:.0f} vs {batch.retail_price:.0f})."
        f"{allergen_text}"
    )

    proposal = FlashSpecialProposal(
        special_title=special_title,
        promotional_copy=promotional_copy,
        suggested_recipe_note=recipe_note,
        allergen_warnings=allergen_list,
        original_price=batch.retail_price,
        dynamic_price=dynamic_price,
        discount_percentage=discount_pct,
        target_quantity=target_qty,
        rag_citations=citations,
    )

    trace.append("flash_special_agent -> proposed")
    return {
        **state,
        "flash_special": proposal,
        "execution_trace": trace,
    }
