"""GeeksforGeeks adapter stub."""
from __future__ import annotations
from datetime import datetime
from typing import AsyncIterator
from workflows.dsa_question_generation.scrapers.normalized import NormalizedQuestion, QuestionRef, TopicRef

class GeeksforGeeksAdapter:
    platform = "geeksforgeeks"
    async def list_questions(self, *, since: datetime | None = None) -> AsyncIterator[QuestionRef]:
        return; yield  # type: ignore
    async def fetch_question(self, ref: QuestionRef) -> NormalizedQuestion:
        raise NotImplementedError("GeeksforGeeks adapter not yet implemented")
    async def list_topics(self) -> list[TopicRef]:
        return []
    async def fetch_problem(self, url: str) -> str:
        import httpx
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.get(url, follow_redirects=True)
            return r.text
