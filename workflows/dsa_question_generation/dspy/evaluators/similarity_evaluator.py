"""Semantic similarity evaluator for offline eval."""
from __future__ import annotations


async def evaluate_similarity(generated: str, reference: str) -> float:
    """Return cosine similarity between generated and reference text."""
    from platform_core.memory.embeddings.embedding_service import EmbeddingService
    svc = EmbeddingService()
    vecs = await svc.embed([generated[:4000], reference[:4000]])
    a, b = vecs[0], vecs[1]
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(x * x for x in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)
