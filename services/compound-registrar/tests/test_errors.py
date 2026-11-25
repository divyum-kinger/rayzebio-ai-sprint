from fastapi.testclient import TestClient

from tests.conftest import BASE


def test_unknown_route_is_enveloped_404(client: TestClient, assert_envelope) -> None:
    response = client.get(f"{BASE}/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert_envelope(body)
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"]["code"] == "NOT_FOUND"


def test_missing_field_is_enveloped_422(test_routes_client: TestClient, assert_envelope) -> None:
    # Same situation as contract fixture 06: field 'smiles' missing.
    response = test_routes_client.post("/_test/echo", json={})

    assert response.status_code == 422
    body = response.json()
    assert_envelope(body)
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "smiles" in body["error"]["message"]


def test_malformed_json_is_enveloped_422(test_routes_client: TestClient, assert_envelope) -> None:
    response = test_routes_client.post(
        "/_test/echo", content=b"{not json", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422
    assert_envelope(response.json())
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_validation_message_does_not_echo_submitted_values(test_routes_client: TestClient) -> None:
    response = test_routes_client.post("/_test/echo", json={"smiles": 12345})

    assert response.status_code == 422
    assert "12345" not in response.json()["error"]["message"]


def test_unexpected_exception_is_500_without_stack_trace(test_routes_client: TestClient, assert_envelope) -> None:
    response = test_routes_client.get("/_test/boom")

    assert response.status_code == 500
    body = response.json()
    assert_envelope(body)
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "secret internal detail" not in response.text
    assert "Traceback" not in response.text
    assert "X-Request-ID" in response.headers


def test_wrong_method_is_enveloped(test_routes_client: TestClient, assert_envelope) -> None:
    response = test_routes_client.get("/_test/echo")

    assert response.status_code == 405
    assert_envelope(response.json())
    assert response.json()["success"] is False
