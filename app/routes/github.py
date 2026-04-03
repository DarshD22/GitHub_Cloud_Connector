"""
GitHub API routes.

Routes are thin by design — they validate input (Pydantic), delegate to the
service layer, and serialise the response.  No GitHub API logic lives here.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.config import Settings, get_settings
from app.models.schemas import (
    CreateIssueRequest,
    CreateIssueResponse,
    IssueResponse,
    RepositoryResponse,
)
from app.services.github_service import GitHubService

router = APIRouter(prefix="/github", tags=["GitHub"])

# ---------------------------------------------------------------------------
# Dependency helpers
# ---------------------------------------------------------------------------

def get_github_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> GitHubService:
    """FastAPI dependency that returns a GitHubService bound to current settings."""
    return GitHubService(settings)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get(
    "/repos",
    response_model=list[RepositoryResponse],
    summary="List public repositories for a GitHub user",
    response_description="Array of repository objects",
)
async def get_user_repos(
    username: Annotated[
        str,
        Query(min_length=1, description="GitHub username, e.g. octocat"),
    ],
    service: Annotated[GitHubService, Depends(get_github_service)],
) -> list[RepositoryResponse]:
    """
    Retrieve the public repositories that belong to **username**.

    - Sorted by most-recently updated.
    - Returns up to 100 repositories per call.
    """
    async with service:
        raw = await service.get_user_repos(username)

    return [RepositoryResponse(**repo) for repo in raw]


@router.get(
    "/issues",
    response_model=list[IssueResponse],
    summary="List open issues in a repository",
    response_description="Array of issue objects",
)
async def get_repo_issues(
    owner: Annotated[
        str,
        Query(min_length=1, description="Repository owner login, e.g. octocat"),
    ],
    repo: Annotated[
        str,
        Query(min_length=1, description="Repository name, e.g. Hello-World"),
    ],
    service: Annotated[GitHubService, Depends(get_github_service)],
) -> list[IssueResponse]:
    """
    List all **open** issues for the repository identified by *owner/repo*.

    Pull requests are excluded from the result set.
    """
    async with service:
        raw = await service.get_repo_issues(owner, repo)

    # GitHub includes PRs in the issues endpoint; filter them out
    issues_only = [item for item in raw if "pull_request" not in item]
    return [IssueResponse(**issue) for issue in issues_only]


@router.post(
    "/create-issue",
    response_model=CreateIssueResponse,
    status_code=201,
    summary="Create a new issue in a repository",
    response_description="The newly created issue",
)
async def create_issue(
    payload: CreateIssueRequest,
    service: Annotated[GitHubService, Depends(get_github_service)],
) -> CreateIssueResponse:
    """
    Create a GitHub issue in the repository identified by **owner/repo**.

    The authenticated user (PAT owner) must have write access to the
    repository for this call to succeed.
    """
    async with service:
        raw = await service.create_issue(
            owner=payload.owner,
            repo=payload.repo,
            title=payload.title,
            body=payload.body,
        )

    return CreateIssueResponse(**raw)
