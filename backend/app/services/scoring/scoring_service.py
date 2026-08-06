"""
GEO scoring service.

Given a list of previously extracted pages (`ExtractedPage`, produced by
`app.services.extract`), computes a deterministic, rule-based `PageScore`
for each one from its structural metadata alone.

Explicitly out of scope for this module (by design):
- Any LLM or AI API calls
- Any networking (no fetching, no re-parsing HTML)
- Any HTML parsing (BeautifulSoup or otherwise) -- scoring reads only the
  already-structured fields on `ExtractedPage`

A failure scoring one page never aborts the batch -- it is captured on
that page's `PageScore.error` and every other page is still processed.
"""

from __future__ import annotations

import asyncio

from app.models.extracted_page import ExtractedPage
from app.models.page_score import PageScore
from app.utils.logger import get_logger

logger = get_logger(__name__)

# --- Length / count thresholds -----------------------------------------------
# Centralized here so the rubric is easy to review and adjust in one place
# without hunting through the scoring helpers below.

_TITLE_MIN_LEN = 10
_TITLE_MAX_LEN = 60

_META_DESCRIPTION_MIN_LEN = 120
_META_DESCRIPTION_MAX_LEN = 160

_CONTENT_THIN_WORDS = 100
_CONTENT_GOOD_WORDS = 300

# --- Partial-credit score values -----------------------------------------------
# Every scoring helper resolves to one of these named levels rather than an
# inline number, so the rubric's actual point values are declared once.

_SCORE_NONE = 0
_SCORE_PARTIAL_LOW = 50
_SCORE_PARTIAL_MID = 60
_SCORE_PARTIAL_HIGH = 70
_SCORE_FULL = 100

# How much H1 presence vs. H2 count each contribute to the combined
# `heading_score`. H1 presence matters more for GEO/SEO purposes, so it
# carries the larger share. Must sum to 1.0.
_HEADING_H1_WEIGHT = 0.6
_HEADING_H2_WEIGHT = 0.4

# --- Component weights --------------------------------------------------------
# Each sub-score is independently normalized to 0-100 (enforced by
# PageScore's `ge=0, le=100` field validation); WEIGHTS determines how much
# each sub-score contributes to `overall_score`, also on a 0-100 scale.
# Keys match PageScore's *_score field names. Weights sum to 1.0.
WEIGHTS: dict[str, float] = {
    "title_score": 0.20,
    "meta_description_score": 0.15,
    "heading_score": 0.20,
    "canonical_score": 0.10,
    "robots_score": 0.10,
    "og_title_score": 0.05,
    "og_description_score": 0.05,
    "content_score": 0.15,
}


