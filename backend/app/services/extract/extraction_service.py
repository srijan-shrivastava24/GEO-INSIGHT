"""
HTML extraction service.

Given a list of previously fetched pages (`FetchedPage`, produced by
`app.services.fetch`), parses each page's raw HTML into a small set of
structural metadata signals: title, meta description, canonical URL,
robots meta, H1, H2 headings, Open Graph title/description, language, and
an approximate word count.

Explicitly out of scope for this module (by design):
- Any GEO scoring, ranking, or prioritization
- Any AI-driven analysis or content recommendations
- Rewriting, normalizing, or validating extracted values beyond a basic
  whitespace strip (e.g. a malformed canonical href is returned as-is)

A failure extracting one page (missing HTML, malformed markup that trips
up the parser, etc.) never aborts the batch -- it is captured on that
page's `ExtractedPage.error` and every other page is still processed.
"""

from __future__ import annotations

import asyncio

from bs4 import BeautifulSoup, Tag

from app.models.extracted_page import ExtractedPage
from app.models.fetched_page import FetchedPage
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Default HTML parser backend. "html.parser" is part of the Python stdlib
# (no extra dependency beyond BeautifulSoup4 itself) and is what
# DiscoveryService already uses for homepage link extraction, so this
# keeps parser behavior consistent across the codebase. Swappable via the
# constructor (e.g. to "lxml") without touching any call sites.
_DEFAULT_PARSER = "html.parser"

# Default cap on how many pages are parsed concurrently. Extraction is
# CPU-bound (no network I/O), so this bounds how many worker threads are
# used at once rather than how many sockets are open, but the mechanism
# (a semaphore around each unit of work) mirrors FetchService for
# consistency.
_DEFAULT_MAX_CONCURRENCY = 10

# Tags whose text content is not "visible" page content and would
# otherwise inflate the word count with raw JS/CSS source text.
_NON_CONTENT_TAGS = ("script", "style", "noscript")


