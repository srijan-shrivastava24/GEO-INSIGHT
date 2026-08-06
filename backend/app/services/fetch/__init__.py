"""
Page fetching subpackage.

Downloads the raw HTML of previously discovered pages (see
`app.services.discovery`) without parsing, extracting, or scoring anything.
This is a structural fetch step intended to sit between discovery and any
future content-extraction / GEO-scoring pipeline.

Public entrypoint: `FetchService.fetch_pages(pages)`.
"""

from app.services.fetch.fetch_service import FetchService

__all__ = ["FetchService"]