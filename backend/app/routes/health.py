"""Health check route -- used by load balancers/orchestrators and for smoke tests."""

from fastapi import APIRouter

from app.config import get_settings
from app.models.health import HealthResponse

router = APIRouter(tags=["Health"])

APP_VERSION = "0.1.0"


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Returns basic liveness information about the running service.",
)
def get_health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.app_env,
        version=APP_VERSION,
    )