class ExtractionService:
    """Parses the raw HTML of a batch of fetched pages into structural metadata."""

    def __init__(
        self,
        parser: str = _DEFAULT_PARSER,
        max_concurrency: int = _DEFAULT_MAX_CONCURRENCY,
    ) -> None:
        """
        Args:
            parser: BeautifulSoup parser backend to use (e.g. "html.parser",
                "lxml"). Defaults to the stdlib parser so no extra
                dependency is required beyond what's already installed.
            max_concurrency: Maximum number of pages parsed at the same
                time. Each parse runs in a worker thread (via
                `asyncio.to_thread`) so it doesn't block the event loop.
        """
        self._parser = parser
        self._max_concurrency = max_concurrency

    async def extract_pages(self, pages: list[FetchedPage]) -> list[ExtractedPage]:
        """
        Extract structural metadata for a batch of fetched pages.

        Every page in `pages` is attempted, regardless of whether earlier
        extractions in the batch succeeded or failed. The returned list
        has exactly one `ExtractedPage` per input `FetchedPage`, in the
        same order.

        Args:
            pages: Pages to extract from, typically the output of
                `FetchService.fetch_pages()`.

        Returns:
            A list of `ExtractedPage` results, one per input page. Pages
            that had no HTML to parse, or that failed during parsing, have
            their `error` field set rather than being omitted.
        """
        if not pages:
            logger.info("extract_pages called with an empty page list")
            return []

        logger.info("Starting page extraction", extra={"page_count": len(pages)})

        semaphore = asyncio.Semaphore(self._max_concurrency)
        tasks = [self._extract_one_bounded(semaphore, page) for page in pages]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        extracted_pages: list[ExtractedPage] = []
        for page, result in zip(pages, results):
            if isinstance(result, BaseException):
                # Defensive backstop: `_extract_one` already catches its own
                # parsing exceptions and always returns an `ExtractedPage`,
                # so this branch should be unreachable in practice. It
                # exists so a genuinely unexpected error still can't take
                # down the whole batch or produce a malformed response.
                logger.error(
                    "Unexpected error extracting page",
                    extra={"url": str(page.url), "error": str(result)},
                )
                extracted_pages.append(ExtractedPage(url=page.url, error=str(result)))
            else:
                extracted_pages.append(result)

        succeeded = sum(1 for ep in extracted_pages if ep.error is None)
        logger.info(
            "Page extraction complete",
            extra={
                "page_count": len(pages),
                "succeeded": succeeded,
                "failed": len(pages) - succeeded,
            },
        )
        return extracted_pages

    async def _extract_one_bounded(
        self, semaphore: asyncio.Semaphore, page: FetchedPage
    ) -> ExtractedPage:
        """Run `_extract_one` in a worker thread, bounded by `semaphore`."""
        async with semaphore:
            return await asyncio.to_thread(self._extract_one, page)

    def _extract_one(self, page: FetchedPage) -> ExtractedPage:
        """
        Extract structural metadata from a single fetched page.

        This method is synchronous by design -- BeautifulSoup has no
        async API, and parsing is CPU-bound rather than I/O-bound. It is
        always invoked via `asyncio.to_thread` (see `_extract_one_bounded`)
        so it never blocks the event loop.

        Any exception raised during parsing is caught here and converted
        into an `ExtractedPage` with `error` set, rather than propagating
        -- this is what lets `extract_pages` keep going after a single
        page fails.
        """
        url = str(page.url)

        if page.error is not None or page.html is None:
            reason = page.error or "No HTML available (fetch returned no body)."
            logger.info(
                "Skipping extraction: no HTML to parse",
                extra={"url": url, "reason": reason},
            )
            return ExtractedPage(url=page.url, error=f"Skipped extraction: {reason}")

        try:
            soup = BeautifulSoup(page.html, self._parser)

            # Strip non-visible content before computing word count so raw
            # JS/CSS source text doesn't inflate the estimate. Safe to do
            # unconditionally -- none of the other extracted fields read
            # from these tags.
            for tag in soup.find_all(_NON_CONTENT_TAGS):
                tag.decompose()

            extracted = ExtractedPage(
                url=page.url,
                title=self._extract_title(soup),
                meta_description=self._extract_meta_content(soup, name="description"),
                canonical_url=self._extract_canonical_url(soup),
                robots_meta=self._extract_meta_content(soup, name="robots"),
                h1=self._extract_h1(soup),
                h2_list=self._extract_h2_list(soup),
                og_title=self._extract_meta_content(soup, property_="og:title"),
                og_description=self._extract_meta_content(soup, property_="og:description"),
                language=self._extract_language(soup),
                word_count=self._estimate_word_count(soup),
                error=None,
            )
        except Exception as exc:
            logger.warning(
                "Failed to extract page metadata", extra={"url": url, "error": str(exc)}
            )
            return ExtractedPage(url=page.url, error=str(exc))

        logger.info(
            "Extracted page metadata",
            extra={"url": url, "title": extracted.title, "word_count": extracted.word_count},
        )
        return extracted

    # -- field extraction helpers -------------------------------------------

    @staticmethod
    def _extract_title(soup: BeautifulSoup) -> str | None:
        """Return the page's <title> text, or None if absent/empty."""
        if soup.title is None:
            return None
        text = soup.title.get_text(strip=True)
        return text or None

    @staticmethod
    def _extract_meta_content(
        soup: BeautifulSoup, *, name: str | None = None, property_: str | None = None
    ) -> str | None:
        """
        Return the stripped `content` attribute of a matching <meta> tag.

        Exactly one of `name` or `property_` should be provided, matching
        `<meta name="...">` (e.g. description, robots) or
        `<meta property="...">` (e.g. Open Graph tags) respectively.
        """
        attrs: dict[str, str] = {}
        if name is not None:
            attrs["name"] = name
        if property_ is not None:
            attrs["property"] = property_

        tag = soup.find("meta", attrs=attrs)
        if not isinstance(tag, Tag):
            return None

        content = tag.get("content")
        if not isinstance(content, str):
            return None

        stripped = content.strip()
        return stripped or None

    @staticmethod
    def _extract_canonical_url(soup: BeautifulSoup) -> str | None:
        """Return the stripped href of <link rel="canonical">, if present."""
        tag = soup.find("link", rel="canonical")
        if not isinstance(tag, Tag):
            return None

        href = tag.get("href")
        if not isinstance(href, str):
            return None

        stripped = href.strip()
        return stripped or None

    @staticmethod
    def _extract_h1(soup: BeautifulSoup) -> str | None:
        """Return the text content of the first <h1> tag found, if any."""
        tag = soup.find("h1")
        if not isinstance(tag, Tag):
            return None

        text = tag.get_text(strip=True)
        return text or None

    @staticmethod
    def _extract_h2_list(soup: BeautifulSoup) -> list[str]:
        """Return the text content of every <h2> tag, in document order."""
        headings: list[str] = []
        for tag in soup.find_all("h2"):
            text = tag.get_text(strip=True)
            if text:
                headings.append(text)
        return headings

    @staticmethod
    def _extract_language(soup: BeautifulSoup) -> str | None:
        """Return the stripped `lang` attribute of <html>, if present."""
        html_tag = soup.find("html")
        if not isinstance(html_tag, Tag):
            return None

        lang = html_tag.get("lang")
        if not isinstance(lang, str):
            return None

        stripped = lang.strip()
        return stripped or None

    @staticmethod
    def _estimate_word_count(soup: BeautifulSoup) -> int:
        """
        Estimate the page's visible-text word count.

        Approximate by design: this whitespace-splits the page's rendered
        text (after non-content tags like <script>/<style> have already
        been removed) rather than applying any language-aware tokenization.
        """
        text = soup.get_text(separator=" ", strip=True)
        return len(text.split())