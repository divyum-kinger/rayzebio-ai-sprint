"""Every endpoint by every kind of caller, straight from docs/onerayze/permission-matrix.md, section 2.

Columns: no token, a token whose only role is unknown, then the four roles.
"""

import pytest
from fastapi.testclient import TestClient

from tests.helpers import BASE, auth, load_fixture

CALLERS = ["no token", "unknown role", "EMPLOYEE", "MANUFACTURING", "CLINICAL", "QA"]
QUESTION = {"question": "What is the gowning sequence for the Grade B area?"}

# name, method, path (after the base path), JSON body, expected status for each caller in CALLERS order
MATRIX = [
    ("GET /health", "GET", "/health", None, [200, 200, 200, 200, 200, 200]),
    ("POST /ask", "POST", "/ask", QUESTION, [401, 403, 200, 200, 200, 200]),
    ("POST /ask include_history", "POST", "/ask", {**QUESTION, "include_history": True}, [401, 403, 403, 403, 403, 200]),
    ("GET /documents", "GET", "/documents", None, [401, 403, 200, 200, 200, 200]),
    ("GET /documents?status=SUPERSEDED", "GET", "/documents?status=SUPERSEDED", None, [401, 403, 403, 403, 403, 200]),
    ("GET /documents?status=DRAFT", "GET", "/documents?status=DRAFT", None, [401, 403, 403, 403, 403, 200]),
    ("GET versions of a GENERAL document", "GET", "/documents/POL-HR-001/versions", None, [401, 403, 200, 200, 200, 200]),
    ("GET versions of SOP-MFG-014 (GMP)", "GET", "/documents/SOP-MFG-014/versions", None, [401, 403, 404, 200, 404, 200]),
    ("GET versions of SOP-CLN-002 (clinical)", "GET", "/documents/SOP-CLN-002/versions", None, [401, 403, 404, 404, 200, 200]),
    ("POST /documents", "POST", "/documents", load_fixture("07_document_ingest.request.json"), [401, 403, 403, 403, 403, 201]),
]

CASES = [
    pytest.param(name, method, path, body, caller, expected[index], id=f"{name} | {caller}")
    for name, method, path, body, expected in MATRIX
    for index, caller in enumerate(CALLERS)
]


def headers_for(caller: str) -> dict[str, str]:
    if caller == "no token":
        return {}
    if caller == "unknown role":
        return auth("INTERN")
    return auth(caller)


@pytest.mark.parametrize(("name", "method", "path", "body", "caller", "expected"), CASES)
def test_endpoint_by_caller(client: TestClient, name, method, path, body, caller, expected) -> None:
    response = client.request(method, f"{BASE}{path}", json=body, headers=headers_for(caller))

    assert response.status_code == expected, f"{name} as {caller}: {response.text[:200]}"


def test_every_error_in_the_matrix_uses_the_envelope(client: TestClient, assert_envelope) -> None:
    for _name, method, path, body, expected in MATRIX:
        for caller, status in zip(CALLERS, expected, strict=True):
            response = client.request(method, f"{BASE}{path}", json=body, headers=headers_for(caller))
            assert_envelope(response.json())
            assert response.json()["success"] is (status < 400)
