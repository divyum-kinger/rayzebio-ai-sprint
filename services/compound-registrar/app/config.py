"""Service configuration, read from environment variables (prefix REGISTRAR_) or a local .env file."""

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="REGISTRAR_", env_file=".env", extra="ignore", populate_by_name=True
    )

    service_name: str = "compound-registrar"
    service_version: str = "0.1.0"
    # Which chemistry engine to use. Only "mock" exists until Ansh's RDKit engine is added.
    chemistry_engine: Literal["mock"] = "mock"
    log_level: str = "INFO"

    # --- JWT ---------------------------------------------------------------------
    # The dev secret comes from the platform's .env.example (brief). It is never
    # hard-coded. Accepts REGISTRAR_JWT_SECRET, or JWT_SECRET in case the shared
    # .env.example uses that name. SecretStr keeps it out of logs and error output.
    jwt_secret: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("REGISTRAR_JWT_SECRET", "JWT_SECRET")
    )
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"  # assumption: confirm with platform
    jwt_require_exp: bool = True  # tokens must expire; set false only if platform dev tokens have no exp
    jwt_leeway_seconds: int = 10  # tolerance for small clock differences


@lru_cache
def get_settings() -> Settings:
    """Read settings once and reuse them."""
    return Settings()
