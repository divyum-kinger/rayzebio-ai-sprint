"""GET /compounds and GET /compounds/{registration_id}."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import BASE, auth
from tests.test_register import ACETATE, E_TAMOXIFEN, LU177_A, TFA, register

LIST_URL = f"{BASE}/compounds"


@pytest.fixture
def registry(client: TestClient) -> dict[str, Any]:
    """RZ-000001 = DOTATATE (BASE, ACETATE, TFA, Lu-177), RZ-000002 = (E)-tamoxifen. Returns the last DOTATATE result."""
    register(client, ACETATE)
    register(client, TFA)
    last = register(client, LU177_A)["data"]
    register(client, E_TAMOXIFEN)
    return last


def get(client: TestClient, url: str, role: str = "VIEWER", **params: Any):
    return client.get(url, params=params, headers=auth(role))


# ----- GET /compounds/{registration_id} -------------------------------------------------------


def test_get_returns_what_register_returned(
    client: TestClient, registry: dict[str, Any], assert_envelope, assert_matches_def
) -> None:
    response = get(client, f"{LIST_URL}/RZ-000001")

    assert response.status_code == 200
    body = response.json()
    assert_envelope(body)
    assert_matches_def(body["data"], "Compound")
    assert body["data"] == registry["compound"]  # the stored record, unchanged


def test_unknown_id_is_enveloped_404(client: TestClient, registry: dict[str, Any], assert_envelope) -> None:
    response = get(client, f"{LIST_URL}/RZ-999999")

    assert response.status_code == 404
    assert_envelope(response.json())
    assert response.json()["error"] == {"code": "NOT_FOUND", "message": "No compound is registered as RZ-999999."}


@pytest.mark.parametrize("bad_id", ["RZ-1", "rz-000001", "RZ-0000001", "123456", "RZ-00000A"])
def test_malformed_id_is_422(client: TestClient, bad_id: str) -> None:
    response = get(client, f"{LIST_URL}/{bad_id}")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# ----- GET /compounds --------------------------------------------------------------------------


def ids(response) -> list[str]:
    return [c["registration_id"] for c in response.json()["data"]["items"]]


def test_list_defaults(client: TestClient, registry: dict[str, Any], assert_envelope, assert_matches_def) -> None:
    response = get(client, LIST_URL)

    assert response.status_code == 200
    body = response.json()
    assert_envelope(body)
    assert_matches_def(body["data"], "CompoundPage")
    assert ids(response) == ["RZ-000001", "RZ-000002"]
    assert {k: body["data"][k] for k in ("page", "page_size", "total_items", "total_pages")} == {
        "page": 1, "page_size": 20, "total_items": 2, "total_pages": 1,
    }


def test_list_empty_registry(client: TestClient) -> None:
    data = get(client, LIST_URL).json()["data"]
    assert (data["items"], data["total_items"], data["total_pages"]) == ([], 0, 0)


def test_list_paging_and_sorting(client: TestClient, registry: dict[str, Any]) -> None:
    assert ids(get(client, LIST_URL, page=2, page_size=1)) == ["RZ-000002"]
    assert ids(get(client, LIST_URL, page=5, page_size=1)) == []  # past the end: empty, not an error
    assert ids(get(client, LIST_URL, sort="-registration_id")) == ["RZ-000002", "RZ-000001"]
    assert ids(get(client, LIST_URL, sort="molecular_weight")) == ["RZ-000002", "RZ-000001"]  # tamoxifen is lighter


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"form_type": "SALT"}, ["RZ-000001"]),
        ({"form_type": "LABELLED"}, ["RZ-000001"]),
        ({"form_type": "BASE"}, ["RZ-000001", "RZ-000002"]),
        ({"metal_element": "Lu"}, ["RZ-000001"]),
        ({"metal_element": "Ac"}, []),
        ({"counterion": "TFA"}, ["RZ-000001"]),
        ({"counterion": "CHLORIDE"}, []),
        ({"counterion": "ACETATE", "metal_element": "Lu"}, ["RZ-000001"]),
    ],
)
def test_list_filters(client: TestClient, registry: dict[str, Any], params: dict, expected: list[str]) -> None:
    assert ids(get(client, LIST_URL, **params)) == expected


@pytest.mark.parametrize(
    "params",
    [
        {"page_size": 101},
        {"page_size": 0},
        {"page": 0},
        {"page": "abc"},
        {"sort": "name"},
        {"form_type": "SOLVATE"},
        {"metal_element": "Ga"},
        {"counterion": "BROMIDE"},
        {"unknown_filter": "x"},
    ],
    ids=lambda p: "-".join(f"{k}={v}" for k, v in p.items()),
)
def test_list_bad_query_is_422(client: TestClient, params: dict, assert_envelope) -> None:
    response = get(client, LIST_URL, **params)

    assert response.status_code == 422
    assert_envelope(response.json())


def test_chemist_can_read(client: TestClient, registry: dict[str, Any]) -> None:
    assert get(client, LIST_URL, role="CHEMIST").status_code == 200
    assert get(client, f"{LIST_URL}/RZ-000001", role="CHEMIST").status_code == 200
