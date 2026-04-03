"""
GitHub Service — encapsulates all communication with api.github.com.

Design principles:
  - One reusable async httpx.AsyncClient (managed via context manager or DI).
  - All HTTP errors are mapped to domain exceptions from utils.exceptions.
  - No business logic leaks into routes; routes are thin orchestrators.
"""

import logging
from typing import Any

import httpx

from app.core.config import Settings
from app.utils.exceptions import (
    GitHubAPIError,
    NotFoundError,
    RateLimitError,
    UnauthorizedError,
)

logger = logging.getLogger(__name__)


class GitHubService:
    """
    Async service class for GitHub REST API v3.

    Usage (FastAPI dependency):
        async with GitHubService(settings) as svc:
            repos = await svc.get_user_repos("octocat")
    """

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.github_api_base_url.rstrip("/")
        self._headers = {
            "Accept": "application/vnd.github+json",
            # PAT loaded securely from the environment — never hard-coded
            "Authorization": f"Bearer {settings.github_token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        # Timeout: 10 s connect, 30 s read
        self._client: httpx.AsyncClient | None = None

    # ------------------------------------------------------------------
    # Async context manager — allows `async with GitHubService(...) as s`
    # ------------------------------------------------------------------

    async def __aenter__(self) -> "GitHubService":
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers=self._headers,
            timeout=httpx.Timeout(connect=10.0, read=30.0, write=10.0, pool=5.0),
        )
        return self

    async def __aexit__(self, *_: Any) -> None:
        if self._client:
            await self._client.aclose()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ensure_client(self) -> httpx.AsyncClient:
        """Guard: raise if the service was not used as a context manager."""
        if self._client is None:
            raise RuntimeError(
                "GitHubService must be used as an async context manager."
            )
        return self._client

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> dict | list:
        """
        Perform an HTTP request and map GitHub error codes to domain exceptions.

        Args:
            method: HTTP verb (GET, POST, …).
            path:   API path relative to base URL, e.g. '/users/octocat/repos'.
            **kwargs: Forwarded to httpx.AsyncClient.request().

        Returns:
            Parsed JSON body (dict or list).

        Raises:
            UnauthorizedError: GitHub returned 401.
            NotFoundError:     GitHub returned 404.
            RateLimitError:    GitHub returned 403 (rate-limited) or 429.
            GitHubAPIError:    Any other non-2xx response.
        """
        client = self._ensure_client()

        try:
            response = await client.request(method, path, **kwargs)
        except httpx.TimeoutException as exc:
            logger.error("Request to GitHub timed out: %s %s — %s", method, path, exc)
            raise GitHubAPIError("GitHub API request timed out.") from exc
        except httpx.RequestError as exc:
            logger.error("Network error calling GitHub: %s", exc)
            raise GitHubAPIError(f"Network error: {exc}") from exc

        logger.debug("GitHub %s %s → %s", method, path, response.status_code)

        if response.is_success:
            # 204 No Content has no body
            if response.status_code == 204:
                return {}
            return response.json()

        # Map HTTP error codes to domain exceptions
        match response.status_code:
            case 401:
                raise UnauthorizedError()
            case 404:
                raise NotFoundError()
            case 403:
                # GitHub uses 403 for rate-limit exceeded (X-RateLimit-Remaining: 0)
                remaining = response.headers.get("X-RateLimit-Remaining", "1")
                if remaining == "0":
                    raise RateLimitError()
                raise GitHubAPIError(
                    f"GitHub returned 403 Forbidden: {response.text[:200]}"
                )
            case 422:
                body = response.json()
                msg = body.get("message", "Unprocessable Entity")
                raise GitHubAPIError(f"GitHub validation error: {msg}")
            case 429:
                raise RateLimitError()
            case _:
                raise GitHubAPIError(
                    f"GitHub API error {response.status_code}: {response.text[:200]}"
                )

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    async def get_user_repos(self, username: str) -> list[dict]:
        """
        Fetch the public repositories of a GitHub user.

        Args:
            username: GitHub login, e.g. 'octocat'.

        Returns:
            List of repository objects as returned by GitHub.
        """
        logger.info("Fetching repos for user: %s", username)
        return await self._request(  # type: ignore[return-value]
            "GET",
            f"/users/{username}/repos",
            params={"type": "public", "per_page": 100, "sort": "updated"},
        )

    async def get_repo_issues(self, owner: str, repo: str) -> list[dict]:
        """
        List open issues for a repository.

        Args:
            owner: Repository owner login.
            repo:  Repository name.

        Returns:
            List of issue objects as returned by GitHub.
        """
        logger.info("Fetching issues for %s/%s", owner, repo)
        return await self._request(  # type: ignore[return-value]
            "GET",
            f"/repos/{owner}/{repo}/issues",
            params={"state": "open", "per_page": 100},
        )

    async def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str = "",
    ) -> dict:
        """
        Create a new issue in a repository.

        Args:
            owner: Repository owner login.
            repo:  Repository name.
            title: Issue title (required by GitHub).
            body:  Issue body in Markdown (optional).

        Returns:
            Created issue object as returned by GitHub.
        """
        logger.info("Creating issue in %s/%s: %r", owner, repo, title)
        return await self._request(  # type: ignore[return-value]
            "POST",
            f"/repos/{owner}/{repo}/issues",
            json={"title": title, "body": body},
        )
