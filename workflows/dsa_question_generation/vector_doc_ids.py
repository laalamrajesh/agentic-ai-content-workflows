"""Entity kind literals for vector_documents.doc_id.

These constants are the only workflow-specific names in the shared
vector_documents table. All five values must match the doc_id column
passed to VectorEntityStore at write time.
"""

from __future__ import annotations

QUESTION_DOC_ID: str = "question"
ARTEFACT_DOC_ID: str = "artefact"
FEEDBACK_DOC_ID: str = "feedback"
MISTAKE_PATTERN_DOC_ID: str = "mistake_pattern"
COMPETITOR_QUESTION_DOC_ID: str = "competitor_question"
