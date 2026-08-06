"""Response schemas for the health check endpoint."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Basic liveness/readiness payload."""

    status: str = Field(default="ok", examples=["ok"])
    app_name: str = Field(examples=["GEO Insight API"])
    environment: str = Field(examples=["local"])
    version: str = Field(examples=["0.1.0"])
