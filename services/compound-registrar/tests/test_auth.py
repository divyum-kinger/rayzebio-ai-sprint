"""JWT checking: unit tests for decode_token, and the 401 behaviour through the API."""

from datetime import timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.auth.rbac import Permission, Principal, Role
from app.auth.tokens import AuthenticationError, decode_token
from app.config import Settings
from app.main import create_app
from tests.conftest import BASE, TEST_JWT_SECRET, make_token

SETTINGS = Settings()
VALIDATE_URL = f"{BASE}/validate"


# ----- decode_token -------------------------------------------------------------------


def test_valid_token_gives_principal() -> None:
    principal = decode_token(make_token(role="VIEWER", sub="alice"), SETTINGS)
    assert principal == Principal(subject="alice", role=Role.VIEWER)


@pytest.mark.parametrize(
    "token",
    [
        make_token(expires_in=timedelta(minutes=-5)),  # expired (beyond the 10 s leeway)
        make_token(secret="some-other-secret-that-is-long-enough-123"),  # wrong signature
        make_token(role=None),  # no role claim
        make_token(sub=None),  # no subject
        make_token(expires_in=None),  # no expiry
        make_token(algorithm="HS512"),  # algorithm not the configured one
        "not.a.jwt",
        "",
    ],
    ids=["expired", "wrong-secret", "no-role", "no-sub", "no-exp", "wrong-alg", "garbage", "empty"],
)
def test_bad_tokens_are_rejected(token: str) -> None:
    with pytest.raises(AuthenticationError):
        decode_token(token, SETTINGS)


def test_alg_none_token_is_rejected() -> None:
    """Classic attack: an unsigned token that claims it needs no signature."""
    unsigned = jwt.encode({"sub": "x", "role": "REGISTRAR_ADMIN", "exp": 9999999999}, key=None, algorithm="none")
    with pytest.raises(AuthenticationError):
        decode_token(unsigned, SETTINGS)


def test_role_claim_must_be_text() -> None:
    token = jwt.encode({"sub": "x", "role": ["CHEMIST"], "exp": 9999999999}, TEST_JWT_SECRET, algorithm="HS256")
    with pytest.raises(AuthenticationError):
        decode_token(token, SETTINGS)


def test_unknown_role_is_authenticated_but_has_no_permissions() -> None:
    principal = decode_token(make_token(role="SUPERUSER"), SETTINGS)
    assert principal.role is None
    assert not any(principal.can(p) for p in Permission)


# ----- Through the API ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer not.a.jwt"},
        {"Authorization": f"Basic {make_token()}"},  # wrong scheme
        {"Authorization": f"Bearer {make_token(expires_in=timedelta(minutes=-5))}"},
    ],
    ids=["missing", "garbage", "basic-scheme", "expired"],
)
def test_bad_or_missing_token_is_enveloped_401(client: TestClient, assert_envelope, headers: dict) -> None:
    response = client.post(VALIDATE_URL, json={"smiles": "C"}, headers=headers)

    assert response.status_code == 401
    assert_envelope(response.json())
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_401_message_does_not_leak_the_secret(client: TestClient) -> None:
    response = client.post(VALIDATE_URL, json={"smiles": "C"}, headers={"Authorization": "Bearer x.y.z"})
    assert TEST_JWT_SECRET not in response.text


def test_service_refuses_to_start_without_secret() -> None:
    with pytest.raises(RuntimeError, match="JWT secret not configured"):
        create_app(settings=SETTINGS.model_copy(update={"jwt_secret": None}))


def test_secret_is_hidden_in_settings_repr() -> None:
    assert TEST_JWT_SECRET not in repr(SETTINGS)


def test_swagger_has_authorize_button(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    assert spec["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
