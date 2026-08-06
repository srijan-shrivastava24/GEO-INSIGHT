"""
Audit route.

Defines the public API surface for requesting a GEO audit. The route layer
only handles HTTP concerns (validation via Pydantic, status codes); the
actual work is delegated to `AuditOrchestratorService`, which runs the
full Discovery -> Fetch -> Extraction -> Scoring -> LLM Analysis ->
Report Building pipeline. This separation means the pipeline can keep
evolving without this route (and therefore the frontend's contract)
changing.
"""

from fastapi import APIRouter, Depends, status

from app.models.audit import AuditRequest, AuditResult
from app.services.audit_service import AuditOrchestratorService
from app.utils.logger import get_logger

router = APIRouter(prefix="/audit", tags=["Audit"])
logger = get_logger(__name__)


def get_audit_orchestrator_service() -> AuditOrchestratorService:
    """
    FastAPI dependency provider for `AuditOrchestratorService`.

    `AuditOrchestratorService()` with no arguments already constructs the
    full production pipeline (reading configuration via `get_settings()`
    and building every sub-service with sensible defaults), so this
    provider is a thin, overridable seam -- e.g. for tests that want to
    inject a fake orchestrator via `app.dependency_overrides`, the same
    mechanism used for `get_discovery_service` in `routes/discovery.py`.
    """
    return AuditOrchestratorService()


@router.post(
    "",
    response_model=AuditResult,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Request a GEO audit for a website",
    description=(
        "Accepts a website URL and runs it through the full GEO audit "
        "pipeline (discovery, fetching, extraction, scoring, LLM "
        "analysis, and report building), returning the complete result."
    ),
)
async def create_audit(
    payload: AuditRequest,
    orchestrator: AuditOrchestratorService = Depends(get_audit_orchestrator_service),
) -> AuditResult:
    logger.info("Received audit request", extra={"url": str(payload.url)})
    return await orchestrator.run_audit(payload)