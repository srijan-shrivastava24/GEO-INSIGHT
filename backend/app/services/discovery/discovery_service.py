"""
Website discovery service.

Given a business website's URL, discovers a short, prioritized list of its
most important pages (home, about, services, pricing, blog, FAQ, contact)
using only structural signals -- `robots.txt`, `sitemap.xml`, and, as a
fallback, the set of internal links on the homepage.

Explicitly out of scope for this module (by design):
- Fetching or extracting page *content* (body text, headings, etc.)
- Any GEO scoring or AI-driven analysis
- Persistence

Only the homepage's raw HTML is ever downloaded, and only to read its
`<a href>` structure and `<title>` -- never its body text -- when no
sitemap is available.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

import httpx
from bs4 import BeautifulSoup

from app.models.page_candidate import PageCandidate, PageSource, PageType
from app.services.discovery.page_classifier import PageClassifier
from app.services.discovery.url_utils import is_internal_url, normalize_url, remove_fragments
from app.utils.logger import get_logger

logger = get_logger(__name__)

_USER_AGENT = "GEOInsightBot/0.1 (+https://geoinsight.ai/bot)"

# Relative importance of each page type for auditing purposes. Used to
# rank and trim the final candidate list.
_PRIORITY_BY_TYPE: dict[PageType, int] = {
    PageType.HOME: 100,
    PageType.CONTACT: 90,
    PageType.SERVICE: 85,
    PageType.PRICING: 80,
    PageType.ABOUT: 70,
    PageType.FAQ: 60,
    PageType.BLOG: 40,
    PageType.OTHER: 10,
}

# Sitemap indexes can nest; this bounds how many levels deep we'll follow
# to avoid pathological or malicious sitemap structures causing runaway
# requests.
_MAX_SITEMAP_INDEX_DEPTH = 2

# Hard ceiling on how many URLs we'll pull out of sitemaps/homepage links
# before classifying and ranking, independent of the final result size.
_MAX_URLS_TO_CONSIDER = 200


class DiscoveryService:
    """Discovers and prioritizes a business website's important pages."""

    def __init__(self, timeout_seconds: float = 10.0, max_results: int = 10) -> None:
        """
        Args:
            timeout_seconds: Per-request HTTP timeout used for every
                robots.txt / sitemap / homepage request.
            max_results: Maximum number of `PageCandidate`s to return.
        """
        self._timeout_seconds = timeout_seconds
        self._max_results = max_results
        self._classifier = PageClassifier()

    async def discover(self, url: str) -> list[PageCandidate]:
        """
        Discover the most important pages of a website.

        Workflow:
            1. Normalize the input URL.
            2. Check `robots.txt` for a declared sitemap location.
            3. If a sitemap is found (via robots.txt or the conventional
               `/sitemap.xml` path), collect internal URLs from it.
            4. Otherwise, download the homepage and extract internal links.
            5. Classify each URL and assign a priority.
            6. Return the top `max_results` unique pages, highest priority
               first.

        Args:
            url: The business website's URL, e.g. "example.com" or
                "https://example.com".

        Returns:
            A list of up to `max_results` `PageCandidate` objects, sorted
            by descending priority. Never raises for unreachable sites --
            on total failure, returns a single HOME candidate for the
            normalized URL so callers always have something to work with.
        """
        base_url = normalize_url(url)
        logger.info("Starting website discovery", extra={"base_url": base_url})

        headers = {"User-Agent": _USER_AGENT}
        async with httpx.AsyncClient(
            timeout=self._timeout_seconds, follow_redirects=True, headers=headers
        ) as client:
            sitemap_locations = await self._get_sitemap_locations_from_robots(client, base_url)

            collected: list[tuple[str, PageSource]] = await self._collect_from_sitemaps(
                client, base_url, sitemap_locations
            )

            homepage_title: str | None = None
            if not collected:
                logger.info(
                    "No sitemap found; falling back to homepage link extraction",
                    extra={"base_url": base_url},
                )
                links, homepage_title = await self._collect_from_homepage(client, base_url)
                collected = [(link, PageSource.HOMEPAGE) for link in links]

        candidates = self._build_candidates(base_url, collected, homepage_title)
        top_candidates = candidates[: self._max_results]

        logger.info(
            "Discovery complete",
            extra={"base_url": base_url, "candidate_count": len(top_candidates)},
        )
        return top_candidates

    # -- robots.txt ------------------------------------------------------

    async def _get_sitemap_locations_from_robots(
        self, client: httpx.AsyncClient, base_url: str
    ) -> list[str]:
        """Fetch robots.txt and extract any declared `Sitemap:` URLs."""
        robots_url = normalize_url("/robots.txt", base_url=base_url)
        try:
            response = await client.get(robots_url)
        except httpx.HTTPError as exc:
            logger.warning(
                "Failed to fetch robots.txt", extra={"robots_url": robots_url, "error": str(exc)}
            )
            return []

        if response.status_code != 200:
            logger.info(
                "robots.txt not available",
                extra={"robots_url": robots_url, "status_code": response.status_code},
            )
            return []

        sitemap_urls: list[str] = []
        for line in response.text.splitlines():
            stripped = line.strip()
            if stripped.lower().startswith("sitemap:"):
                sitemap_value = stripped.split(":", 1)[1].strip()
                if sitemap_value:
                    sitemap_urls.append(normalize_url(sitemap_value, base_url=base_url))

        logger.info(
            "Parsed robots.txt",
            extra={"robots_url": robots_url, "sitemap_count": len(sitemap_urls)},
        )
        return sitemap_urls

    # -- sitemap.xml -------------------------------------------------------

    async def _collect_from_sitemaps(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        sitemap_locations: list[str],
    ) -> list[tuple[str, PageSource]]:
        """
        Collect internal page URLs from one or more sitemaps.

        Falls back to the conventional `/sitemap.xml` path if robots.txt
        didn't declare any sitemap locations. Follows sitemap-index files
        (a sitemap of sitemaps) up to `_MAX_SITEMAP_INDEX_DEPTH` levels.
        """
        locations = sitemap_locations or [normalize_url("/sitemap.xml", base_url=base_url)]
        source = PageSource.ROBOTS if sitemap_locations else PageSource.SITEMAP

        collected: list[str] = []
        for location in locations:
            collected.extend(
                await self._fetch_sitemap_urls(client, location, base_url, depth=0)
            )
            if len(collected) >= _MAX_URLS_TO_CONSIDER:
                break

        deduped = self._dedupe_preserve_order(collected)[:_MAX_URLS_TO_CONSIDER]
        return [(u, source) for u in deduped]

    async def _fetch_sitemap_urls(
        self,
        client: httpx.AsyncClient,
        sitemap_url: str,
        base_url: str,
        depth: int,
    ) -> list[str]:
        """Recursively fetch and parse a sitemap (or sitemap index) file."""
        try:
            response = await client.get(sitemap_url)
        except httpx.HTTPError as exc:
            logger.warning(
                "Failed to fetch sitemap",
                extra={"sitemap_url": sitemap_url, "error": str(exc)},
            )
            return []

        if response.status_code != 200:
            logger.info(
                "Sitemap not available",
                extra={"sitemap_url": sitemap_url, "status_code": response.status_code},
            )
            return []

        try:
            root = ET.fromstring(response.content)
        except ET.ParseError as exc:
            logger.warning(
                "Failed to parse sitemap XML",
                extra={"sitemap_url": sitemap_url, "error": str(exc)},
            )
            return []

        root_tag = self._local_tag(root.tag)
        locations = [
            elem.text.strip()
            for elem in root.iter()
            if self._local_tag(elem.tag) == "loc" and elem.text
        ]

        if root_tag == "sitemapindex" and depth < _MAX_SITEMAP_INDEX_DEPTH:
            logger.info(
                "Following sitemap index",
                extra={"sitemap_url": sitemap_url, "child_sitemaps": len(locations)},
            )
            urls: list[str] = []
            for child_location in locations:
                urls.extend(
                    await self._fetch_sitemap_urls(client, child_location, base_url, depth + 1)
                )
                if len(urls) >= _MAX_URLS_TO_CONSIDER:
                    break
            return urls

        # A regular <urlset> sitemap: keep only internal, well-formed URLs.
        return [
            remove_fragments(normalize_url(loc, base_url=base_url))
            for loc in locations
            if is_internal_url(loc, base_url)
        ]

    @staticmethod
    def _local_tag(tag: str) -> str:
        """Strip an XML namespace from a tag name, e.g. '{ns}urlset' -> 'urlset'."""
        return tag.rsplit("}", 1)[-1].lower()

    # -- homepage fallback -------------------------------------------------

    async def _collect_from_homepage(
        self, client: httpx.AsyncClient, base_url: str
    ) -> tuple[list[str], str | None]:
        """
        Download the homepage and extract its internal `<a href>` links.

        Only link structure and the `<title>` tag are read -- the page's
        body text is never extracted or inspected.

        Returns:
            A tuple of (internal links found, homepage title if present).
        """
        try:
            response = await client.get(base_url)
        except httpx.HTTPError as exc:
            logger.warning(
                "Failed to fetch homepage", extra={"base_url": base_url, "error": str(exc)}
            )
            return [], None

        if response.status_code != 200:
            logger.warning(
                "Homepage returned non-200 status",
                extra={"base_url": base_url, "status_code": response.status_code},
            )
            return [], None

        soup = BeautifulSoup(response.text, "html.parser")

        title_tag = soup.find("title")
        homepage_title = title_tag.get_text(strip=True) if title_tag else None

        links: list[str] = []
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"].strip()
            if not href or href.startswith(("mailto:", "tel:", "javascript:")):
                continue
            if not is_internal_url(href, base_url):
                continue
            links.append(remove_fragments(normalize_url(href, base_url=base_url)))

        deduped = self._dedupe_preserve_order(links)[:_MAX_URLS_TO_CONSIDER]
        logger.info(
            "Extracted internal links from homepage",
            extra={"base_url": base_url, "link_count": len(deduped)},
        )
        return deduped, homepage_title

    # -- assembly ------------------------------------------------------------

    def _build_candidates(
        self,
        base_url: str,
        urls_with_source: list[tuple[str, PageSource]],
        homepage_title: str | None,
    ) -> list[PageCandidate]:
        """Classify, prioritize, deduplicate, and rank discovered URLs."""
        seen: set[str] = set()
        candidates: list[PageCandidate] = []

        for raw_url, source in urls_with_source:
            normalized = remove_fragments(normalize_url(raw_url, base_url=base_url))
            if normalized in seen:
                continue
            seen.add(normalized)

            # We only ever have a title for the homepage itself (read as a
            # side effect of the homepage-fallback fetch); every other URL
            # is classified from its path alone, since fetching each page
            # to read its title would mean fetching content, which this
            # module intentionally does not do.
            title = homepage_title if normalized == base_url else None
            page_type = self._classifier.classify(normalized, title=title)
            priority = _PRIORITY_BY_TYPE.get(page_type, 0)

            candidates.append(
                PageCandidate(
                    url=normalized,
                    page_type=page_type,
                    priority=priority,
                    source=source,
                )
            )

        if not any(c.page_type == PageType.HOME for c in candidates):
            candidates.insert(
                0,
                PageCandidate(
                    url=base_url,
                    page_type=PageType.HOME,
                    priority=_PRIORITY_BY_TYPE[PageType.HOME],
                    source=PageSource.HOMEPAGE,
                ),
            )
            seen.add(base_url)

        candidates.sort(key=lambda c: c.priority, reverse=True)
        return candidates

    @staticmethod
    def _dedupe_preserve_order(urls: list[str]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for u in urls:
            if u not in seen:
                seen.add(u)
                result.append(u)
        return result