"""
Page classification.

Classifies a discovered URL (and, when available, its page title) into a
coarse `PageType` category using simple keyword matching against the URL
path and title text. Deliberately simple and dependency-free -- no AI, no
content fetching. This is a heuristic first pass; it can be swapped for a
smarter classifier later without touching any of its callers.
"""

from __future__ import annotations

from urllib.parse import urlparse

from app.models.page_candidate import PageType
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Ordered so more specific / higher-value categories are checked before
# more general ones (e.g. "contact" is checked before "service").
_KEYWORDS_BY_TYPE: dict[PageType, tuple[str, ...]] = {
    PageType.CONTACT: ("contact", "get-in-touch", "reach-us"),
    PageType.PRICING: ("pricing", "plans", "price", "cost", "packages"),
    PageType.FAQ: ("faq", "faqs", "frequently-asked-questions"),
    PageType.ABOUT: ("about", "about-us", "our-story", "who-we-are", "team"),
    PageType.SERVICE: ("service", "services", "solutions", "products", "what-we-do"),
    PageType.BLOG: ("blog", "news", "articles", "insights", "resources"),
}

_HOME_PATH_VALUES = {"", "index", "index.html", "index.php", "home"}


class PageClassifier:
    """Heuristic classifier for mapping a URL (+ optional title) to a PageType."""

    def classify(self, url: str, title: str | None = None) -> PageType:
        """
        Classify a single URL into a `PageType`.

        Args:
            url: The page's absolute URL.
            title: The page's `<title>` text, if already known. Only pass
                this when the title was obtained as a side effect of work
                already being done elsewhere (e.g. the homepage fetch) --
                this classifier never fetches content itself.

        Returns:
            The best-guess `PageType` for the page.
        """
        path = urlparse(url).path.lower().strip("/")

        if path in _HOME_PATH_VALUES:
            logger.debug("Classified as HOME", extra={"url": url})
            return PageType.HOME

        haystacks = [path]
        if title:
            haystacks.append(title.lower())

        for page_type, keywords in _KEYWORDS_BY_TYPE.items():
            if self._matches_any(haystacks, keywords):
                logger.debug(
                    "Classified page",
                    extra={"url": url, "page_type": page_type.value},
                )
                return page_type

        logger.debug("Classified as OTHER", extra={"url": url})
        return PageType.OTHER

    @staticmethod
    def _matches_any(haystacks: list[str], keywords: tuple[str, ...]) -> bool:
        # Normalize hyphens to spaces on both sides so a keyword written as
        # "frequently-asked-questions" (typical of URL slugs) still matches
        # a title like "Frequently Asked Questions" (typical of prose).
        normalized_haystacks = [h.replace("-", " ") for h in haystacks]
        normalized_keywords = [k.replace("-", " ") for k in keywords]
        return any(
            keyword in haystack
            for haystack in normalized_haystacks
            for keyword in normalized_keywords
        )