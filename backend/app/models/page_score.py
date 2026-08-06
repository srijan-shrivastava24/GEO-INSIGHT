"""
Schemas for GEO scoring results.

`PageScore` is the unit of output produced by the scoring service: a
deterministic, rule-based score for a single page, derived purely from the
structural signals already captured on its `ExtractedPage`. Each named
sub-score (`title_score`, `meta_description_score`, etc.) and the
`overall_score` are all normalized to the same 0-100 scale, so a score is
meaningful in isolation without needing an external rubric or a
`max_possible_score` field to interpret it. No AI, no networking, no HTML
parsing happens here or upstream of here as far as this model is
concerned -- it exists purely to represent "given what was already
extracted, how well-structured is this page for GEO purposes."
"""

from __future__ import annotations

from pydantic import BaseModel, Field, HttpUrl


class PageScore(BaseModel):
    """Deterministic rule-based GEO score for a single page."""

    url: HttpUrl = Field(..., description="The page URL this score applies to.")

    title_score: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="0-100 score for the page's <title> tag (presence and length).",
    )
    meta_description_score: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="0-100 score for <meta name=\"description\"> (presence and length).",
    )
    heading_score: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="0-100 score for heading structure: H1 presence combined with H2 count.",
    )
    canonical_score: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="0-100 score for <link rel=\"canonical\"> presence.",
    )
    robots_score: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="0-100 score for indexability, based on <meta name=\"robots\">.",
    )
    og_title_score: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="0-100 score for <meta property=\"og:title\"> presence.",
    )
    og_description_score: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="0-100 score for <meta property=\"og:description\"> presence.",
    )
    content_score: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="0-100 score for approximate content depth, based on word count.",
    )
    overall_score: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Weighted aggregate of the sub-scores above, on the same 0-100 scale. "
        "None if scoring did not run for this page (see `error`) rather than "
        "a guessed value.",
    )

    findings: list[str] = Field(
        default_factory=list,
        description="Human-readable findings covering both detected problems and "
        "actionable recommendations (e.g. 'Missing <title> tag', "
        "'Add a meta description between 120-160 characters.'). Empty if "
        "no findings apply, or if scoring did not run.",
    )
    error: str | None = Field(
        default=None,
        description="Set if this page could not be scored -- either because the "
        "corresponding ExtractedPage had an `error` (extraction failed "
        "upstream) or because scoring itself raised an unexpected error. "
        "When set, every *_score field and `findings` are left at their "
        "defaults rather than guessed at.",
    )