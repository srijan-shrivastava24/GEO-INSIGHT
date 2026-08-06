"""
Discovery route.

TEMPORARY testing endpoint that exposes the website discovery pipeline
over HTTP so results can be inspected manually (e.g. via /docs or curl)
while the audit pipeline is still being built. The route layer only
handles HTTP concerns; the actual discovery work is delegated to
`DiscoveryService`, matching the pattern used by `routes/audit.py`.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.models.page_candidate import PageCandidate
from app.services.discovery import DiscoveryService
from app.utils.logger import get_logger

router = APIRouter(prefix="/discovery", tags=["Discovery"])
logger = get_logger(__name__)


def get_discovery_service() -> DiscoveryService:
    """
    FastAPI dependency provider for `DiscoveryService`.

    A fresh instance is constructed per request rather than shared/cached.
    `DiscoveryService` is stateless -- each call to `discover()` opens and
    closes its own `httpx.AsyncClient` -- so per-request construction is
    cheap and avoids needing to manage any service lifecycle.
    """
    return DiscoveryService()


@router.get(
    "",
    response_model=list[PageCandidate],
    status_code=status.HTTP_200_OK,
    summary="Discover a website's important pages",
    description=(
        "TEMPORARY testing endpoint. Runs the website discovery pipeline "
        "(robots.txt -> sitemap.xml, falling back to homepage link "
        "extraction) and returns up to 10 prioritized PageCandidate "
        "objects. No page content is fetched, no scoring or AI analysis "
        "is performed."
    ),
)
async def discover_pages(
    url: str = Query(
        ...,
        min_length=1,
        description="Website URL to discover pages for, e.g. 'example.com'.",
        examples=["example.com"],
    ),
    discovery_service: DiscoveryService = Depends(get_discovery_service),
) -> list[PageCandidate]:
    logger.info("Received discovery request", extra={"url": url})

    try:
        candidates = await discovery_service.discover(url)
    except Exception as exc:
        # DiscoveryService.discover() is designed not to raise for
        # unreachable sites -- this is a defensive backstop for genuinely
        # unexpected failures (e.g. malformed input) rather than the
        # expected "site is down" case.
        logger.error(
            "Discovery failed unexpectedly", extra={"url": url, "error": str(exc)}
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to discover pages for the given URL.",
        ) from exc

    return candidates