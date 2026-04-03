"""
Pydantic schemas for request validation and response serialisation.

All public models are exported from this module so routes and services
only need a single import path.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class CreateIssueRequest(BaseModel):
    """Payload for POST /create-issue."""

    owner: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="GitHub username or organisation that owns the repository.",
        examples=["octocat"],
    )
    repo: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Repository name (without the owner prefix).",
        examples=["Hello-World"],
    )
    title: str = Field(
        ...,
        min_length=1,
        max_length=256,
        description="Short, descriptive title for the issue.",
        examples=["Bug: login page crashes on Safari"],
    )
    body: str = Field(
        default="",
        max_length=65536,
        description="Markdown body of the issue.",
        examples=["Steps to reproduce…"],
    )

    @field_validator("owner", "repo")
    @classmethod
    def no_whitespace(cls, value: str) -> str:
        """GitHub identifiers must not contain whitespace."""
        if " " in value:
            raise ValueError("must not contain spaces")
        return value


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------

class RepositoryResponse(BaseModel):
    """Minimal representation of a GitHub repository."""

    id: int
    name: str
    full_name: str
    description: Optional[str] = None
    html_url: str
    stargazers_count: int
    forks_count: int
    open_issues_count: int
    language: Optional[str] = None
    private: bool
    created_at: datetime
    updated_at: datetime


class IssueUserResponse(BaseModel):
    """Minimal representation of the user who created an issue."""

    login: str
    html_url: str


class IssueResponse(BaseModel):
    """Minimal representation of a GitHub issue."""

    id: int
    number: int
    title: str
    body: Optional[str] = None
    state: str
    html_url: str
    user: IssueUserResponse
    created_at: datetime
    updated_at: datetime


class CreateIssueResponse(BaseModel):
    """Response returned after successfully creating an issue."""

    id: int
    number: int
    title: str
    html_url: str
    state: str
    created_at: datetime
