"""Central configuration for SovereignLab using Pydantic Settings."""
from __future__ import annotations

import os
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ollama_host: str = Field("http://localhost:11434", alias="OLLAMA_HOST")
    db_path: Path = Field(BASE_DIR / "data" / "sovereignlab.db", alias="DB_PATH")
    dataset_cache_dir: Path = Field(BASE_DIR / "data" / "cache", alias="DATASET_CACHE_DIR")
    telemetry_enabled: bool = Field(False, alias="TELEMETRY_ENABLED")

    # API keys — never logged
    openai_api_key: str | None = Field(None, alias="OPENAI_API_KEY")
    anthropic_api_key: str | None = Field(None, alias="ANTHROPIC_API_KEY")

    def redacted(self) -> dict:
        """Return settings dict with secrets replaced."""
        d = {
            "ollama_host": self.ollama_host,
            "db_path": str(self.db_path),
            "dataset_cache_dir": str(self.dataset_cache_dir),
            "telemetry_enabled": self.telemetry_enabled,
            "openai_api_key": "***" if self.openai_api_key else None,
            "anthropic_api_key": "***" if self.anthropic_api_key else None,
        }
        return d


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
        # Ensure directories exist
        _settings.db_path.parent.mkdir(parents=True, exist_ok=True)
        _settings.dataset_cache_dir.mkdir(parents=True, exist_ok=True)
    return _settings
