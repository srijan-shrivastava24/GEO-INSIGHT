"""
Schemas for website discovery results.

`PageCandidate` is the unit of output produced by the discovery service:
a single URL found on a business's website, tagged with what kind of page
it appears to be, how important it likely is for a GEO audit, and where it
was found. No content, score, or AI-derived data lives on this model --
it exists purely to represent "this URL looks worth auditing."
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, HttpUrl


class PageType(str, Enum):
    """Coarse classification of a page's likely purpose."""

    HOME = "home"
    ABOUT = "about"
    SERVICE = "service"
    PRICING = "pricing"
    BLOG = "blog"
    FAQ = "faq"
    CONTACT = "contact"
    OTHER = "other"


class PageSource(str, Enum):
    """Where a discovered URL originally came from."""

    HOMEPAGE = "homepage"
    SITEMAP = "sitemap"
    ROBOTS = "robots"


class PageCandidate(BaseModel):
    """A single discovered page, ready to be handed to later audit stages."""

    url: HttpUrl = Field(..., description="Normalized, absolute URL of the discovered page.")
    page_type: PageType = Field(..., description="Best-guess classification of the page.")
    priority: int = Field(
        ...,
        ge=0,
        description="Relative importance for auditing. Higher is more important.",
    )
    source: PageSource = Field(
        ..., description="Discovery mechanism that surfaced this URL."
    )