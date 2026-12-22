"""
Vector Store Adapter (ChromaDB + Pure-Python Fallback)
======================================================
Wraps ChromaDB persistent/ephemeral collections with metadata filtering
(``where`` clauses) and provides a seamless in-memory cosine fallback if
ChromaDB is unavailable.
"""

import math
from pathlib import Path
from typing import Any, Dict, List, Optional

from ai_engine.rag.embeddings import LocalHashEmbeddingFunction
from ai_engine.schemas import RAGDocumentChunk

try:
    import chromadb
    HAS_CHROMA = True
except ImportError:  # pragma: no cover
    chromadb = None
    HAS_CHROMA = False


class ShelfLifeVectorStore:
    """Unified vector store for recipes, allergens, and food-safety rules."""

    def __init__(
        self,
        collection_name: str = "shelflife_kb",
        persist_dir: Optional[Path] = None,
        ephemeral: bool = False,
    ):
        self.collection_name = collection_name
        self.embedder = LocalHashEmbeddingFunction(dim=384)
        self._fallback_docs: Dict[str, Dict[str, Any]] = {}
        self._collection = None

        if HAS_CHROMA:
            if ephemeral or persist_dir is None:
                client = chromadb.EphemeralClient()
            else:
                Path(persist_dir).mkdir(parents=True, exist_ok=True)
                client = chromadb.PersistentClient(path=str(persist_dir))
            self._collection = client.get_or_create_collection(
                name=collection_name,
                embedding_function=self.embedder,
                metadata={"hnsw:space": "cosine"},
            )

    def count(self) -> int:
        if self._collection is not None:
            return int(self._collection.count())
        return len(self._fallback_docs)

    def upsert_documents(
        self,
        ids: List[str],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        if not ids:
            return
        if self._collection is not None:
            self._collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
            return

        embeddings = self.embedder(documents)
        for doc_id, doc_text, meta, emb in zip(ids, documents, metadatas, embeddings):
            self._fallback_docs[doc_id] = {
                "document": doc_text,
                "metadata": meta,
                "embedding": emb,
            }

    @staticmethod
    def _matches_where(meta: Dict[str, Any], where: Optional[Dict[str, Any]]) -> bool:
        if not where:
            return True
        for k, v in where.items():
            if k == "$and" and isinstance(v, list):
                return all(ShelfLifeVectorStore._matches_where(meta, sub) for sub in v)
            if k == "$or" and isinstance(v, list):
                return any(ShelfLifeVectorStore._matches_where(meta, sub) for sub in v)
            if isinstance(v, dict) and "$in" in v:
                if meta.get(k) not in v["$in"]:
                    return False
            elif meta.get(k) != v:
                return False
        return True

    def query(
        self,
        query_text: str,
        n_results: int = 3,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[RAGDocumentChunk]:
        if self._collection is not None:
            total = self._collection.count()
            if total == 0:
                return []
            res = self._collection.query(
                query_texts=[query_text],
                n_results=min(n_results, total),
                where=where,
            )
            ids = (res.get("ids") or [[]])[0]
            docs = (res.get("documents") or [[]])[0]
            metas = (res.get("metadatas") or [[]])[0]
            dists = (res.get("distances") or [[]])[0]

            chunks: List[RAGDocumentChunk] = []
            for doc_id, doc_text, meta, dist in zip(ids, docs, metas, dists):
                sim = max(0.0, min(1.0, 1.0 - float(dist)))
                chunks.append(
                    RAGDocumentChunk(
                        doc_id=str(doc_id),
                        content=str(doc_text),
                        metadata=dict(meta or {}),
                        score=round(sim, 4),
                    )
                )
            return chunks

        # Pure-Python cosine fallback
        q_emb = self.embedder([query_text])[0]
        scored: List[RAGDocumentChunk] = []
        for doc_id, entry in self._fallback_docs.items():
            if not self._matches_where(entry["metadata"], where):
                continue
            d_emb = entry["embedding"]
            dot = sum(a * b for a, b in zip(q_emb, d_emb))
            sim = max(0.0, min(1.0, float(dot)))
            scored.append(
                RAGDocumentChunk(
                    doc_id=doc_id,
                    content=entry["document"],
                    metadata=dict(entry["metadata"]),
                    score=round(sim, 4),
                )
            )
        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:n_results]
