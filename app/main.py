"""
GitHub Cloud Connector — FastAPI application entry point.

Responsibilities:
  - Create and configure the FastAPI app instance.
  - Register routers.
  - Register global exception handlers.
  - Expose a health-check endpoint.
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routes.github import router as github_router
from app.utils.exceptions import (
    GitHubConnectorError,
    github_connector_exception_handler,
)

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Settings (validated at startup; will raise if GITHUB_TOKEN is missing)
# ---------------------------------------------------------------------------
settings = get_settings()

# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_title,
        version=settings.app_version,
        description=(
            "A production-quality connector that exposes GitHub REST API "
            "operations as clean, typed FastAPI endpoints."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ---- CORS (restrict in production) ------------------------------------
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],   # tighten this in a real deployment
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---- Global exception handlers ----------------------------------------
    app.add_exception_handler(
        GitHubConnectorError,
        github_connector_exception_handler,  # type: ignore[arg-type]
    )

    # ---- Routers ----------------------------------------------------------
    app.include_router(github_router)

    # ---- Health check ------------------------------------------------------
    @app.get("/health", tags=["Health"], summary="Health check")
    async def health() -> dict:
        """Returns 200 OK when the service is running."""
        return {"status": "ok", "version": settings.app_version}

    logger.info("Application '%s' v%s ready.", settings.app_title, settings.app_version)
    return app


app = create_app()
