from functools import lru_cache
from typing import Literal

try:  # pragma: no cover - optional dependency resolution for linters
    from pydantic_settings import BaseSettings, SettingsConfigDict  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    from pydantic import BaseSettings  # type: ignore

    SettingsConfigDict = dict  # type: ignore


class Settings(BaseSettings):
    """Application configuration sourced from environment variables."""

    # Application
    app_name: str = "Agro Dala.IA Backend"
    environment: Literal["development", "staging", "production"] = "development"
    version: str = "0.1.0"
    log_level: str = "info"

    # Database
    database_url: str = "postgresql://user:pass@localhost:5432/agrodala"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Object Storage (S3)
    s3_endpoint: str = "https://s3.amazonaws.com"
    s3_bucket: str = "agrodala"
    s3_access_key: str = ""
    s3_secret_key: str = ""

    # External APIs
    openweather_api_key: str = ""

    # Security
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
