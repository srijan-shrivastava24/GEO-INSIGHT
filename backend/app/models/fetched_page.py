"""
Schemas for fetched page results.

`FetchedPage` is the unit of output produced by the fetch service: the raw
HTML downloaded for a single previously-discovered page, plus metadata
about the fetch itself (status code, content type, timing, and any error
encountered). No parsing, extraction, or scoring happens here -- `html` is
stored exactly as the server returned it.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, HttpUrl


class FetchedPage(BaseModel):
    """Result of downloading a single page's raw HTML."""

    url: HttpUrl = Field(..., description="The page URL that was fetched.")
    status_code: int | None = Field(
        default=None,
        description="HTTP status code returned by the server, if the request completed.",
    )
    content_type: str | None = Field(
        default=None,
        description="Raw value of the response's Content-Type header, if present.",
    )
    html: str | None = Field(
        default=None,
        description="Raw HTML body exactly as returned by the server. Never parsed or modified.",
    )
    fetch_time_ms: float = Field(
        ..., ge=0, description="Wall-clock time taken to fetch this page, in milliseconds."
    )
    error: str | None = Field(
        default=None,
        description="Error message if the fetch failed at the network/transport level.",
    )