class ScoringService:
    """Computes deterministic, rule-based GEO scores for extracted pages."""

    async def score_pages(self, pages: list[ExtractedPage]) -> list[PageScore]:
        """
        Score a batch of previously extracted pages.

        This method is the orchestration layer only: it fans work out
        across `pages`, preserves input ordering, isolates per-page
        failures, and logs batch-level progress. All actual scoring logic
        lives in `_score_one` and the per-category helpers it calls.

        Every page in `pages` is attempted, regardless of whether earlier
        scoring in the batch succeeded or failed. The returned list has
        exactly one `PageScore` per input `ExtractedPage`, in the same
        order.

        Note on concurrency: unlike `FetchService` (network-bound) and
        `ExtractionService` (CPU-bound HTML parsing offloaded via
        `asyncio.to_thread`), scoring here reads a handful of already-typed
        Pydantic fields and does simple arithmetic -- there is no I/O and
        no meaningful CPU cost to move off the event loop. This method is
        `async` and uses `asyncio.gather` purely to keep the same public
        shape, ordering guarantee, and error-isolation behavior as every
        other stage in the pipeline, not because scoring itself benefits
        from concurrency.

        Args:
            pages: Pages to score, typically the output of
                `ExtractionService.extract_pages()`.

        Returns:
            A list of `PageScore` results, one per input page. Pages that
            couldn't be scored (upstream extraction failure, or an
            unexpected error during scoring) have their `error` field set
            rather than being omitted.
        """
        if not pages:
            logger.info("score_pages called with an empty page list")
            return []

        logger.info("Starting page scoring", extra={"page_count": len(pages)})

        tasks = [self._score_one_async(page) for page in pages]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        page_scores: list[PageScore] = []
        for page, result in zip(pages, results):
            if isinstance(result, BaseException):
                # Defensive backstop: `_score_one` already catches its own
                # exceptions and always returns a `PageScore`, so this
                # branch should be unreachable in practice. It exists so a
                # genuinely unexpected error still can't take down the
                # whole batch or produce a malformed response.
                logger.error(
                    "Unexpected error scoring page",
                    extra={"url": str(page.url), "error": str(result)},
                )
                page_scores.append(PageScore(url=page.url, error=str(result)))
            else:
                page_scores.append(result)

        succeeded = sum(1 for ps in page_scores if ps.error is None)
        logger.info(
            "Page scoring complete",
            extra={
                "page_count": len(pages),
                "succeeded": succeeded,
                "failed": len(pages) - succeeded,
            },
        )
        return page_scores

    async def _score_one_async(self, page: ExtractedPage) -> PageScore:
        """
        Thin coroutine wrapper around the synchronous `_score_one`.

        See the concurrency note on `score_pages` for why this doesn't use
        `asyncio.to_thread` or a semaphore, unlike the equivalent methods
        in `FetchService`/`ExtractionService`.
        """
        return self._score_one(page)

    def _score_one(self, page: ExtractedPage) -> PageScore:
        """
        Score a single extracted page.

        Calls each per-category helper, assembles their results into
        `PageScore`, and computes the weighted `overall_score`. Any
        exception raised during scoring is caught here and converted into
        a `PageScore` with `error` set, rather than propagating -- this is
        what lets `score_pages` keep going after a single page fails.
        """
        url = str(page.url)

        if page.error is not None:
            logger.info(
                "Skipping scoring: upstream extraction failed",
                extra={"url": url, "reason": page.error},
            )
            return PageScore(url=page.url, error=f"Skipped scoring: {page.error}")

        try:
            findings: list[str] = []

            title_score, title_findings = self._score_title(page.title)
            findings.extend(title_findings)

            meta_description_score, meta_findings = self._score_meta_description(
                page.meta_description
            )
            findings.extend(meta_findings)

            heading_score, heading_findings = self._score_heading(page.h1, page.h2_list)
            findings.extend(heading_findings)

            canonical_score, canonical_findings = self._score_canonical(page.canonical_url)
            findings.extend(canonical_findings)

            robots_score, robots_findings = self._score_robots(page.robots_meta)
            findings.extend(robots_findings)

            og_title_score, og_description_score, og_findings = self._score_open_graph(
                page.og_title, page.og_description
            )
            findings.extend(og_findings)

            content_score, content_findings = self._score_content(page.word_count)
            findings.extend(content_findings)

            component_scores = {
                "title_score": title_score,
                "meta_description_score": meta_description_score,
                "heading_score": heading_score,
                "canonical_score": canonical_score,
                "robots_score": robots_score,
                "og_title_score": og_title_score,
                "og_description_score": og_description_score,
                "content_score": content_score,
            }
            overall_score = self._compute_overall_score(component_scores)

            score = PageScore(
                url=page.url,
                title_score=title_score,
                meta_description_score=meta_description_score,
                heading_score=heading_score,
                canonical_score=canonical_score,
                robots_score=robots_score,
                og_title_score=og_title_score,
                og_description_score=og_description_score,
                content_score=content_score,
                overall_score=overall_score,
                findings=findings,
                error=None,
            )
        except Exception as exc:
            logger.warning("Failed to score page", extra={"url": url, "error": str(exc)})
            return PageScore(url=page.url, error=str(exc))

        logger.info(
            "Scored page",
            extra={"url": url, "overall_score": score.overall_score},
        )
        return score

    # -- overall score aggregation ----------------------------------------------

    @staticmethod
    def _compute_overall_score(component_scores: dict[str, int]) -> int:
        """Combine weighted sub-scores (via `WEIGHTS`) into one 0-100 overall score."""
        weighted_sum = sum(
            component_scores[key] * weight for key, weight in WEIGHTS.items()
        )
        # Sub-scores are each in [0, 100] and WEIGHTS sums to 1.0, so this is
        # already in range -- round() rather than a manual clamp keeps the
        # arithmetic honest about that invariant instead of papering over a
        # bug in the weights if one is ever introduced.
        return round(weighted_sum)

    # -- per-category scoring helpers ---------------------------------------------
    # One private helper per scoring category. Each is a pure function:
    # given only its relevant ExtractedPage field(s), it returns
    # (score, findings) -- or, for Open Graph specifically (which maps to
    # two PageScore fields), (og_title_score, og_description_score,
    # findings) -- with no shared state mutated.

    @staticmethod
    def _score_title(title: str | None) -> tuple[int, list[str]]:
        """Score the page's <title> tag on presence and length."""
        if not title:
            return _SCORE_NONE, ["Missing <title> tag. Add a unique, descriptive title tag."]

        length = len(title)
        if length < _TITLE_MIN_LEN:
            return _SCORE_PARTIAL_MID, [
                "Title is very short and may be non-descriptive. "
                f"Aim for {_TITLE_MIN_LEN}-{_TITLE_MAX_LEN} characters."
            ]
        if length > _TITLE_MAX_LEN:
            return _SCORE_PARTIAL_HIGH, [
                f"Title exceeds {_TITLE_MAX_LEN} characters and may be truncated "
                "in search or AI-generated results. Shorten it."
            ]
        return _SCORE_FULL, []

    @staticmethod
    def _score_meta_description(meta_description: str | None) -> tuple[int, list[str]]:
        """Score <meta name="description"> on presence and length."""
        if not meta_description:
            return _SCORE_NONE, [
                "Missing meta description. Add a meta description between "
                f"{_META_DESCRIPTION_MIN_LEN}-{_META_DESCRIPTION_MAX_LEN} characters."
            ]

        length = len(meta_description)
        if length < _META_DESCRIPTION_MIN_LEN:
            return _SCORE_PARTIAL_MID, [
                "Meta description is shorter than recommended. Expand it to "
                f"{_META_DESCRIPTION_MIN_LEN}-{_META_DESCRIPTION_MAX_LEN} characters."
            ]
        if length > _META_DESCRIPTION_MAX_LEN:
            return _SCORE_PARTIAL_HIGH, [
                f"Meta description exceeds {_META_DESCRIPTION_MAX_LEN} characters "
                "and may be truncated. Shorten it."
            ]
        return _SCORE_FULL, []

    @staticmethod
    def _score_heading(h1: str | None, h2_list: list[str]) -> tuple[int, list[str]]:
        """Score heading structure: H1 presence blended with H2 count."""
        findings: list[str] = []

        h1_component = _SCORE_FULL if h1 else _SCORE_NONE
        if not h1:
            findings.append(
                "Missing <h1> heading. Add a single, descriptive H1 that summarizes the page."
            )

        h2_count = len(h2_list)
        if h2_count == 0:
            h2_component = _SCORE_NONE
            findings.append(
                "No <h2> subheadings found. Break up content with descriptive "
                "H2 subheadings to improve structure."
            )
        elif h2_count == 1:
            h2_component = _SCORE_PARTIAL_LOW
            findings.append(
                "Only one <h2> subheading found. Consider adding more to "
                "further structure the content."
            )
        else:
            h2_component = _SCORE_FULL

        heading_score = round(
            _HEADING_H1_WEIGHT * h1_component + _HEADING_H2_WEIGHT * h2_component
        )
        return heading_score, findings

    @staticmethod
    def _score_canonical(canonical_url: str | None) -> tuple[int, list[str]]:
        """Score <link rel="canonical"> on presence."""
        if not canonical_url:
            return _SCORE_NONE, [
                'Missing canonical URL. Add a <link rel="canonical"> tag to '
                "prevent duplicate-content issues."
            ]
        return _SCORE_FULL, []

    @staticmethod
    def _score_robots(robots_meta: str | None) -> tuple[int, list[str]]:
        """Score indexability based on <meta name="robots">."""
        if robots_meta and "noindex" in robots_meta.lower():
            return _SCORE_NONE, [
                "Page is marked 'noindex' and may be excluded from search and "
                "AI-driven indexing. Remove the noindex directive if this page "
                "should be discoverable."
            ]
        return _SCORE_FULL, []

    @staticmethod
    def _score_open_graph(
        og_title: str | None, og_description: str | None
    ) -> tuple[int, int, list[str]]:
        """
        Score Open Graph tag presence.

        One category, but two `PageScore` fields (`og_title_score` and
        `og_description_score`) -- each is scored independently and both
        are returned alongside their combined findings.
        """
        findings: list[str] = []

        og_title_score = _SCORE_FULL if og_title else _SCORE_NONE
        if not og_title:
            findings.append(
                'Missing Open Graph title (og:title). Add one so shared links '
                "and AI engines display an accurate title."
            )

        og_description_score = _SCORE_FULL if og_description else _SCORE_NONE
        if not og_description:
            findings.append(
                'Missing Open Graph description (og:description). Add one to '
                "control how the page is summarized when shared or cited."
            )

        return og_title_score, og_description_score, findings

    @staticmethod
    def _score_content(word_count: int | None) -> tuple[int, list[str]]:
        """Score approximate content depth based on word count."""
        if word_count is None:
            return _SCORE_NONE, ["Word count unavailable; content depth could not be assessed."]
        if word_count < _CONTENT_THIN_WORDS:
            return _SCORE_NONE, [
                f"Content is very thin (<{_CONTENT_THIN_WORDS} words). Expand "
                "the page with more substantive, useful content."
            ]
        if word_count < _CONTENT_GOOD_WORDS:
            return _SCORE_PARTIAL_MID, [
                "Content is shorter than recommended. Aim for at least "
                f"{_CONTENT_GOOD_WORDS} words of substantive content."
            ]
        return _SCORE_FULL, []