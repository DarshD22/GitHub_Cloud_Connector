"""
Custom exception classes and FastAPI exception handlers.

Centralises all error types so routes stay clean and error responses
are consistent across the entire API.
"""

from fastapi import Request
from fastapi.responses import JSONResponse


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------

class GitHubConnectorError(Exception):
    """Base class for all GitHub Connector errors."""
    status_code: int = 500
    detail: str = "An unexpected error occurred."

    def __init__(self, detail: str | None = None):
        self.detail = detail or self.__class__.detail
        super().__init__(self.detail)


class UnauthorizedError(GitHubConnectorError):
    """Raised when GitHub returns 401 – bad or missing PAT."""
    status_code = 401
    detail = "GitHub authentication failed. Check your Personal Access Token."


class NotFoundError(GitHubConnectorError):
    """Raised when a requested GitHub resource does not exist (404)."""
    status_code = 404
    detail = "The requested GitHub resource was not found."


class RateLimitError(GitHubConnectorError):
    """Raised when GitHub API rate limit is exceeded (403/429)."""
    status_code = 429
    detail = "GitHub API rate limit exceeded. Please wait and retry."


class ValidationError(GitHubConnectorError):
    """Raised for invalid request payloads caught at the service layer."""
    status_code = 422
    detail = "Request validation failed."


class GitHubAPIError(GitHubConnectorError):
    """Generic upstream GitHub API error."""
    status_code = 502
    detail = "Upstream GitHub API returned an unexpected error."


# ---------------------------------------------------------------------------
# FastAPI exception handlers
# ---------------------------------------------------------------------------

async def github_connector_exception_handler(
    request: Request,
    exc: GitHubConnectorError,
) -> JSONResponse:
    """
    Global handler that converts any GitHubConnectorError subclass into a
    structured JSON error response.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.__class__.__name__,
            "detail": exc.detail,
            "path": str(request.url),
        },
    )
