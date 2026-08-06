"""
URL utilities for website discovery.

Small, dependency-free (stdlib-only) helper functions for normalizing URLs,
resolving relative links, and determining whether a URL belongs to the same
site as a given base URL. Kept separate from `discovery_service.py` so they
can be unit tested in isolation and reused by other modules later (e.g. a
future crawler).
"""

from __future__ import annotations

from urllib.parse import urljoin, urlparse, urlunparse


def normalize_url(url: str, base_url: str | None = None) -> str:
    """
    Normalize a URL into a canonical, comparable form.

    Steps applied:
    - Resolve relative URLs against `base_url`, if provided.
    - Default to the `https` scheme if none is present.
    - Lowercase the scheme and host.
    - Strip the fragment (see `remove_fragments`).
    - Strip a trailing slash from the path, except for the root path "/".

    Args:
        url: The URL (absolute or relative) to normalize.
        base_url: Optional absolute URL to resolve relative `url` values
            against. Required if `url` may be relative (e.g. "/about").

    Returns:
        A normalized, absolute URL string.
    """
    raw = url.strip()
    if not raw:
        return raw

    if base_url and not urlparse(raw).netloc:
        raw = urljoin(base_url, raw)

    if not urlparse(raw).scheme:
        raw = f"https://{raw}"

    parsed = urlparse(raw)
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    path = parsed.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")

    return urlunparse((scheme, netloc, path, "", parsed.query, ""))


def remove_fragments(url: str) -> str:
    """
    Return `url` with any URL fragment (the `#section` part) removed.

    Fragments never identify a distinct page from a server's perspective,
    so they're stripped before deduplication.
    """
    parsed = urlparse(url)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", parsed.query, ""))


def is_internal_url(url: str, base_url: str) -> bool:
    """
    Determine whether `url` belongs to the same site as `base_url`.

    Hostnames are compared with a leading "www." stripped from both sides,
    so `https://www.example.com` and `https://example.com` are treated as
    the same site.

    Args:
        url: The URL to test.
        base_url: The site's canonical/reference URL.

    Returns:
        True if `url` shares a host with `base_url`.
    """
    def _bare_host(u: str) -> str:
        host = urlparse(u).netloc.lower()
        return host[4:] if host.startswith("www.") else host

    target_host = _bare_host(url)
    if not target_host:
        # Relative URLs have no netloc of their own and are always internal.
        return True

    return target_host == _bare_host(base_url)