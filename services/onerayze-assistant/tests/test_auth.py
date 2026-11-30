"""JWT checks: 401 for a missing or bad token, 403 for a token with no role we know."""

import jwt
import pytest
from fastapi.testclient import TestClient

from tests.helpers import BASE, TEST_JWT_SECRET, auth, make_token

QUESTION = {"question": "How many days of annual leave does a full-time employee get?"}


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def alg_none_token() -> str:
    """A token that claims it needs no signature (the classic attack). It must be refused."""
    return jwt.encode({"sub": "attacker", "roles": ["QA"]}, key=None, algorithm="none")


BAD_TOKEN_HEADERS = {
    "no header at all": {},
    "not a jwt": bearer("not-a-jwt"),
    "wrong secret": bearer(make_token(["QA"], secret="another-secret-0123456789-0123456789-0123456789-abcdef")),
    "expired": bearer(make_token(["QA"], exp_in=-3600)),
    "alg none": bearer(alg_none_token()),
    "no sub claim": bearer(make_token(["QA"], sub=None)),
    "no exp claim": bearer(make_token(["QA"], exp_in=None)),
    "no roles and no role claim": bearer(make_token(None)),
    "roles is a string, not a list": bearer(make_token(None, extra={"roles": "QA"})),
    "roles holds a number": bearer(make_token(None, extra={"roles": ["QA", 7]})),
    "role is a number": bearer(make_token(None, extra={"role": 5})),
    "Basic scheme instead of Bearer": {"Authorization": "Basic dXNlcjpwYXNz"},
}


@pytest.mark.parametrize("name", BAD_TOKEN_HEADERS)
def test_bad_or_missing_token_is_401_on_ask(client: TestClient, assert_response, name: str) -> None:
    response = client.post(f"{BASE}/ask", json=QUESTION, headers=BAD_TOKEN_HEADERS[name])

    assert response.status_code == 401, name
    body = response.json()
    assert_response(body, "AskResponse")
    assert body["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize("name", ["no header at all", "expired", "wrong secret"])
def test_bad_or_missing_token_is_401_on_the_other_endpoints(client: TestClient, name: str) -> None:
    headers = BAD_TOKEN_HEADERS[name]

    assert client.get(f"{BASE}/documents", headers=headers).status_code == 401
    assert client.get(f"{BASE}/documents/POL-HR-001/versions", headers=headers).status_code == 401
    assert client.post(f"{BASE}/documents", json={}, headers=headers).status_code == 401  # 401 before 422


def test_token_just_inside_the_leeway_is_accepted(client: TestClient) -> None:
    # 5 seconds past expiry is inside the 10 second clock-difference tolerance.
    response = client.get(f"{BASE}/documents", headers=bearer(make_token(["EMPLOYEE"], exp_in=-5)))

    assert response.status_code == 200


def test_401_message_does_not_leak_the_token_or_the_secret(client: TestClient) -> None:
    token = make_token(["QA"], secret="another-secret-0123456789-0123456789-0123456789-abcdef")

    response = client.get(f"{BASE}/documents", headers=bearer(token))

    assert token not in response.text
    assert TEST_JWT_SECRET not in response.text


# --- roles ------------------------------------------------------------------------------
def test_roles_list_is_accepted(client: TestClient) -> None:
    assert client.get(f"{BASE}/documents", headers=auth("MANUFACTURING", "CLINICAL")).status_code == 200


def test_single_role_claim_counts_as_a_list_of_one(client: TestClient) -> None:
    # PM decision 25 Nov. Team A's tokens carry only "role".
    response = client.get(f"{BASE}/documents", headers=bearer(make_token(None, role="MANUFACTURING")))

    assert response.status_code == 200
    assert response.json()["data"]["total_items"] == 32  # GENERAL + GMP_RESTRICTED


def test_roles_wins_when_both_claims_are_present(client: TestClient) -> None:
    both = bearer(make_token(["EMPLOYEE"], role="QA"))

    response = client.get(f"{BASE}/documents", headers=both)

    assert response.json()["data"]["total_items"] == 13  # EMPLOYEE, not QA


def test_a_token_with_both_claims_works_for_both_services(client: TestClient) -> None:
    # What scripts/make_dev_token.py produces: "roles" for us, "role" for Team A.
    response = client.get(f"{BASE}/documents", headers=bearer(make_token(["QA"], role="QA")))

    assert response.status_code == 200


@pytest.mark.parametrize("roles", [["INTERN"], ["intern", "Guest"], ["qa"], []])
def test_no_known_role_is_403_on_every_protected_endpoint(client: TestClient, assert_response, roles) -> None:
    headers = auth(*roles)

    responses = [
        client.post(f"{BASE}/ask", json=QUESTION, headers=headers),
        client.get(f"{BASE}/documents", headers=headers),
        client.get(f"{BASE}/documents/POL-HR-001/versions", headers=headers),
        client.post(f"{BASE}/documents", json={}, headers=headers),  # 403 before 422
    ]

    for response in responses:
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "FORBIDDEN"
    assert_response(responses[0].json(), "AskResponse")


def test_an_unknown_role_next_to_a_known_one_is_ignored(client: TestClient) -> None:
    response = client.get(f"{BASE}/documents", headers=auth("INTERN", "EMPLOYEE"))

    assert response.status_code == 200
    assert response.json()["data"]["total_items"] == 13  # the unknown role adds nothing


def test_role_names_are_case_sensitive(client: TestClient) -> None:
    assert client.get(f"{BASE}/documents", headers=auth("employee")).status_code == 403


def test_health_is_open_even_with_a_bad_token(client: TestClient) -> None:
    assert client.get(f"{BASE}/health", headers=bearer("not-a-jwt")).status_code == 200
