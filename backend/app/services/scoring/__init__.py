"""
GEO scoring subpackage.

Computes deterministic, rule-based GEO scores for previously extracted
pages (see `app.services.extract`) using only their structural metadata.
Scores are derived from signals such as title, meta description,
headings, canonical URL, robots directives, Open Graph tags, and word
count.

This package contains no AI, networking, or HTML parsing. It operates
exclusively on the already structured `ExtractedPage` models and produces
typed `PageScore` results. It represents the final deterministic stage of
the GEO audit pipeline before any future reporting or AI analysis layer.

Public entry point:
    ScoringService.score_pages()
"""

from app.services.scoring.scoring_service import ScoringService

__all__ = ["ScoringService"]