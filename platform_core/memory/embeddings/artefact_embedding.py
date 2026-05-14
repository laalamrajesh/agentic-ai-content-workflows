"""Artefact embedding helpers.

Controls which artefact kinds are embedded (and thus searchable via RAG)
and provides a safe ``maybe_embed_artefact_text`` helper that silently
returns ``None`` for non-embeddable kinds.
"""

from __future__ import annotations

from platform_core.memory.embeddings.embedding_service import EmbeddingService

EMBEDDABLE_ARTEFACT_KINDS: frozenset[str] = frozenset(
    {
        "description",
        "solution",
        "editorial",
        "editorial_md",
        "hints",
        "mcq",
        "mcq_pack",
        "mmcq",
        "textual_q",
    }
)


async def maybe_embed_artefact_text(
    *, kind: str, content_md: str | None
) -> list[float] | None:
    """Return an embedding vector for ``content_md`` if the kind is embeddable.

    Returns ``None`` for non-embeddable kinds (codes, topics, difficulty, …) so
    those rows are inserted with a zero-vector and skipped in similarity searches.
    """
    if kind not in EMBEDDABLE_ARTEFACT_KINDS:
        return None
    if not content_md or not content_md.strip():
        return None
    svc = EmbeddingService()
    return await svc.embed_one(content_md[:8000])
