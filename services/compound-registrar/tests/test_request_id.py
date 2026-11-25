import uuid

import pytest
from fastapi.testclient import TestClient

from tests.conftest import BASE


def test_echoes_caller_request_id(client: TestClient) -> None:
    response = client.get(f"{BASE}/health", headers={"X-Request-ID": "req-abc-123"})

    assert response.json()["meta"]["request_id"] == "req-abc-123"
    assert response.headers["X-Request-ID"] == "req-abc-123"


def test_generates_request_id_when_missing(client: TestClient) -> None:
    response = client.get(f"{BASE}/health")

    request_id = response.json()["meta"]["request_id"]
    uuid.UUID(request_id)  # raises if it is not a valid UUID
    assert response.headers["X-Request-ID"] == request_id


@pytest.mark.parametrize("unsafe", ["has spaces in it", "x" * 129, "semi;colon"])
def test_replaces_unsafe_request_id(client: TestClient, unsafe: str) -> None:
    response = client.get(f"{BASE}/health", headers={"X-Request-ID": unsafe})

    request_id = response.json()["meta"]["request_id"]
    assert request_id != unsafe
    uuid.UUID(request_id)


def test_errors_also_carry_request_id(client: TestClient) -> None:
    response = client.get(f"{BASE}/does-not-exist", headers={"X-Request-ID": "req-404"})

    assert response.json()["meta"]["request_id"] == "req-404"
    assert response.headers["X-Request-ID"] == "req-404"
