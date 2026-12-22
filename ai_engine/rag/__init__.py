"""RAG Knowledge Base package for ShelfLife AI Engine."""

from ai_engine.rag.ingest import ingest_knowledge_base
from ai_engine.rag.retriever import KnowledgeBaseRetriever, kb_retriever

__all__ = ["ingest_knowledge_base", "KnowledgeBaseRetriever", "kb_retriever"]
