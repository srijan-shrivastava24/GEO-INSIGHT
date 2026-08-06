"""
HTML extraction subpackage.

Parses the raw HTML of previously fetched pages (see `app.services.fetch`)
into a small set of structural metadata signals -- title, meta tags,
headings, Open Graph tags, language, and an approximate word count --
without performing any GEO scoring, AI analysis, or content
recommendations. This is a structural extraction step intended to sit
between fetching and any future GEO-scoring / audit pipeline.

Public entrypoint: `ExtractionService.extract_pages(pages)`.
"""

from app.services.extract.extraction_service import ExtractionService

__all__ = ["ExtractionService"]