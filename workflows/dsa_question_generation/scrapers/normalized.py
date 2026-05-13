"""Common DTOs returned by every CompetitorAdapter."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class TopicRef(BaseModel):
    platform_slug: str
    label: str


class QuestionRef(BaseModel):
    platform: str
    source_id: str
    url: str
    title: str
    difficulty: Literal["easy", "medium", "hard"] | None = None
    topics: list[str] = Field(default_factory=list)


class ExamplePair(BaseModel):
    input_md: str = ""
    output_md: str = ""
    explanation_md: str = ""


class NormalizedQuestion(BaseModel):
    platform: str
    source_id: str
    url: str
    title: str
    slug: str | None = None
    difficulty: Literal["easy", "medium", "hard"] | None = None
    topics: list[str] = Field(default_factory=list)
    body_md: str = ""
    constraints_md: str = ""
    examples: list[ExamplePair] = Field(default_factory=list)
    raw_html_s3_url: str | None = None
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
