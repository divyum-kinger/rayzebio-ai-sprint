"""Service configuration, read from environment variables (prefix REGISTRAR_) or a local .env file."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="REGISTRAR_", env_file=".env", extra="ignore", populate_by_name=True
    )

    service_name: str = "compound-registrar"
    service_version: str = "0.1.0"
    # Which chemistry engine, with the similarity index that goes with it: "mock" replays the contract
    # fixtures; "rdkit" is the RDKit engine with the Morgan/Tanimoto index.
    chemistry_engine: Literal["mock", "rdkit"] = "rdkit"
    # Where the mock engine reads the contract fixtures; None = search above the code.
    mock_fixtures_dir: Path | None = None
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

    # --- Persistence -----------------------------------------------------------------
    database_url: str = "sqlite:///./registrar.db"
    # UUIDv5 namespace for form IDs: the one the contract fixtures were built with
    # (form_id = uuid5(namespace, "<registration_id>|<components JSON>"), see db/ids.py).
    # tests/test_form_ids.py regenerates every fixture form ID with it.
    form_id_namespace: UUID = UUID("3c444816-1746-5870-80a1-48342cb3818c")


@lru_cache
def get_settings() -> Settings:
    """Read settings once and reuse them."""
    return Settings()
