"""Model-independent text embedding adapters for medical knowledge RAG."""

from __future__ import annotations

from abc import ABC, abstractmethod
import hashlib
import math
import re

import numpy as np

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


class EmbeddingAdapter(ABC):
    """Abstract interface for embedding medical knowledge chunks and queries."""

    dimension: int = 384

    @abstractmethod
    def embed_text(self, text: str) -> list[float]:
        """Return an L2-normalized embedding vector for a single string."""

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(t) for t in texts]


class LocalHashedSemanticEmbedder(EmbeddingAdapter):
    """Deterministic CPU-only 384-D hashed n-gram embedder requiring zero network downloads."""

    def __init__(self, dimension: int = 384) -> None:
        self.dimension = dimension

    def _accumulate_feature(self, vec: np.ndarray, key: str, weight: float) -> None:
        digest = hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "little")
        bucket = val % self.dimension
        sign = 1.0 if ((val >> 8) & 1) == 0 else -1.0
        vec[bucket] += sign * weight

    def embed_text(self, text: str) -> list[float]:
        vec = np.zeros(self.dimension, dtype=np.float32)
        tokens = TOKEN_PATTERN.findall(text.lower())
        if not tokens:
            return vec.tolist()

        # Unigrams
        for tok in tokens:
            self._accumulate_feature(vec, f"u:{tok}", 1.5)
            # Subword character trigrams capture medical roots (chole-, hepat-, cyst-)
            if len(tok) >= 4:
                padded = f"<{tok}>"
                for i in range(len(padded) - 2):
                    self._accumulate_feature(vec, f"c:{padded[i:i+3]}", 0.55)

        # Bigrams for multi-word medical phrases (e.g., "cystic duct", "calot triangle")
        for i in range(len(tokens) - 1):
            self._accumulate_feature(vec, f"b:{tokens[i]}_{tokens[i+1]}", 1.8)

        norm = float(math.sqrt(float(np.dot(vec, vec))))
        if norm > 0.0:
            vec /= norm
        return [round(float(x), 6) for x in vec.tolist()]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two equal-length float vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    va = np.asarray(a, dtype=np.float32)
    vb = np.asarray(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)
