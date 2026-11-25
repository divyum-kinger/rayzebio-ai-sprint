"""Shared pytest fixtures. pytest loads this file automatically."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from pydantic import BaseModel

from app.api.envelope import success_response
from app.main import create_app

BASE = "/api/v1/ai/compound-registrar"
REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPO_ROOT / "contracts" / "compound.schema.json"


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
def app() -> FastAPI:
    return create_app()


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
