"""
Pluggable Embedding Provider for ShelfLife RAG
==============================================
Provides a deterministic, zero-download local feature-hashing embedder (384-d)
compatible with ChromaDB's ``EmbeddingFunction`` interface so vector indexing and
retrieval work offline with zero model-download latency.
"""

import hashlib
import math
import re
from typing import Any, Dict, List

TOKEN_RE = re.compile(r"[a-z0-9]+")


class LocalHashEmbeddingFunction:
    """Deterministic 384-dim unigram + char-trigram hashing embedder."""

    def __init__(self, dim: int = 384):
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "local_hash_384"

    @staticmethod
    def is_legacy() -> bool:
        return False

    def get_config(self) -> Dict[str, Any]:
        return {"dim": self.dim}

    @classmethod
    def build_from_config(cls, config: Dict[str, Any]) -> "LocalHashEmbeddingFunction":
        return cls(dim=int(config.get("dim", 384)))

    def _embed_single(self, text: str) -> List[float]:
        vec = [0.0] * self.dim
        tokens = TOKEN_RE.findall(text.lower())
        if not tokens:
            return vec

        features: List[str] = []
        for tok in tokens:
            features.append(f"w:{tok}")
            if len(tok) >= 3:
                for i in range(len(tok) - 2):
                    features.append(f"c:{tok[i:i+3]}")

        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            val = int.from_bytes(digest, "little")
            idx = val % self.dim
            sign = 1.0 if ((val >> 8) & 1) == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec

    def __call__(self, input: List[str]) -> List[List[float]]:
        """Embed a batch of strings (ChromaDB EmbeddingFunction signature)."""
        return [self._embed_single(item) for item in input]

    def embed_query(self, input: List[str]) -> List[List[float]]:
        """Embed query strings (ChromaDB >=0.5 query compatibility)."""
        return self.__call__(input)
