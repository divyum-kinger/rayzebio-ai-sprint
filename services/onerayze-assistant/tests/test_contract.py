"""The service against contracts/onerayze.schema.json: fixtures, field lists and routes must not drift apart."""

import pytest
from fastapi.testclient import TestClient

from app.schemas import AskRequest, AskResult, Citation, Document, DocumentsPage, DocumentVersions, IngestRequest, IngestResult
from tests.helpers import BASE, FIXTURES_DIR, auth, load_fixture

# fixture file -> the contract definition it must satisfy
FIXTURES = {
    "00_health.response.json": "HealthResponse",
    "01_ask.request.json": "AskRequest",
    "02_ask.request.history.json": "AskRequest",
    "03_ask.response.answer.json": "AskResponse",
    "04_ask.response.not_found.json": "AskResponse",
    "05_documents_list.response.json": "DocumentsListResponse",
    "06_document_versions.response.json": "DocumentVersionsResponse",
    "07_document_ingest.request.json": "IngestRequest",
    "08_document_ingest.response.json": "DocumentIngestResponse",
    "09_error_401.response.json": "AskResponse",
    "10_error_403.response.json": "AskResponse",
    "11_error_404.response.json": "DocumentVersionsResponse",
    "12_error_422.response.json": "AskResponse",
}


def test_every_fixture_file_is_covered_by_this_test() -> None:
    on_disk = {path.name for path in FIXTURES_DIR.glob("*.json")}

    assert on_disk == set(FIXTURES)


@pytest.mark.parametrize("name", FIXTURES)
def test_fixture_validates_against_the_contract(name: str, assert_matches_def, assert_envelope) -> None:
    fixture = load_fixture(name)

    assert_matches_def(fixture, FIXTURES[name])
    if name.endswith(".response.json"):
        assert_envelope(fixture)


# --- the service accepts the request fixtures ---------------------------------------------
def test_service_accepts_the_ask_request_fixtures(client: TestClient) -> None:
    plain = client.post(f"{BASE}/ask", json=load_fixture("01_ask.request.json"), headers=auth("EMPLOYEE"))
    history = client.post(f"{BASE}/ask", json=load_fixture("02_ask.request.history.json"), headers=auth("QA"))

    assert plain.status_code == 200 and history.status_code == 200


def test_service_accepts_the_ingest_request_fixture(client: TestClient) -> None:
    response = client.post(f"{BASE}/documents", json=load_fixture("07_document_ingest.request.json"), headers=auth("QA"))

    assert response.status_code == 201


# --- the error fixtures carry the codes the service uses -----------------------------------
@pytest.mark.parametrize(
    ("name", "status", "request_kwargs"),
    [
        ("09_error_401.response.json", 401, {"method": "GET", "url": f"{BASE}/documents", "headers": {}}),
        ("10_error_403.response.json", 403, {"method": "POST", "url": f"{BASE}/documents", "json": {}, "headers": auth("EMPLOYEE")}),
        ("11_error_404.response.json", 404, {"method": "GET", "url": f"{BASE}/documents/SOP-ZZZ-999/versions", "headers": auth("QA")}),
        ("12_error_422.response.json", 422, {"method": "POST", "url": f"{BASE}/ask", "json": {}, "headers": auth("QA")}),
    ],
)
def test_error_responses_have_the_code_of_their_fixture(client: TestClient, name, status, request_kwargs) -> None:
    response = client.request(**request_kwargs)

    assert response.status_code == status
    assert response.json()["error"]["code"] == load_fixture(name)["error"]["code"]


# --- no drift between the contract and the models / routes --------------------------------
@pytest.mark.parametrize(
    ("model", "definition"),
    [
        (AskRequest, "AskRequest"),
        (AskResult, "AskResult"),
        (Citation, "Citation"),
        (Document, "Document"),
        (DocumentsPage, "DocumentsPage"),
        (DocumentVersions, "DocumentVersions"),
        (IngestRequest, "IngestRequest"),
        (IngestResult, "IngestResult"),
    ],
)
def test_model_fields_equal_the_contract_properties(contract_schema, model, definition) -> None:
    schema = contract_schema["$defs"][definition]

    assert set(model.model_fields) == set(schema["properties"])
    assert {name for name, field in model.model_fields.items() if field.is_required()} == set(schema["required"])


def test_the_routes_equal_the_contract_endpoints(app, contract_schema) -> None:
    from_contract = {(e["method"], e["path"]) for e in contract_schema["x-endpoints"]}
    from_app = {
        (method.upper(), path)
        for path, item in app.openapi()["paths"].items()
        for method in item
    }

    assert from_app == from_contract


def test_the_success_status_codes_equal_the_contract(client: TestClient, contract_schema) -> None:
    # Call every endpoint with a valid request and compare the real status with the contract's success_http.
    valid_requests = {
        "health": {"method": "GET", "url": f"{BASE}/health", "headers": {}},
        "ask": {"method": "POST", "url": f"{BASE}/ask", "json": load_fixture("01_ask.request.json"), "headers": auth("EMPLOYEE")},
        "list_documents": {"method": "GET", "url": f"{BASE}/documents", "headers": auth("EMPLOYEE")},
        "list_document_versions": {"method": "GET", "url": f"{BASE}/documents/POL-HR-001/versions", "headers": auth("EMPLOYEE")},
        "ingest_document": {"method": "POST", "url": f"{BASE}/documents", "json": load_fixture("07_document_ingest.request.json"), "headers": auth("QA")},
    }
    endpoints = {e["id"]: e for e in contract_schema["x-endpoints"]}

    assert set(valid_requests) == set(endpoints)  # no endpoint is left untested
    for endpoint_id, request in valid_requests.items():
        response = client.request(**request)
        assert response.status_code == endpoints[endpoint_id]["success_http"], endpoint_id


def test_the_not_found_text_equals_the_contract(contract_schema) -> None:
    from app.schemas import NOT_FOUND_ANSWER

    rule = contract_schema["$defs"]["AskResult"]["allOf"][0]["then"]["properties"]["answer"]["const"]

    assert NOT_FOUND_ANSWER == rule
