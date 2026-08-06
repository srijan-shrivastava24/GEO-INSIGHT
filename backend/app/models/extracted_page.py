"""
Schemas for extracted page metadata.

`ExtractedPage` is the unit of output produced by the extraction service:
a small set of structural/SEO/GEO-relevant signals pulled out of a single
page's raw HTML (title, meta description, headings, Open Graph tags,
language, and an approximate word count). No scoring, recommendations, or
AI-derived judgments live on this model -- it exists purely to represent
"here is what the HTML structurally contains."
"""

from __future__ import annotations

from pydantic import BaseModel, Field, HttpUrl


class ExtractedPage(BaseModel):
    """Structural metadata extracted from a single page's raw HTML."""

    url: HttpUrl = Field(..., description="The page URL this metadata was extracted from.")

    title: str | None = Field(
        default=None, description="Text content of the page's <title> tag, if present."
    )
    meta_description: str | None = Field(
        default=None,
        description="Content of <meta name=\"description\">, if present.",
    )
    canonical_url: str | None = Field(
        default=None,
        description="Href of <link rel=\"canonical\">, if present. Stored as a raw "
        "string rather than HttpUrl since canonical hrefs are sometimes "
        "relative or malformed in the wild.",
    )
    robots_meta: str | None = Field(
        default=None,
        description="Content of <meta name=\"robots\">, if present (e.g. 'noindex, nofollow').",
    )
    h1: str | None = Field(
        default=None, description="Text content of the first <h1> tag found, if any."
    )
    h2_list: list[str] = Field(
        default_factory=list,
        description="Text content of every <h2> tag found, in document order.",
    )
    og_title: str | None = Field(
        default=None,
        description="Content of <meta property=\"og:title\">, if present.",
    )
    og_description: str | None = Field(
        default=None,
        description="Content of <meta property=\"og:description\">, if present.",
    )
    language: str | None = Field(
        default=None,
        description="Value of the <html lang=\"...\"> attribute, if present.",
    )
    word_count: int | None = Field(
        default=None,
        ge=0,
        description="Approximate visible-text word count, computed by whitespace-splitting "
        "the page's rendered text. None if extraction did not run (see `error`).",
    )

    error: str | None = Field(
        default=None,
        description="Set if this page's HTML could not be extracted from -- either because "
        "the corresponding FetchedPage had no HTML (its fetch failed) or because "
        "parsing itself raised an unexpected error. When set, all other fields "
        "besides `url` are left at their defaults rather than guessed at.",
    )