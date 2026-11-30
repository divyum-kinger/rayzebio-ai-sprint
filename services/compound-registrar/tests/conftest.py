"""Shared pytest fixtures. pytest loads this file automatically."""

import json
import os
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# Tests use their own throwaway secret, set BEFORE the app is imported (app.main
# builds the app at import time and refuses to start without a secret).
TEST_JWT_SECRET = "test-only-secret-not-used-anywhere-else-0123456789"
os.environ["REGISTRAR_JWT_SECRET"] = TEST_JWT_SECRET
# The original tests describe the fixture-only mock engine; select it explicitly now that rdkit is the default.
os.environ["REGISTRAR_CHEMISTRY_ENGINE"] = "mock"
# The import-time app (app.main.app) gets a throwaway database, never ./registrar.db.
import tempfile  # noqa: E402

os.environ["REGISTRAR_DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "import-time.db")

import jwt  # noqa: E402
import pytest  # noqa: E402
from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from jsonschema import Draft202012Validator  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from app.api.envelope import success_response  # noqa: E402
from app.config import Settings, get_settings  # noqa: E402
from app.main import create_app  # noqa: E402

BASE = "/api/v1/ai/compound-registrar"
REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPO_ROOT / "contracts" / "compound.schema.json"


def make_token(
    role: str | None = "CHEMIST",
    sub: str | None = "test-user",
    expires_in: timedelta | None = timedelta(minutes=5),
    secret: str = TEST_JWT_SECRET,
    algorithm: str = "HS256",
) -> str:
    """Build a JWT for tests. Pass None to leave a claim out."""
    claims: dict[str, Any] = {}
    if sub is not None:
        claims["sub"] = sub
    if role is not None:
        claims["role"] = role
    if expires_in is not None:
        claims["exp"] = datetime.now(timezone.utc) + expires_in
    return jwt.encode(claims, secret, algorithm=algorithm)


def auth(role: str = "CHEMIST") -> dict[str, str]:
    """Authorization header for a role, e.g. client.post(url, json=..., headers=auth("VIEWER"))."""
    return {"Authorization": f"Bearer {make_token(role=role)}"}


@pytest.fixture(scope="session")
def contract_schema() -> dict[str, Any]:
    """Ansh's shared contract: contracts/compound.schema.json."""
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def assert_envelope(contract_schema: dict[str, Any]) -> Callable[[dict[str, Any]], None]:
    """Check a response body against the contract's envelope (schema root = ApiResponse)."""
    validator = Draft202012Validator(contract_schema)

    def _check(body: dict[str, Any]) -> None:
        errors = sorted(validator.iter_errors(body), key=str)
        assert not errors, "Envelope violates contract:\n" + "\n".join(e.message for e in errors)

    return _check


@pytest.fixture(scope="session")
def assert_matches_def(contract_schema: dict[str, Any]) -> Callable[[dict[str, Any], str], None]:
    """Check a JSON value against one contract definition, e.g. "RegistrationResult"."""

    def _check(value: dict[str, Any], definition: str) -> None:
        schema = {**contract_schema, "$ref": f"#/$defs/{definition}"}
        errors = sorted(Draft202012Validator(schema).iter_errors(value), key=str)
        assert not errors, f"Value violates #/$defs/{definition}:\n" + "\n".join(e.message for e in errors)

    return _check


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Settings with a fresh, empty SQLite database for this test only."""
    return get_settings().model_copy(update={"database_url": f"sqlite:///{tmp_path / 'test.db'}"})


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings=settings)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


class EchoBody(BaseModel):
    smiles: str


@pytest.fixture
def test_routes_client() -> TestClient:
    """App with extra test-only routes, to exercise 422 and 500 handling before real endpoints exist."""
    app = create_app()

    @app.post("/_test/echo")
    def echo(request: Request, body: EchoBody) -> JSONResponse:
        return success_response(request, {"received": True})

    @app.get("/_test/boom")
    def boom() -> None:
        raise RuntimeError("secret internal detail")

    return TestClient(app)
