"""Service configuration, read from environment variables (prefix ONERAYZE_) or a local .env file."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ONERAYZE_", env_file=".env", extra="ignore", populate_by_name=True
    )

    service_name: str = "onerayze-assistant"
    service_version: str = "0.1.0"
    log_level: str = "INFO"

    # --- JWT ---------------------------------------------------------------------
    # The dev secret comes from the platform's .env.example (brief). It is never
    # hard-coded. Accepts ONERAYZE_JWT_SECRET, or JWT_SECRET in case the shared
    # .env.example uses that name. SecretStr keeps it out of logs and error output.
    jwt_secret: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("ONERAYZE_JWT_SECRET", "JWT_SECRET")
    )
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"  # assumption Q5: confirm with platform
    jwt_require_exp: bool = True  # tokens must expire
    jwt_leeway_seconds: int = 10  # tolerance for small clock differences

    # --- Audit -------------------------------------------------------------------
    # One JSON line per ingest is appended here and never rewritten (GxP rule).
    audit_log_path: Path = Path("audit.log")

    @property
    def model_version(self) -> str:
        """Value for meta.model_version, e.g. onerayze-assistant-0.1.0+baseline.

        "+llm" when an OpenRouter key is set (the search then uses the LLM answer),
        otherwise "+baseline". This matches how app.retrieval.ask() chooses its mode.
        """
        mode = "llm" if os.environ.get("OPENROUTER_API_KEY", "") != "" else "baseline"
        return f"{self.service_name}-{self.service_version}+{mode}"


@lru_cache
def get_settings() -> Settings:
    """Read settings once and reuse them."""
    return Settings()
