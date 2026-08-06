"""
Application entrypoint.

Builds and configures the FastAPI app via an `create_app()` factory (rather
than a bare module-level `app`), which keeps the app easily testable
(tests can call `create_app()` with overridden settings) and avoids import-
time side effects.

Run locally with:
    uvicorn app.main:app --reload --port 8000

or simply:
    python -m app.main
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes import audit, discovery, health
from app.utils.logger import configure_logging, get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown hooks. Currently just logs; will grow to manage
    shared resources (e.g. an httpx.AsyncClient connection pool) once
    crawling is implemented."""
    settings = get_settings()
    logger.info(
        "Starting %s in '%s' environment",
        settings.app_name,
        settings.app_env,
    )
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Application factory."""
    configure_logging()
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description="API for auditing websites for Generative Engine Optimization (GEO).",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # --- CORS ---------------------------------------------------------------
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Routers --------------------------------------------------------------
    app.include_router(health.router, prefix=settings.api_v1_prefix)
    app.include_router(audit.router, prefix=settings.api_v1_prefix)
    app.include_router(discovery.router, prefix=settings.api_v1_prefix)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )