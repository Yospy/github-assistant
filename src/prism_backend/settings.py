from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    github_username: str = Field(alias="GITHUB_USERNAME")
    github_personal_token: str | None = Field(default=None, alias="GITHUB_PERSONAL_TOKEN")
    github_app_id: int = Field(alias="GITHUB_APP_ID")
    github_app_client_id: str | None = Field(default=None, alias="GITHUB_APP_CLIENT_ID")
    github_app_private_key_path: Path = Field(alias="GITHUB_APP_PRIVATE_KEY_PATH")
    github_webhook_secret: str = Field(alias="GITHUB_WEBHOOK_SECRET")
    github_webhook_url: str | None = Field(default=None, alias="GITHUB_WEBHOOK_URL")
    github_api_url: str = Field(default="https://api.github.com", alias="GITHUB_API_URL")
    github_app_installation_id: int | None = Field(default=None, alias="GITHUB_APP_INSTALLATION_ID")

    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4.1-mini", alias="OPENAI_MODEL")

    database_url: str = Field(default="sqlite:///data/prism.db", alias="DATABASE_URL")
    weekly_report_day_of_week: str = Field(default="mon", alias="WEEKLY_REPORT_DAY_OF_WEEK")
    weekly_report_hour: int = Field(default=9, alias="WEEKLY_REPORT_HOUR")
    weekly_report_minute: int = Field(default=0, alias="WEEKLY_REPORT_MINUTE")
    default_backfill_days: int = Field(default=120, alias="DEFAULT_BACKFILL_DAYS")

    def ensure_paths(self) -> None:
        self.github_app_private_key_path = self.github_app_private_key_path.expanduser().resolve()
        if not self.github_app_private_key_path.exists():
            raise FileNotFoundError(
                f"GitHub App private key not found: {self.github_app_private_key_path}"
            )
        if self.database_url.startswith("sqlite:///"):
            db_path = Path(self.database_url.removeprefix("sqlite:///"))
            if not db_path.is_absolute():
                db_path = Path.cwd() / db_path
            db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_paths()
    return settings
