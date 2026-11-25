from fastapi.testclient import TestClient

from tests.conftest import BASE


def test_health_returns_enveloped_ok(client: TestClient, assert_envelope) -> None:
    response = client.get(f"{BASE}/health")

    assert response.status_code == 200
    body = response.json()
    assert_envelope(body)
    assert body["success"] is True
    assert body["data"] == {"status": "ok"}
    assert body["error"] is None
    assert body["meta"]["model_version"] == "compound-registrar-0.1.0+mock"
    assert body["meta"]["latency_ms"] >= 0
