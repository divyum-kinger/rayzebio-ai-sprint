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

    def version_for_mode(self, mode: str) -> str:
        """meta.model_version for a given answer mode: "baseline" or "llm", e.g. onerayze-assistant-0.1.0+llm."""
        return f"{self.service_name}-{self.service_version}+{mode.lower()}"

    @property
    def model_version(self) -> str:
        """The configured model version, used by every response that has no answer of its own.

        "+llm" when an OpenRouter key is set (the search then tries the LLM answer),
        otherwise "+baseline". This matches how app.retrieval.ask() chooses its mode.
        A /ask response overrides it with the mode its answer really used (see build_meta).
        """
        mode = "llm" if os.environ.get("OPENROUTER_API_KEY", "") != "" else "baseline"
        return self.version_for_mode(mode)


@lru_cache
def get_settings() -> Settings:
    """Read settings once and reuse them."""
    return Settings()
