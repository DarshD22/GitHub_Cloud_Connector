"""
Core configuration module.
Loads environment variables using python-dotenv and exposes
typed settings for the rest of the application.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    # GitHub Personal Access Token – NEVER hard-coded
    github_token: str

    # Optional tunables
    github_api_base_url: str = "https://api.github.com"
    app_title: str = "GitHub Cloud Connector"
    app_version: str = "1.0.0"
    debug: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache()
def get_settings() -> Settings:
    """
    Return a cached Settings instance.
    Using lru_cache means the .env file is parsed only once per process.
    """
    return Settings()
