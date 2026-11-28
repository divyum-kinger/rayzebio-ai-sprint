import uuid

import pytest
from fastapi.testclient import TestClient

from tests.helpers import BASE, auth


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


def test_every_endpoint_echoes_the_request_id(client: TestClient) -> None:
    headers = {**auth("QA"), "X-Request-ID": "req-all-endpoints"}
    responses = [
        client.post(f"{BASE}/ask", json={"question": "How many leave days?"}, headers=headers),
        client.get(f"{BASE}/documents", headers=headers),
        client.get(f"{BASE}/documents/POL-HR-001/versions", headers=headers),
    ]

    for response in responses:
        assert response.json()["meta"]["request_id"] == "req-all-endpoints"
        assert response.headers["X-Request-ID"] == "req-all-endpoints"
