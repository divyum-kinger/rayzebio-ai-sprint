"""Small helpers shared by the tests (tokens, fixture files, constants)."""

import json
import time
from pathlib import Path
from typing import Any

import jwt

BASE = "/api/v1/ai/onerayze-assistant"
TEST_JWT_SECRET = "test-only-secret-not-used-anywhere-else-0123456789-0123456789-abcdef"

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPO_ROOT / "contracts" / "onerayze.schema.json"
FIXTURES_DIR = REPO_ROOT / "contracts" / "fixtures" / "onerayze-assistant"
TESTSET_PATH = REPO_ROOT / "data" / "onerayze" / "testset" / "questions.jsonl"

ROLES = ["EMPLOYEE", "MANUFACTURING", "CLINICAL", "QA"]


def make_token(
    roles: list[str] | None = None,
    *,
    role: str | None = None,
    sub: str | None = "test-user",
    exp_in: int | None = 3600,
    secret: str = TEST_JWT_SECRET,
    algorithm: str = "HS256",
    extra: dict[str, Any] | None = None,
) -> str:
    """Build a JWT. roles=None leaves the "roles" claim out; sub=None / exp_in=None leave those out too."""
    claims: dict[str, Any] = {}
    if sub is not None:
        claims["sub"] = sub
    if roles is not None:
        claims["roles"] = roles
    if role is not None:
        claims["role"] = role
    if exp_in is not None:
        claims["exp"] = int(time.time()) + exp_in
    claims.update(extra or {})
    return jwt.encode(claims, secret, algorithm=algorithm)


def auth(*roles: str, **kwargs: Any) -> dict[str, str]:
    """Authorization header for a token with these roles, for example auth("MANUFACTURING", "CLINICAL")."""
    return {"Authorization": f"Bearer {make_token(list(roles), **kwargs)}"}


def load_fixture(name: str) -> Any:
    """One of the contract fixtures, for example load_fixture("03_ask.response.answer.json")."""
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def load_testset() -> dict[str, dict[str, Any]]:
    """Divyum's 60 questions, by id ("Q01" to "Q60"). See data/onerayze/testset/README.md."""
    rows = [json.loads(line) for line in TESTSET_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {row["id"]: row for row in rows}
