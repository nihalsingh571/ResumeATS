"""
Embedding Service
=================
Generates semantic vector embeddings using local SentenceTransformers.
Model: all-MiniLM-L6-v2 (fast, ~80MB, runs on CPU)

Embeddings are:
  - Computed once and cached as binary in the DB
  - Never recomputed unless resume is re-uploaded
  - Used for cosine similarity matching between JD and resume sections
"""
from __future__ import annotations

import io
import logging
import numpy as np

logger = logging.getLogger(__name__)

# Lazy-loaded model to avoid startup delay
_model = None


def get_model():
    """Lazy-load SentenceTransformer model (downloaded once, cached locally)."""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info("Loading SentenceTransformer model: all-MiniLM-L6-v2")
            _model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Model loaded successfully.")
        except Exception as exc:
            logger.error(f"Failed to load SentenceTransformer: {exc}")
            raise
    return _model


def encode(text: str) -> np.ndarray:
    """Encode a single text string into a float32 embedding vector."""
    model = get_model()
    vector = model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
    return vector.astype(np.float32)


def encode_batch(texts: list[str]) -> np.ndarray:
    """Encode multiple texts in one efficient batch call."""
    model = get_model()
    vectors = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True, batch_size=32)
    return vectors.astype(np.float32)


def vector_to_bytes(vector: np.ndarray) -> bytes:
    """Serialize numpy array to bytes for DB storage."""
    buf = io.BytesIO()
    np.save(buf, vector)
    return buf.getvalue()


def bytes_to_vector(data: bytes) -> np.ndarray:
    """Deserialize bytes back to numpy array."""
    buf = io.BytesIO(data)
    return np.load(buf)


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Compute cosine similarity between two normalized vectors."""
    # Since we use normalize_embeddings=True, dot product == cosine similarity
    return float(np.dot(vec_a, vec_b))
