from fastapi.testclient import TestClient

from tests.helpers import BASE, load_fixture


def test_health_returns_enveloped_ok(client: TestClient, assert_response) -> None:
    response = client.get(f"{BASE}/health")

    assert response.status_code == 200
    body = response.json()
    assert_response(body, "HealthResponse")
    assert body["success"] is True
    assert body["data"] == {"status": "ok"}
    assert body["error"] is None
    assert body["meta"]["model_version"] == "onerayze-assistant-0.1.0+baseline"
    assert body["meta"]["latency_ms"] >= 0


def test_health_needs_no_token(client: TestClient) -> None:
    # Open access is proposed in the permission matrix (and Team A proposes the same).
    assert client.get(f"{BASE}/health").status_code == 200


def test_health_matches_contract_fixture(client: TestClient) -> None:
    body = client.get(f"{BASE}/health").json()

    assert body["data"] == load_fixture("00_health.response.json")["data"]
    assert body["meta"]["model_version"] == load_fixture("00_health.response.json")["meta"]["model_version"]


def test_model_version_says_llm_when_a_key_is_set(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "not-a-real-key")

    body = client.get(f"{BASE}/health").json()

    assert body["meta"]["model_version"] == "onerayze-assistant-0.1.0+llm"


def test_openapi_lists_every_endpoint(client: TestClient) -> None:
    # Brief: every service exposes GET /health and an OpenAPI spec.
    spec = client.get("/openapi.json").json()

    operations = {(method.upper(), path) for path, item in spec["paths"].items() for method in item}
    assert operations == {
        ("GET", f"{BASE}/health"),
        ("POST", f"{BASE}/ask"),
        ("GET", f"{BASE}/documents"),
        ("POST", f"{BASE}/documents"),
        ("GET", f"{BASE}/documents/{{doc_id}}/versions"),
    }
