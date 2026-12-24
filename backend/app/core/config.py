"""Application settings, read from environment variables / .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./syncx.db"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = Field(60, ge=5, le=1440)
    cors_origins: str = "http://localhost:3000,http://localhost:5173"
    chat_rate_limit_per_minute: int = Field(30, ge=1)
    login_rate_limit_per_minute: int = Field(5, ge=1)
    public_rate_limit_per_minute: int = Field(120, ge=1)
    timezone: str = "Asia/Karachi"
    log_level: str = "INFO"
    enable_docs: bool = True

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        """Hosting platforms often give postgres:// URLs; point them at psycopg 3."""
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix):]
        return value

    @field_validator("jwt_secret")
    @classmethod
    def strong_secret(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return value

    @model_validator(mode="after")
    def production_rules(self) -> "Settings":
        if self.app_env == "production":
            if "*" in self.cors_list:
                raise ValueError("CORS_ORIGINS must list exact origins in production")
            if self.database_url.startswith("sqlite"):
                raise ValueError("Use PostgreSQL in production")
        return self

    @property
    def cors_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
