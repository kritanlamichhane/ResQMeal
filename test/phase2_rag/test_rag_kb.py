"""Unit tests for Phase 2: ShelfLife RAG Knowledge Base, metadata filtering, and safety rules."""

from ai_engine.rag.ingest import ingest_knowledge_base
from ai_engine.rag.retriever import KnowledgeBaseRetriever
from ai_engine.rag.vector_store import ShelfLifeVectorStore


def test_ingest_idempotent_and_counts():
    store = ShelfLifeVectorStore(collection_name="test_kb_ingest", ephemeral=True)
    count1 = ingest_knowledge_base(vector_store=store)
    count2 = ingest_knowledge_base(vector_store=store)
    assert count1 == 17
    assert count2 == 17
    assert store.count() == 17


def test_recipe_and_allergen_retrieval():
    store = ShelfLifeVectorStore(collection_name="test_kb_recipes", ephemeral=True)
    ingest_knowledge_base(vector_store=store)
    retriever = KnowledgeBaseRetriever(vector_store=store)

    res = retriever.retrieve_recipes_and_allergens(
        item_name="Artisan Butter Croissants",
        category="BAKERY",
        allergens=["gluten", "dairy"],
        top_k=2,
    )
    assert len(res.recipes) >= 1
    assert all(r.metadata.get("doc_type") == "recipe" for r in res.recipes)
    assert any(r.metadata.get("category") == "BAKERY" for r in res.recipes)
    assert len(res.allergen_guidance) >= 1
    assert all(a.metadata.get("doc_type") == "allergen" for a in res.allergen_guidance)


def test_food_safety_validation_rules():
    store = ShelfLifeVectorStore(collection_name="test_kb_safety", ephemeral=True)
    ingest_knowledge_base(vector_store=store)
    retriever = KnowledgeBaseRetriever(vector_store=store)

    # Bakery at 20C with 8h left -> PASS
    bakery_ok = retriever.validate_donation_safety(
        category="BAKERY",
        storage_temp_c=20.0,
        hours_to_expiry=8.0,
    )
    assert bakery_ok.passed is True
    assert "FSSAI-BAK-01" in bakery_ok.citations

    # Dairy at 14C (exceeds max 5C) -> FAIL
    dairy_fail = retriever.validate_donation_safety(
        category="DAIRY",
        storage_temp_c=14.0,
        hours_to_expiry=10.0,
    )
    assert dairy_fail.passed is False
    assert "FSSAI-DAI-01" in dairy_fail.notes

    # Meals with 1.5h left (below min 3h) -> FAIL
    meals_fail = retriever.validate_donation_safety(
        category="MEALS",
        storage_temp_c=3.5,
        hours_to_expiry=1.5,
    )
    assert meals_fail.passed is False
    assert "FSSAI-MEA-01" in meals_fail.notes
