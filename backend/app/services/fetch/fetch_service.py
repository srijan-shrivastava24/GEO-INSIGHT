"""
Page fetch service.

Given a list of previously discovered pages (`PageCandidate`, produced by
`app.services.discovery`), downloads each page's raw HTML over HTTP.

Explicitly out of scope for this module (by design):
- Parsing or extracting anything from the downloaded HTML
- BeautifulSoup, trafilatura, extruct, or any other extraction library
- Any GEO scoring or AI-driven analysis

`html` is stored exactly as received from the server. A failure fetching
one page (timeout, connection error, DNS failure, etc.) never aborts the
batch -- it is captured on that page's `FetchedPage.error` and every other
page is still attempted.
"""

from __future__ import annotations

import asyncio
import time

import httpx

from app.models.fetched_page import FetchedPage
from app.models.page_candidate import PageCandidate
from app.utils.logger import get_logger

logger = get_logger(__name__)

_USER_AGENT = "GEOInsightBot/0.1 (+https://geoinsight.ai/bot)"

# Default per-request HTTP timeout.
_DEFAULT_TIMEOUT_SECONDS = 10.0

# Default cap on how many requests run concurrently, so fetching a large
# batch of pages doesn't open dozens of simultaneous connections to (or
# overwhelm) a single site.
_DEFAULT_MAX_CONCURRENCY = 5


class FetchService:
    """Downloads the raw HTML of a batch of previously discovered pages."""

    def __init__(
        self,
        timeout_seconds: float = _DEFAULT_TIMEOUT_SECONDS,
        max_concurrency: int = _DEFAULT_MAX_CONCURRENCY,
    ) -> None:
        """
        Args:
            timeout_seconds: Per-request HTTP timeout, applied to every
                page fetched.
            max_concurrency: Maximum number of fetches allowed to run at
                the same time.
        """
        self._timeout_seconds = timeout_seconds
        self._max_concurrency = max_concurrency

    async def fetch_pages(self, pages: list[PageCandidate]) -> list[FetchedPage]:
        """
        Fetch the raw HTML for a batch of discovered pages.

        Every page in `pages` is attempted, regardless of whether earlier
        fetches in the batch succeeded or failed. The returned list has
        exactly one `FetchedPage` per input `PageCandidate`, in the same
        order.

        Args:
            pages: Pages to fetch, typically the output of
                `DiscoveryService.discover()`.

        Returns:
            A list of `FetchedPage` results, one per input page. Pages
            that failed to fetch have `html=None` and `error` set rather
            than being omitted.
        """
        if not pages:
            logger.info("fetch_pages called with an empty page list")
            return []

        logger.info("Starting page fetch", extra={"page_count": len(pages)})

        semaphore = asyncio.Semaphore(self._max_concurrency)
        headers = {"User-Agent": _USER_AGENT}

        async with httpx.AsyncClient(
            timeout=self._timeout_seconds, follow_redirects=True, headers=headers
        ) as client:
            tasks = [self._fetch_one(client, semaphore, page) for page in pages]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        fetched_pages: list[FetchedPage] = []
        for page, result in zip(pages, results):
            if isinstance(result, BaseException):
                # Defensive backstop: `_fetch_one` is written to catch its
                # own exceptions and always return a `FetchedPage`, so this
                # branch should be unreachable in practice. It exists so a
                # genuinely unexpected error still can't take down the
                # whole batch or produce a malformed response.
                logger.error(
                    "Unexpected error fetching page",
                    extra={"url": str(page.url), "error": str(result)},
                )
                fetched_pages.append(
                    FetchedPage(
                        url=page.url,
                        status_code=None,
                        content_type=None,
                        html=None,
                        fetch_time_ms=0.0,
                        error=str(result),
                    )
                )
            else:
                fetched_pages.append(result)

        succeeded = sum(1 for fp in fetched_pages if fp.error is None)
        logger.info(
            "Page fetch complete",
            extra={"page_count": len(pages), "succeeded": succeeded, "failed": len(pages) - succeeded},
        )
        return fetched_pages

    async def _fetch_one(
        self,
        client: httpx.AsyncClient,
        semaphore: asyncio.Semaphore,
        page: PageCandidate,
    ) -> FetchedPage:
        """
        Fetch a single page's raw HTML.

        Any exception raised during the request (network error, timeout,
        TLS failure, response-decoding failure, etc.) is caught here and
        converted into a `FetchedPage` with `error` set, rather than
        propagating -- this is what lets `fetch_pages` keep going after a
        single page fails.
        """
        url = str(page.url)
        start = time.perf_counter()

        async with semaphore:
            try:
                response = await client.get(url)
                html = response.text
            except Exception as exc:
                elapsed_ms = (time.perf_counter() - start) * 1000
                logger.warning(
                    "Failed to fetch page",
                    extra={"url": url, "error": str(exc), "fetch_time_ms": elapsed_ms},
                )
                return FetchedPage(
                    url=page.url,
                    status_code=None,
                    content_type=None,
                    html=None,
                    fetch_time_ms=elapsed_ms,
                    error=str(exc),
                )

        elapsed_ms = (time.perf_counter() - start) * 1000
        content_type = response.headers.get("content-type")

        logger.info(
            "Fetched page",
            extra={
                "url": url,
                "status_code": response.status_code,
                "content_type": content_type,
                "fetch_time_ms": elapsed_ms,
            },
        )

        return FetchedPage(
            url=page.url,
            status_code=response.status_code,
            content_type=content_type,
            html=html,
            fetch_time_ms=elapsed_ms,
            error=None,
        )