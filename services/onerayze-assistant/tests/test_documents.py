"""GET /documents and GET /documents/{doc_id}/versions."""

import pytest
from fastapi.testclient import TestClient

from tests.helpers import BASE, auth, load_fixture

FIELDS = {"doc_id", "title", "version", "status", "effective_date", "classification", "owner_department"}


def listing(client: TestClient, *roles: str, query: str = ""):
    return client.get(f"{BASE}/documents{query}", headers=auth(*roles))


# --- what each role sees (corpus: 13 GENERAL, 19 GMP_RESTRICTED, 8 CLINICAL_CONFIDENTIAL) ---
@pytest.mark.parametrize(
    ("roles", "expected_total"),
    [
        (["EMPLOYEE"], 13),
        (["MANUFACTURING"], 32),
        (["CLINICAL"], 21),
        (["MANUFACTURING", "CLINICAL"], 40),  # PM test: the union
        (["QA"], 40),
    ],
)
def test_total_items_counts_only_documents_the_caller_may_read(client: TestClient, roles, expected_total) -> None:
    response = listing(client, *roles, query="?page_size=100")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total_items"] == expected_total
    assert len(data["items"]) == expected_total


@pytest.mark.parametrize(
    ("roles", "hidden"),
    [
        (["EMPLOYEE"], {"GMP_RESTRICTED", "CLINICAL_CONFIDENTIAL"}),
        (["MANUFACTURING"], {"CLINICAL_CONFIDENTIAL"}),
        (["CLINICAL"], {"GMP_RESTRICTED"}),
    ],
)
def test_hidden_classifications_never_appear(client: TestClient, roles, hidden) -> None:
    items = listing(client, *roles, query="?page_size=100").json()["data"]["items"]

    assert {item["classification"] for item in items}.isdisjoint(hidden)


def test_default_listing_has_only_effective_versions_and_no_document_text(client: TestClient) -> None:
    items = listing(client, "QA", query="?page_size=100").json()["data"]["items"]

    assert {item["status"] for item in items} == {"EFFECTIVE"}
    assert len({item["doc_id"] for item in items}) == len(items)  # one version per document
    assert all(set(item) == FIELDS for item in items)  # metadata only


def test_response_matches_the_contract_fixture(client: TestClient, assert_response) -> None:
    # Fixture 05: MANUFACTURING, ?sort=-doc_id&page_size=5, page 1 of 7.
    response = listing(client, "MANUFACTURING", query="?sort=-doc_id&page_size=5")

    body = response.json()
    assert_response(body, "DocumentsListResponse")
    assert body["data"] == load_fixture("05_documents_list.response.json")["data"]


# --- filters, sort, paging ---------------------------------------------------------------
def test_qa_can_ask_for_superseded_and_draft_versions(client: TestClient) -> None:
    superseded = listing(client, "QA", query="?status=SUPERSEDED&page_size=100").json()["data"]
    drafts = listing(client, "QA", query="?status=DRAFT&page_size=100").json()["data"]

    assert superseded["total_items"] == 5 and {i["status"] for i in superseded["items"]} == {"SUPERSEDED"}
    assert drafts["total_items"] == 3 and {i["status"] for i in drafts["items"]} == {"DRAFT"}


@pytest.mark.parametrize("status", ["SUPERSEDED", "DRAFT"])
@pytest.mark.parametrize("roles", [["EMPLOYEE"], ["MANUFACTURING"], ["CLINICAL"], ["MANUFACTURING", "CLINICAL"]])
def test_status_other_than_effective_without_qa_is_403(client: TestClient, assert_response, roles, status) -> None:
    response = listing(client, *roles, query=f"?status={status}")

    assert response.status_code == 403
    assert_response(response.json(), "DocumentsListResponse")
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_explicit_status_effective_is_fine_without_qa(client: TestClient) -> None:
    assert listing(client, "EMPLOYEE", query="?status=EFFECTIVE").status_code == 200


def test_filtering_by_a_classification_the_caller_may_not_read_gives_an_empty_page(client: TestClient, assert_response) -> None:
    response = listing(client, "EMPLOYEE", query="?classification=GMP_RESTRICTED")

    assert response.status_code == 200  # not an error, so it hints at nothing
    body = response.json()
    assert_response(body, "DocumentsListResponse")
    assert body["data"] == {"items": [], "page": 1, "page_size": 20, "total_items": 0, "total_pages": 0}


def test_filtering_by_a_readable_classification(client: TestClient) -> None:
    data = listing(client, "MANUFACTURING", query="?classification=GENERAL&page_size=100").json()["data"]

    assert data["total_items"] == 13
    assert {item["classification"] for item in data["items"]} == {"GENERAL"}


def test_filtering_by_owner_department(client: TestClient) -> None:
    query = "?owner_department=Radiation%20Safety&page_size=100"

    manufacturing = listing(client, "MANUFACTURING", query=query).json()["data"]
    employee = listing(client, "EMPLOYEE", query=query).json()["data"]

    assert manufacturing["total_items"] == 5  # SOP-RAD-001 to 005 are GMP_RESTRICTED
    assert employee["total_items"] == 0  # the filter never widens what the caller may read


def test_default_sort_is_doc_id_ascending(client: TestClient) -> None:
    ids = [i["doc_id"] for i in listing(client, "EMPLOYEE", query="?page_size=100").json()["data"]["items"]]

    assert ids == sorted(ids)
    assert ids[0] == "POL-HR-001"


def test_sort_descending_and_by_title(client: TestClient) -> None:
    descending = [i["doc_id"] for i in listing(client, "QA", query="?sort=-doc_id&page_size=100").json()["data"]["items"]]
    by_title = [i["title"] for i in listing(client, "QA", query="?sort=title&page_size=100").json()["data"]["items"]]

    assert descending == sorted(descending, reverse=True)
    assert by_title == sorted(by_title)


