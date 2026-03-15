from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CLISettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    backend_base_url: str = Field(
        default="http://127.0.0.1:8000",
        alias="PRISM_BACKEND_URL",
    )
    http_timeout_seconds: int = Field(
        default=30,
        alias="PRISM_HTTP_TIMEOUT_SECONDS",
    )
