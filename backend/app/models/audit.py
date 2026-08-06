"""
Schemas for the GEO audit endpoint.

`AuditResult` is the pipeline's actual terminus: the final report produced
by running a site through Discovery -> Fetch -> Extraction -> Scoring ->
LLM Analysis -> Report Building. It combines the deterministic per-page
`PageScore` breakdown with the site-wide `LLMAnalysis` narrative, plus a
handful of aggregate stats computed by simple arithmetic over the page
scores (never new scoring logic -- that stays in `ScoringService`).
"""

from __future__ import annotations

import uuid
from enum import Enum

from pydantic import BaseModel, Field, HttpUrl

from app.models.llm_analysis import LLMAnalysis
from app.models.page_score import PageScore


class AuditStatus(str, Enum):
    """Lifecycle state of an audit request."""

    RECEIVED = "received"
    RUNNING = "running"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class AuditRequest(BaseModel):
    """Payload submitted by the client to request a GEO audit."""

    url: HttpUrl = Field(
        ...,
        description="Full URL of the website/page to audit.",
        examples=["https://example.com"],
    )


class AuditResult(BaseModel):
    """
    The final result of a GEO audit run.

    `status` tracks where the audit is in its lifecycle. `PARTIAL` means
    scoring completed but the LLM analysis stage failed (see
    `llm_analysis.error`) -- the report is still useful, just missing its
    narrative sections. `FAILED` means the audit could not produce a
    usable report at all.
    """

    audit_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    url: HttpUrl
    status: AuditStatus = Field(default=AuditStatus.RECEIVED)
    message: str = Field(
        default="Audit received and queued for processing.",
    )

    page_scores: list[PageScore] = Field(
        default_factory=list,
        description="Per-page deterministic GEO scores, in the order pages were "
        "discovered. Includes pages that failed at any earlier pipeline "
        "stage (with their respective `error` set) so nothing is silently "
        "dropped from the report.",
    )
    llm_analysis: LLMAnalysis | None = Field(
        default=None,
        description="Site-wide LLM-generated narrative analysis. None if the "
        "pipeline has not yet reached the analysis stage.",
    )

    average_score: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Mean `overall_score` across pages that scored successfully "
        "(`page_scores` entries with `error is None`). None if no pages "
        "scored successfully.",
    )
    pages_audited: int = Field(
        default=0,
        ge=0,
        description="Count of pages in `page_scores` that scored successfully.",
    )
    pages_failed: int = Field(
        default=0,
        ge=0,
        description="Count of pages in `page_scores` that failed at some earlier "
        "pipeline stage (fetch, extraction, or scoring).",
    )