def test_ties_are_broken_by_doc_id_then_version_descending(client: TestClient) -> None:
    # All SUPERSEDED versions share one date, so the order must come from the tie-break rule.
    items = listing(client, "QA", query="?status=SUPERSEDED&sort=-effective_date&page_size=100").json()["data"]["items"]

    assert [i["doc_id"] for i in items] == sorted(i["doc_id"] for i in items)


def test_paging(client: TestClient) -> None:
    first = listing(client, "MANUFACTURING", query="?page_size=5").json()["data"]
    last = listing(client, "MANUFACTURING", query="?page_size=5&page=7").json()["data"]
    beyond = listing(client, "MANUFACTURING", query="?page_size=5&page=8").json()["data"]

    assert (first["page"], first["page_size"], first["total_items"], first["total_pages"]) == (1, 5, 32, 7)
    assert len(first["items"]) == 5 and len(last["items"]) == 2  # 32 = 6 x 5 + 2
    assert beyond["items"] == [] and beyond["total_items"] == 32  # beyond the last page is empty, not an error


def test_pages_do_not_overlap(client: TestClient) -> None:
    seen: list[str] = []
    for page in range(1, 8):
        items = listing(client, "MANUFACTURING", query=f"?page_size=5&page={page}").json()["data"]["items"]
        seen += [i["doc_id"] for i in items]

    assert len(seen) == 32 and len(set(seen)) == 32


def test_default_paging_is_page_1_of_20(client: TestClient) -> None:
    data = listing(client, "MANUFACTURING").json()["data"]

    assert (data["page"], data["page_size"], len(data["items"]), data["total_pages"]) == (1, 20, 20, 2)


@pytest.mark.parametrize(
    "query",
    [
        "?page=0",
        "?page=-1",
        "?page=abc",
        "?page_size=0",
        "?page_size=101",
        "?sort=secret",
        "?sort=-classification",
        "?classification=TOP_SECRET",
        "?status=RETIRED",
        "?owner_department=",
        "?unknown=1",
    ],
)
def test_invalid_query_is_422(client: TestClient, assert_response, query) -> None:
    response = listing(client, "QA", query=query)

    assert response.status_code == 422
    assert_response(response.json(), "DocumentsListResponse")
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_page_size_100_is_allowed(client: TestClient) -> None:
    assert listing(client, "QA", query="?page_size=100").status_code == 200


# --- versions ----------------------------------------------------------------------------
def versions(client: TestClient, doc_id: str, *roles: str):
    return client.get(f"{BASE}/documents/{doc_id}/versions", headers=auth(*roles))


def test_qa_sees_every_version_newest_first_like_the_fixture(client: TestClient, assert_response) -> None:
    response = versions(client, "SOP-MFG-014", "QA")

    body = response.json()
    assert response.status_code == 200
    assert_response(body, "DocumentVersionsResponse")
    assert body["data"] == load_fixture("06_document_versions.response.json")["data"]


def test_non_qa_sees_only_effective_versions_they_may_read(client: TestClient) -> None:
    data = versions(client, "SOP-MFG-014", "MANUFACTURING").json()["data"]

    assert [(v["version"], v["status"]) for v in data["versions"]] == [("3.0", "EFFECTIVE")]  # v2.0 SUPERSEDED is hidden


def test_qa_sees_a_draft_first_because_it_is_the_newest(client: TestClient) -> None:
    data = versions(client, "SOP-CLN-002", "QA").json()["data"]

    assert [(v["version"], v["status"]) for v in data["versions"]] == [("2.0", "DRAFT"), ("1.0", "EFFECTIVE")]


@pytest.mark.parametrize("roles", [["EMPLOYEE"], ["CLINICAL"], ["INTERN", "CLINICAL"]])
def test_a_document_the_caller_may_not_read_looks_exactly_like_one_that_does_not_exist(
    client: TestClient, assert_response, roles
) -> None:
    hidden = versions(client, "SOP-MFG-014", *roles)  # exists, but GMP_RESTRICTED
    missing = versions(client, "SOP-ZZZ-999", *roles)  # does not exist

    assert hidden.status_code == missing.status_code == 404
    assert_response(hidden.json(), "DocumentVersionsResponse")
    assert hidden.json()["error"] == missing.json()["error"]  # same code and same message: no hint
    assert hidden.json()["error"]["code"] == "NOT_FOUND"


def test_fixture_404_shape(client: TestClient) -> None:
    body = versions(client, "SOP-ZZZ-999", "QA").json()

    assert body["error"] == load_fixture("11_error_404.response.json")["error"]


def test_a_general_document_is_visible_to_every_role(client: TestClient) -> None:
    for roles in (["EMPLOYEE"], ["MANUFACTURING"], ["CLINICAL"], ["QA"]):
        response = versions(client, "POL-HR-001", *roles)
        assert response.status_code == 200
        assert [v["version"] for v in response.json()["data"]["versions"]] == ["1.0"]


def test_two_roles_see_the_documents_of_both(client: TestClient) -> None:
    assert versions(client, "SOP-MFG-014", "MANUFACTURING", "CLINICAL").status_code == 200
    assert versions(client, "SOP-CLN-002", "MANUFACTURING", "CLINICAL").status_code == 200


@pytest.mark.parametrize("doc_id", ["sop-mfg-014", "x", "SOP_MFG_014", "SOP-MFG-014-"])
def test_malformed_doc_id_is_422(client: TestClient, doc_id: str) -> None:
    response = versions(client, doc_id, "QA")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
