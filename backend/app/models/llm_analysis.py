"""
Schemas for LLM-generated site analysis.

`LLMAnalysis` is the unit of output produced by the LLM analysis service:
one site-wide, narrative analysis synthesized from the deterministic
`PageScore` results of every successfully scored page on the site --
never from raw HTML or extracted content directly. Unlike every prior
pipeline stage, this model is produced once per audit run rather than
once per page, because its required sections (executive summary, business
impact, overall conclusion) are properties of the site as a whole, not of
any single page.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field, HttpUrl


def _utcnow() -> datetime:
    """Return the current UTC time. A named function (not a bare lambda) so
    the default is easy to spot and reuse in tests via monkeypatching."""
    return datetime.now(timezone.utc)


class LLMAnalysis(BaseModel):
    """Site-wide, LLM-generated narrative analysis for one audit run."""

    site_url: HttpUrl = Field(..., description="The site this analysis covers.")

    executive_summary: str | None = Field(
        default=None,
        description="A short, high-level summary of the site's overall GEO posture.",
    )
    strengths: list[str] = Field(
        default_factory=list,
        description="What the site is already doing well for GEO. Empty if none "
        "were identified, or if analysis did not run.",
    )
    weaknesses: list[str] = Field(
        default_factory=list,
        description="Where the site is structurally weak for GEO. Empty if none "
        "were identified, or if analysis did not run.",
    )
    priority_fixes: list[str] = Field(
        default_factory=list,
        description="The highest-impact changes to make first, ordered by priority. "
        "Empty if analysis did not run.",
    )
    geo_recommendations: list[str] = Field(
        default_factory=list,
        description="Broader recommendations for improving generative-engine "
        "visibility beyond the immediate priority fixes.",
    )
    business_impact: str | None = Field(
        default=None,
        description="Narrative explanation of what the findings mean for the "
        "business in practical terms.",
    )
    overall_conclusion: str | None = Field(
        default=None,
        description="Closing assessment tying the analysis together.",
    )

    model_name: str | None = Field(
        default=None,
        description="Identifier of the LLM model that produced this analysis "
        "(e.g. 'gemini-2.0-flash'), for traceability. None if analysis did not run.",
    )
    generated_at: datetime = Field(
        default_factory=_utcnow,
        description="When this LLMAnalysis object was created, in UTC. Always set, "
        "even on failure, since it records when the attempt was made.",
    )

    error: str | None = Field(
        default=None,
        description="Set if this site could not be analyzed -- either because there "
        "were no successfully scored pages to analyze, or because the LLM "
        "call itself failed (network error, timeout, safety block, or an "
        "unvalidatable response). When set, every narrative field above is "
        "left at its default rather than guessed at.",
    )