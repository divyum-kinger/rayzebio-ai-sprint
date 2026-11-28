"""Shared pytest fixtures. pytest loads this file automatically."""

import json
import os
import tempfile
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

# Tests use their own throwaway secret and audit file, set BEFORE the app is imported
# (app.main builds the app at import time and refuses to start without a secret).
# No OpenRouter key either: the tests must never call an LLM or the network.
os.environ["ONERAYZE_JWT_SECRET"] = "test-only-secret-not-used-anywhere-else-0123456789-0123456789-abcdef"
os.environ["ONERAYZE_AUDIT_LOG_PATH"] = str(Path(tempfile.mkdtemp(prefix="onerayze-test-")) / "audit.log")
os.environ.pop("OPENROUTER_API_KEY", None)

import pytest  # noqa: E402
from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from jsonschema import Draft202012Validator, FormatChecker  # noqa: E402

from app.api.envelope import success_response  # noqa: E402
from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.retrieval import retriever  # noqa: E402
from tests.helpers import SCHEMA_PATH  # noqa: E402


@pytest.fixture(autouse=True)
def isolate_search_index(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Ingest tests add and change sections in the shared search index; put it back after every test.

    Also makes sure no test can reach an LLM, even if the developer has OPENROUTER_API_KEY set.
    """
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    saved = [dict(chunk) for chunk in retriever.CHUNKS]
    yield
    retriever.CHUNKS[:] = saved  # same list object, so every module that imported it sees the reset


@pytest.fixture(scope="session")
def contract_schema() -> dict[str, Any]:
    """Our shared contract: contracts/onerayze.schema.json."""
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def assert_envelope(contract_schema: dict[str, Any]) -> Callable[[dict[str, Any]], None]:
    """Check a response body against the contract's envelope (schema root = ApiResponse)."""
    validator = Draft202012Validator(contract_schema, format_checker=FormatChecker())

    def _check(body: dict[str, Any]) -> None:
        errors = sorted(validator.iter_errors(body), key=str)
        assert not errors, "Envelope violates contract:\n" + "\n".join(e.message for e in errors)

    return _check


@pytest.fixture(scope="session")
def assert_matches_def(contract_schema: dict[str, Any]) -> Callable[[Any, str], None]:
    """Check a value against one definition of the contract, for example "AskResponse" or "AskRequest"."""

    def _check(value: Any, definition: str) -> None:
        validator = Draft202012Validator(
            {"$ref": f"#/$defs/{definition}", "$defs": contract_schema["$defs"]}, format_checker=FormatChecker()
        )
        errors = sorted(validator.iter_errors(value), key=str)
        assert not errors, f"Violates contract definition {definition}:\n" + "\n".join(e.message for e in errors)

    return _check


@pytest.fixture(scope="session")
def assert_response(
    assert_envelope: Callable[[dict[str, Any]], None], assert_matches_def: Callable[[Any, str], None]
) -> Callable[[dict[str, Any], str], None]:
    """Check a response body against the envelope AND its endpoint's response definition."""

    def _check(body: dict[str, Any], definition: str) -> None:
        assert_envelope(body)
        assert_matches_def(body, definition)

    return _check


@pytest.fixture
def app(tmp_path: Path) -> FastAPI:
    """A fresh app: its own document registry and its own empty audit file."""
    return create_app(settings=Settings(audit_log_path=tmp_path / "audit.log"))


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


@pytest.fixture
def audit_path(app: FastAPI) -> Path:
    return app.state.audit_log.path


@pytest.fixture
def test_routes_client(tmp_path: Path) -> TestClient:
    """App with extra test-only routes, to exercise the 500 handler before real failures exist."""
    app = create_app(settings=Settings(audit_log_path=tmp_path / "audit.log"))

    @app.get("/_test/boom")
    def boom() -> None:
        raise RuntimeError("secret internal detail")

    @app.post("/_test/echo")
    def echo(request: Request) -> JSONResponse:
        return success_response(request, {"received": True})

    # raise_server_exceptions=False: the 500 handler must answer, not re-raise into the test
    return TestClient(app, raise_server_exceptions=False)
