"""Competitor adapter protocol."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime
from typing import ClassVar, Protocol, runtime_checkable

from workflows.dsa_question_generation.scrapers.normalized import NormalizedQuestion, QuestionRef, TopicRef


@runtime_checkable
class CompetitorAdapter(Protocol):
    platform: ClassVar[str]

    async def list_questions(
        self, *, since: datetime | None = None
    ) -> AsyncIterator[QuestionRef]: ...

    async def fetch_question(self, ref: QuestionRef) -> NormalizedQuestion: ...

    async def list_topics(self) -> list[TopicRef]: ...

    async def fetch_problem(self, url: str) -> str: ...
