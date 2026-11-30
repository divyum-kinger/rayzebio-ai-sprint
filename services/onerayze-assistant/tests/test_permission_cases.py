"""The 13 test cases listed in docs/onerayze/permission-matrix.md, section 6, one test each.

Cases 1 and 2 are the two tests the PM required (25 Nov): a two-role user sees both roles'
documents, and a single-role user cannot see the other role's documents.
"""

import pytest
from fastapi.testclient import TestClient

from tests.helpers import BASE, auth, load_fixture, load_testset, make_token

ROWS = load_testset()
NOT_FOUND = load_fixture("04_ask.response.not_found.json")["data"]
INGEST = load_fixture("07_document_ingest.request.json")


def question_about(doc_id: str) -> dict:
    """A test-set question whose answer is in this document (and is not a history question)."""
    row = next(r for r in ROWS.values() if r["expected_doc_id"] == doc_id and not r["include_history"] and r["answer_must_contain"])
    return {"question": row["question"]}


MFG_014 = question_about("SOP-MFG-014")  # GMP_RESTRICTED
CLN_002 = question_about("SOP-CLN-002")  # CLINICAL_CONFIDENTIAL
GLOVES = {"question": "How many pairs of sterile gloves do operators put on when gowning for Grade B?"}


def ask(client: TestClient, payload: dict, *roles: str) -> dict:
    return client.post(f"{BASE}/ask", json=payload, headers=auth(*roles)).json()["data"]


def total_items(client: TestClient, *roles: str) -> int:
    return client.get(f"{BASE}/documents?page_size=100", headers=auth(*roles)).json()["data"]["total_items"]


def cited_docs(data: dict) -> set[str]:
    return {c["doc_id"] for c in data["citations"]}


def test_case_01_manufacturing_plus_clinical_sees_both_roles_documents(client: TestClient) -> None:
    assert "SOP-MFG-014" in cited_docs(ask(client, MFG_014, "MANUFACTURING", "CLINICAL"))
    assert "SOP-CLN-002" in cited_docs(ask(client, CLN_002, "MANUFACTURING", "CLINICAL"))
    assert total_items(client, "MANUFACTURING", "CLINICAL") == 40


def test_case_02_manufacturing_alone_cannot_see_the_clinical_document(client: TestClient) -> None:
    data = ask(client, CLN_002, "MANUFACTURING")
    listing = client.get(f"{BASE}/documents?page_size=100", headers=auth("MANUFACTURING")).json()["data"]

    assert data == NOT_FOUND
    assert not any(i["doc_id"].startswith("SOP-CLN") for i in listing["items"])
    assert listing["total_items"] == 32


def test_case_03_clinical_alone_cannot_see_the_gmp_document(client: TestClient) -> None:
    assert ask(client, MFG_014, "CLINICAL") == NOT_FOUND
    assert total_items(client, "CLINICAL") == 21


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "/ask", MFG_014),
        ("GET", "/documents", None),
        ("GET", "/documents/POL-HR-001/versions", None),
        ("POST", "/documents", INGEST),
    ],
)
def test_case_04_a_token_with_only_an_unknown_role_is_403(client: TestClient, method, path, body) -> None:
    response = client.request(method, f"{BASE}{path}", json=body, headers=auth("INTERN"))

    assert response.status_code == 403


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer garbage"},
        {"Authorization": f"Bearer {make_token(['QA'], exp_in=-3600)}"},
    ],
    ids=["no token", "bad token", "expired token"],
)
def test_case_05_no_bad_or_expired_token_is_401(client: TestClient, headers) -> None:
    for method, path, body in [
        ("POST", "/ask", MFG_014),
        ("GET", "/documents", None),
        ("GET", "/documents/POL-HR-001/versions", None),
        ("POST", "/documents", INGEST),
    ]:
        assert client.request(method, f"{BASE}{path}", json=body, headers=headers).status_code == 401


def test_case_06_employee_with_include_history_is_403(client: TestClient) -> None:
    response = client.post(f"{BASE}/ask", json={**MFG_014, "include_history": True}, headers=auth("EMPLOYEE"))

    assert response.status_code == 403


def test_case_07_employee_cannot_ingest(client: TestClient) -> None:
    assert client.post(f"{BASE}/documents", json=INGEST, headers=auth("EMPLOYEE")).status_code == 403


def test_case_08_qa_with_include_history_may_cite_superseded_and_draft_versions(client: TestClient) -> None:
    older = {"question": ROWS["Q38"]["question"], "include_history": True}
    draft = {"question": ROWS["Q39"]["question"], "include_history": True}

    statuses = {c["status"] for payload in (older, draft) for c in ask(client, payload, "QA")["citations"]}

    assert {"SUPERSEDED", "DRAFT"} <= statuses


@pytest.mark.parametrize("roles", [["MANUFACTURING"], ["QA"]], ids=["MANUFACTURING", "QA without include_history"])
def test_case_09_default_mode_cites_the_effective_version_only(client: TestClient, roles) -> None:
    response = client.post(f"{BASE}/ask", json=GLOVES, headers=auth(*roles))

    data = response.json()["data"]
    cited = {(c["doc_id"], c["version"]) for c in data["citations"]}
    assert ("SOP-MFG-014", "3.0") in cited  # two pairs
    assert ("SOP-MFG-014", "2.0") not in cited  # one pair: superseded
    assert {c["status"] for c in data["citations"]} == {"EFFECTIVE"}
    assert "One pair of sterile gloves" not in response.text


def test_case_10_a_restricted_document_is_a_404_exactly_like_an_unknown_one(client: TestClient) -> None:
    restricted = client.get(f"{BASE}/documents/SOP-CLN-002/versions", headers=auth("MANUFACTURING"))
    unknown = client.get(f"{BASE}/documents/SOP-ZZZ-999/versions", headers=auth("MANUFACTURING"))

    assert restricted.status_code == unknown.status_code == 404
    assert restricted.json()["error"] == unknown.json()["error"]


def test_case_11_ingesting_an_existing_doc_id_and_version_is_409(client: TestClient) -> None:
    assert client.post(f"{BASE}/documents", json=INGEST, headers=auth("QA")).status_code == 201

    assert client.post(f"{BASE}/documents", json=INGEST, headers=auth("QA")).status_code == 409


def test_case_12_ingesting_a_newer_version_supersedes_the_old_one_with_one_audit_entry(client: TestClient, audit_path) -> None:
    response = client.post(f"{BASE}/documents", json=INGEST, headers=auth("QA"))

    data = response.json()["data"]
    assert response.status_code == 201
    assert data["document"]["version"] == "4.0" and data["document"]["status"] == "EFFECTIVE"
    assert data["superseded"]["version"] == "3.0" and data["superseded"]["status"] == "SUPERSEDED"
    assert len(audit_path.read_text(encoding="utf-8").splitlines()) == 1


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "/ask", {"question": ""}),
        ("GET", "/documents?page_size=101", None),
        ("GET", "/documents/not-an-id/versions", None),
        ("POST", "/documents", {}),
    ],
)
def test_case_13_an_invalid_body_or_query_is_422(client: TestClient, method, path, body) -> None:
    response = client.request(method, f"{BASE}{path}", json=body, headers=auth("QA"))

    assert response.status_code == 422
