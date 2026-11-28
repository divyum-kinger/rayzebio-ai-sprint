from fastapi.testclient import TestClient

from tests.helpers import BASE, auth


def test_unknown_route_is_enveloped_404(client: TestClient, assert_envelope) -> None:
    response = client.get(f"{BASE}/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert_envelope(body)
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"]["code"] == "NOT_FOUND"


def test_missing_field_is_enveloped_422(client: TestClient, assert_response) -> None:
    # Same situation as contract fixture 12: field 'question' missing.
    response = client.post(f"{BASE}/ask", json={}, headers=auth("EMPLOYEE"))

    assert response.status_code == 422
    body = response.json()
    assert_response(body, "AskResponse")
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "question" in body["error"]["message"]


def test_malformed_json_is_enveloped_422(client: TestClient, assert_envelope) -> None:
    response = client.post(
        f"{BASE}/ask",
        content=b"{not json",
        headers={**auth("EMPLOYEE"), "Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert_envelope(response.json())
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_validation_message_does_not_echo_submitted_values(client: TestClient) -> None:
    response = client.post(
        f"{BASE}/ask",
        json={"question": "a fine question", "include_history": "SECRET-VALUE"},
        headers=auth("EMPLOYEE"),
    )

    assert response.status_code == 422
    assert "SECRET-VALUE" not in response.text


def test_unknown_query_parameter_message_names_the_parameter_not_its_value(client: TestClient) -> None:
    response = client.get(f"{BASE}/documents?secret_param=SECRET-VALUE", headers=auth("EMPLOYEE"))

    assert response.status_code == 422
    assert "secret_param" in response.json()["error"]["message"]
    assert "SECRET-VALUE" not in response.text


def test_unexpected_exception_is_500_without_stack_trace(test_routes_client: TestClient, assert_envelope) -> None:
    response = test_routes_client.get("/_test/boom")

    assert response.status_code == 500
    body = response.json()
    assert_envelope(body)
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "secret internal detail" not in response.text
    assert "Traceback" not in response.text
    assert "X-Request-ID" in response.headers


def test_wrong_method_is_enveloped(client: TestClient, assert_envelope) -> None:
    response = client.get(f"{BASE}/ask")

    assert response.status_code == 405
    assert_envelope(response.json())
    assert response.json()["success"] is False


def test_401_asks_the_caller_for_a_bearer_token(client: TestClient, assert_response) -> None:
    response = client.get(f"{BASE}/documents")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert_response(response.json(), "DocumentsListResponse")
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
