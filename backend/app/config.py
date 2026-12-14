"""Application configuration.

All credentials are read from the environment (or a local .env file). Nothing
sensitive is ever sent to the browser: the frontend only learns whether a
provider is configured, never the key itself.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="FABRICSPEC_",
        env_file=(REPO_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "FabricSpec"
    app_version: str = "0.1.0"
    schema_version: str = "1.0.0"
    environment: str = "development"

    # Storage
    data_dir: Path = BACKEND_DIR / "data"
    database_url: str = ""  # reserved; SQLite path is derived from data_dir

    # Inference provider
    provider: str = "opencode-go"
    model: str = "gemini-4-argon"
    opencode_api_key: str = ""
    opencode_base_url: str = "https://opencode.ai/inference/go"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str = ""
    request_timeout_s: int = 150
    max_retries: int = 2
    max_output_tokens: int = 6000
    # Go requires a stable conversation identifier for routing/caching.
    provider_session_prefix: str = "fabricspec"

    # Uploads
    max_images_per_analysis: int = 12
    max_image_bytes: int = 15 * 1024 * 1024
    image_max_dimension: int = 1600
    thumbnail_max_dimension: int = 560

    # Report generation
    report_llm_enabled: bool = True
    report_llm_timeout_s: int = 60

    # Demonstration fixtures are only enabled explicitly. They are always
    # labelled "fixture" in the API and UI and never presented as inference.
    allow_fixture_mode: bool = False
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @field_validator("data_dir", mode="before")
    @classmethod
    def _resolve_data_dir(cls, value: object) -> Path:
        path = Path(str(value))
        return path if path.is_absolute() else (BACKEND_DIR / path).resolve()

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "fabricspec.db"

    @property
    def templates_dir(self) -> Path:
        return Path(__file__).resolve().parent / "templates"

    @property
    def samples_dir(self) -> Path:
        return self.data_dir / "samples"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def public_config(self) -> dict[str, object]:
        """Configuration safe to expose to the browser."""
        return {
            "appName": self.app_name,
            "appVersion": self.app_version,
            "schemaVersion": self.schema_version,
            "environment": self.environment,
            "provider": self.provider,
            "model": self.model,
            "providerConfigured": self.provider_configured,
            "fixtureMode": self.fixture_mode_active,
            "maxImagesPerAnalysis": self.max_images_per_analysis,
            "maxImageBytes": self.max_image_bytes,
            "reportLlmEnabled": self.report_llm_enabled,
            "reportLlmConfigured": self.provider_configured and self.report_llm_enabled,
        }

    @property
    def provider_configured(self) -> bool:
        if self.provider == "opencode-go":
            return bool(self.opencode_api_key.strip())
        if self.provider == "openai-compatible":
            return bool(self.openai_api_key.strip())
        if self.provider == "fixture":
            return True
        return False

    @property
    def fixture_mode_active(self) -> bool:
        return self.provider == "fixture" and self.allow_fixture_mode

    def ensure_directories(self) -> None:
        for path in (self.data_dir, self.uploads_dir, self.samples_dir):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
