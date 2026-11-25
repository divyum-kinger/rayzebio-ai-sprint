"""Service configuration, read from environment variables (prefix REGISTRAR_)."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="REGISTRAR_", env_file=".env", extra="ignore")

    service_name: str = "compound-registrar"
    service_version: str = "0.1.0"
    # Which chemistry engine to use. Only "mock" exists until Ansh's RDKit engine is added.
    chemistry_engine: Literal["mock"] = "mock"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Read settings once and reuse them."""
    return Settings()
