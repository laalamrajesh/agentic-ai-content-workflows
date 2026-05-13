from platform_core.memory.dedup.duplicates import DupHit, find_duplicates
from platform_core.memory.embeddings.artefact_embedding import (
    EMBEDDABLE_ARTEFACT_KINDS,
    maybe_embed_artefact_text,
)
from platform_core.memory.embeddings.embedding_service import EmbeddingService
from platform_core.memory.retrieval.context_builder import build_retrieval_block
from platform_core.memory.retrieval.domain_retrieval import (
    competitor_examples,
    recent_feedback,
    rubric_history,
    similar_artefacts,
    similar_questions,
)
from platform_core.memory.retrieval.vector_retriever import VectorRetriever
from platform_core.memory.vectorstore.pgvector_store import PgVectorStore

__all__ = [
    "DupHit",
    "EMBEDDABLE_ARTEFACT_KINDS",
    "EmbeddingService",
    "PgVectorStore",
    "VectorRetriever",
    "build_retrieval_block",
    "competitor_examples",
    "find_duplicates",
    "maybe_embed_artefact_text",
    "recent_feedback",
    "rubric_history",
    "similar_artefacts",
    "similar_questions",
]
