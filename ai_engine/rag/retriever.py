"""
Domain-Specific RAG Retrievers
==============================
Provides metadata-filtered retrieval for:
1. Recipe repurposing & ingredient substitutions + allergen guidance (Phase 1).
2. Food-safety donation compliance & cold-chain validation (Phase 2).
"""

from typing import List, Optional

from ai_engine.config import ai_settings
from ai_engine.rag.ingest import ingest_knowledge_base
from ai_engine.rag.vector_store import ShelfLifeVectorStore
from ai_engine.schemas import (
    RAGDocumentChunk,
    RecipeSuggestionResult,
    SafetyValidationResult,
)


class KnowledgeBaseRetriever:
    """High-level RAG interface used by Flash Special and Rescue Escalation agents."""

    def __init__(self, vector_store: Optional[ShelfLifeVectorStore] = None):
        self.store = vector_store or ShelfLifeVectorStore(
            persist_dir=ai_settings.CHROMA_PERSIST_DIR
        )
        if self.store.count() == 0:
            ingest_knowledge_base(vector_store=self.store)

    def retrieve_recipes_and_allergens(
        self,
        item_name: str,
        category: str,
        allergens: Optional[List[str]] = None,
        top_k: int = 3,
    ) -> RecipeSuggestionResult:
        """Retrieve category-filtered recipes and relevant allergen compliance rules."""
        cat_upper = category.upper()
        recipes = self.store.query(
            query_text=f"{item_name} {cat_upper} surplus special recipe",
            n_results=top_k,
            where={"$and": [{"doc_type": "recipe"}, {"category": cat_upper}]},
        )
        # Broaden to any recipe if category had no exact match
        if not recipes:
            recipes = self.store.query(
                query_text=f"{item_name} {cat_upper} surplus special recipe",
                n_results=top_k,
                where={"doc_type": "recipe"},
            )

        allergen_guidance: List[RAGDocumentChunk] = []
        if allergens:
            allergen_query = " ".join(allergens)
            allergen_guidance = self.store.query(
                query_text=f"allergen labeling {allergen_query}",
                n_results=min(len(allergens) + 1, 4),
                where={"doc_type": "allergen"},
            )

        return RecipeSuggestionResult(
            recipes=recipes,
            allergen_guidance=allergen_guidance,
        )

    def retrieve_food_safety_rules(self, category: str, top_k: int = 3) -> List[RAGDocumentChunk]:
        """Retrieve category-specific + general FSSAI food-safety donation guidelines."""
        cat_upper = category.upper()
        return self.store.query(
            query_text=f"{cat_upper} food safety cold chain donation expiry",
            n_results=top_k,
            where={
                "$and": [
                    {"doc_type": "food_safety"},
                    {"category": {"$in": [cat_upper, "GENERAL"]}},
                ]
            },
        )

    def validate_donation_safety(
        self,
        category: str,
        storage_temp_c: float,
        hours_to_expiry: float,
    ) -> SafetyValidationResult:
        """
        Evaluate a batch against retrieved Food-Safety RAG thresholds
        (``max_temp_c`` and ``min_hours_to_expiry``).
        """
        rules = self.retrieve_food_safety_rules(category=category, top_k=3)
        citations = [r.doc_id for r in rules]

        failures: List[str] = []
        for rule in rules:
            max_temp = rule.metadata.get("max_temp_c")
            min_hours = rule.metadata.get("min_hours_to_expiry")
            if max_temp is not None and storage_temp_c > float(max_temp):
                failures.append(
                    f"{rule.doc_id}: Storage temp {storage_temp_c:.1f}C exceeds max {float(max_temp):.1f}C."
                )
            if min_hours is not None and hours_to_expiry < float(min_hours):
                failures.append(
                    f"{rule.doc_id}: {hours_to_expiry:.1f}h remaining is below minimum {float(min_hours):.1f}h."
                )

        if failures:
            return SafetyValidationResult(
                passed=False,
                citations=citations,
                notes="Safety check FAILED: " + " ".join(failures),
                matched_rules=rules,
            )

        return SafetyValidationResult(
            passed=True,
            citations=citations,
            notes=(
                f"Safety check PASSED for {category.upper()} at {storage_temp_c:.1f}C "
                f"with {hours_to_expiry:.1f}h remaining."
            ),
            matched_rules=rules,
        )


kb_retriever = KnowledgeBaseRetriever()
