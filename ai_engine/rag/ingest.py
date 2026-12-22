"""
Knowledge Base Ingestion Pipeline
=================================
Idempotently loads curated JSON documents (recipes, allergen matrix,
food-safety donation rules) into ``ShelfLifeVectorStore``.
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional

from ai_engine.config import ai_settings
from ai_engine.rag.vector_store import ShelfLifeVectorStore


def _normalize_metadata(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Flatten list values to comma-separated strings for ChromaDB metadata compatibility."""
    meta: Dict[str, Any] = {}
    for k, v in raw.items():
        if k in ("id", "content"):
            continue
        if isinstance(v, list):
            meta[k] = ",".join(str(x) for x in v)
        elif isinstance(v, (str, int, float, bool)):
            meta[k] = v
    return meta


def ingest_knowledge_base(
    vector_store: Optional[ShelfLifeVectorStore] = None,
    kb_dir: Optional[Path] = None,
) -> int:
    """
    Load all ``*.json`` knowledge base files and upsert them into the vector store.
    Returns the total number of ingested documents.
    """
    store = vector_store or ShelfLifeVectorStore(persist_dir=ai_settings.CHROMA_PERSIST_DIR)
    source_dir = Path(kb_dir or ai_settings.KNOWLEDGE_BASE_DIR)

    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[Dict[str, Any]] = []

    for json_path in sorted(source_dir.glob("*.json")):
        with open(json_path, "r", encoding="utf-8") as f:
            records = json.load(f)
        for rec in records:
            doc_id = str(rec["id"])
            title_prefix = f"{rec['title']}: " if rec.get("title") else ""
            subs_suffix = f" Substitutions: {rec['substitutions']}" if rec.get("substitutions") else ""
            text = f"{title_prefix}{rec['content']}{subs_suffix}".strip()

            ids.append(doc_id)
            documents.append(text)
            metadatas.append(_normalize_metadata(rec))

    store.upsert_documents(ids=ids, documents=documents, metadatas=metadatas)
    return len(ids)


if __name__ == "__main__":
    count = ingest_knowledge_base()
    print(f"Ingested {count} knowledge-base documents into ShelfLifeVectorStore.")
