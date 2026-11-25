"""Service configuration, read from environment variables (prefix REGISTRAR_)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="REGISTRAR_", env_file=".env", extra="ignore")

    service_name: str = "compound-registrar"
    service_version: str = "0.1.0"
    # Version of the chemistry engine. "mock" until Ansh's RDKit engine is wired in,
    # then it becomes e.g. "rdkit-2025.09.2" (matches the contract fixtures).
    engine_version: str = "mock"
    log_level: str = "INFO"

    @property
    def model_version(self) -> str:
        """Value for meta.model_version, e.g. compound-registrar-0.1.0+rdkit-2025.09.2."""
        return f"{self.service_name}-{self.service_version}+{self.engine_version}"


@lru_cache
def get_settings() -> Settings:
    """Read settings once and reuse them."""
    return Settings()
