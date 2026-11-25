"""Role x endpoint test matrix, from docs/compound-registrar/permission-matrix.md (section 3).

Each new endpoint gets one row in ENDPOINTS; the matrix then tests it for every role.
"allowed" means the permission check passes; the request may still fail for other reasons,
so we only assert that it is NOT 401/403.
"""

from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import BASE, auth, make_token


@dataclass(frozen=True)
class Endpoint:
    method: str
    path: str
    body: dict[str, Any] | None
    allowed_roles: frozenset[str]
    open_without_token: bool = False


ALL_ROLES = ("CHEMIST", "REGISTRAR_ADMIN", "VIEWER")

ENDPOINTS = [
    Endpoint("GET", f"{BASE}/health", None, frozenset(ALL_ROLES), open_without_token=True),
    Endpoint("POST", f"{BASE}/validate", {"smiles": "C(C)(C)(C)(C)C"}, frozenset({"CHEMIST", "REGISTRAR_ADMIN"})),
    Endpoint("POST", f"{BASE}/register", {"smiles": "C(C)(C)(C)(C)C"}, frozenset({"CHEMIST", "REGISTRAR_ADMIN"})),
    Endpoint("GET", f"{BASE}/compounds", None, frozenset(ALL_ROLES)),
    Endpoint("GET", f"{BASE}/compounds/RZ-000001", None, frozenset(ALL_ROLES)),  # 404 is fine: not 401/403
    # Added when built:
    # Endpoint("POST", f"{BASE}/search/similarity", ..., frozenset(ALL_ROLES)),
]


def call(client: TestClient, endpoint: Endpoint, headers: dict[str, str]) -> Any:
    return client.request(endpoint.method, endpoint.path, json=endpoint.body, headers=headers)


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=lambda e: f"{e.method} {e.path.removeprefix(BASE)}")
@pytest.mark.parametrize("role", ALL_ROLES)
def test_role_matrix(client: TestClient, assert_envelope, endpoint: Endpoint, role: str) -> None:
    response = call(client, endpoint, auth(role))

    if role in endpoint.allowed_roles:
        assert response.status_code not in (401, 403), response.text
    else:
        assert response.status_code == 403
        assert_envelope(response.json())
        assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=lambda e: f"{e.method} {e.path.removeprefix(BASE)}")
def test_no_token(client: TestClient, endpoint: Endpoint) -> None:
    response = call(client, endpoint, {})

    if endpoint.open_without_token:
        assert response.status_code == 200
    else:
        assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint", [e for e in ENDPOINTS if not e.open_without_token], ids=lambda e: e.path.removeprefix(BASE)
)
def test_unknown_role_is_403(client: TestClient, endpoint: Endpoint) -> None:
    headers = {"Authorization": f"Bearer {make_token(role='SUPERUSER')}"}
    assert call(client, endpoint, headers).status_code == 403


# ----- Check order: 401 -> 403 -> 422 -> chemistry (permission matrix rule 5) ---------------


def test_order_no_token_and_bad_body_gives_401(client: TestClient) -> None:
    assert client.post(f"{BASE}/validate", json={}).status_code == 401


def test_order_wrong_role_and_bad_body_gives_403(client: TestClient) -> None:
    assert client.post(f"{BASE}/validate", json={}, headers=auth("VIEWER")).status_code == 403


def test_order_right_role_and_bad_body_gives_422(client: TestClient) -> None:
    assert client.post(f"{BASE}/validate", json={}, headers=auth("CHEMIST")).status_code == 422


def test_order_for_malformed_path_and_query(client: TestClient) -> None:
    bad_id, bad_query = f"{BASE}/compounds/RZ-1", f"{BASE}/compounds?page_size=500"
    for url in (bad_id, bad_query):
        assert client.get(url).status_code == 401
        assert client.get(url, headers={"Authorization": f"Bearer {make_token(role='SUPERUSER')}"}).status_code == 403
        assert client.get(url, headers=auth("VIEWER")).status_code == 422
