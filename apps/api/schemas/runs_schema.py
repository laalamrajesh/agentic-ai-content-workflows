"""Pydantic schemas for the runs API."""
from __future__ import annotations
from typing import Any, Literal
from pydantic import BaseModel, Field

class PipelineConfig(BaseModel):
    languages: list[Literal["python", "cpp", "java", "node"]] = Field(default_factory=lambda: ["python", "cpp", "java", "node"])
    test_case_count: int = Field(default=30, ge=1, le=200)
    artefacts: dict[str, bool] = Field(default_factory=dict)

class RunInput(BaseModel):
    kind: str = "link"
    url: str | None = None
    text: str | None = None
    image_s3_url: str | None = None
    doc_s3_url: str | None = None
    name: str | None = None
    config: PipelineConfig | None = None
    question_id_anchor: str | None = None
    editorial_options: dict[str, Any] | None = None
    mcq_options: dict[str, Any] | None = None

    def model_dump_for_input(self) -> dict[str, Any]:
        d = self.model_dump()
        if self.config:
            d["config"] = self.config.model_dump()
        return d

class CreateRunRequest(BaseModel):
    input: RunInput = Field(default_factory=RunInput)
    use_case: str = "AUTO"
    model_overrides: dict[str, Any] | None = None

class CreateRunResponse(BaseModel):
    run_id: str
    stream_url: str

class ResumeRunBody(BaseModel):
    action: str = "APPROVE"
    comments: str | None = None
    edited_content_md: str | None = None
    next_key: str | None = None

class RunSummary(BaseModel):
    run_id: str
    status: str
    use_case: str
    cost_usd: float
    created_at: str | None = None

class ArtefactItem(BaseModel):
    kind: str
    content_preview: str
    structured: dict[str, Any] | None = None

class ReviewItem(BaseModel):
    artefact_kind: str
    verdict: str
    scores: dict[str, float] = {}

class RunSnapshot(BaseModel):
    run_id: str
    status: str
    use_case: str
    cost_usd: float
    final_error: str | None = None
    state_blob: dict[str, Any] | None = None
    artefacts: list[ArtefactItem] = []
    reviews: list[ReviewItem] = []
