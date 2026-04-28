"""Application settings loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _csv_or_list(value: str | list[str]) -> list[str]:
    if isinstance(value, list):
        return value
    return [item.strip() for item in value.split(",") if item.strip()]


class AppSettings(BaseSettings):
    """Runtime settings shared by the API and core services."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Sherlock OpenAI Agents"
    app_version: str = "0.1.0"
    app_description: str = "Open-source FastAPI and React platform for OpenAI Agents workflows."

    host: str = "0.0.0.0"
    port: Annotated[int, Field(ge=1, le=65535)] = 8000
    debug: bool = True
    agent_log_level: str = "INFO"

    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    session_timeout: Annotated[int, Field(gt=0)] = 3600
    session_history_limit: Annotated[int, Field(gt=0)] = 20

    upload_max_size: Annotated[int, Field(gt=0)] = 10 * 1024 * 1024
    upload_allowed_extensions: list[str] = [
        ".xlsx",
        ".xls",
        ".csv",
        ".pdf",
        ".txt",
        ".docx",
        ".pptx",
        ".xmind",
        ".png",
        ".jpg",
        ".jpeg",
    ]

    sandbox_root: str | None = Field(
        default=None,
        validation_alias=AliasChoices("SANDBOX_ROOT", "AGENT_SANDBOX_ROOT"),
    )

    @field_validator("cors_origins", "upload_allowed_extensions", mode="before")
    @classmethod
    def parse_csv_settings(cls, value: str | list[str]) -> list[str]:
        return _csv_or_list(value)

    @field_validator("upload_allowed_extensions")
    @classmethod
    def normalize_extensions(cls, value: list[str]) -> list[str]:
        return [item.lower() if item.startswith(".") else f".{item.lower()}" for item in value]

    def resolved_sandbox_root(self) -> Path | None:
        if not self.sandbox_root:
            return None
        return Path(self.sandbox_root).expanduser().resolve()


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()
