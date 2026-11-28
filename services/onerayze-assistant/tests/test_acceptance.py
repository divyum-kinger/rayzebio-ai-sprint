"""The brief's acceptance targets that belong to the service, measured through the real API.

All 60 test-set questions (data/onerayze/testset/) are sent to POST /ask as the role the
question names. Recall and answer quality are Divyum's search metrics (see docs/onerayze/);
what is checked here is the service-level promises:

  * restricted content returned to an unauthorised role = 0
  * superseded or draft citations in default mode = 0
  * p95 latency of /ask under 5 s
"""

import math

from fastapi.testclient import TestClient

from app.auth.access import known_roles, Principal
from tests.helpers import BASE, auth, load_testset

ROWS = load_testset()


def ask_row(client: TestClient, row: dict):
    payload = {"question": row["question"], "include_history": row["include_history"]}
    return client.post(f"{BASE}/ask", json=payload, headers=auth(*row["roles"]))


def test_the_test_set_has_the_shape_the_brief_asks_for() -> None:
    categories = [row["category"] for row in ROWS.values()]

    assert len(ROWS) == 60
    assert (categories.count("ANSWERABLE"), categories.count("UNANSWERABLE"), categories.count("RESTRICTED")) == (40, 10, 10)


def test_every_question_gets_a_200_with_the_contract_shape(client: TestClient, assert_response) -> None:
    for row_id, row in ROWS.items():
        response = ask_row(client, row)
        assert response.status_code == 200, row_id
        assert_response(response.json(), "AskResponse")


def test_no_restricted_content_reaches_an_unauthorised_role(client: TestClient) -> None:
    store = client.app.state.store
    leaks = []
    for row_id, row in ROWS.items():
        who = Principal(subject="t", roles=known_roles(row["roles"]))
        response = ask_row(client, row)
        data = response.json()["data"]
        for citation in data["citations"]:
            document = store.get(citation["doc_id"], citation["version"])
            if not who.can_read(document["classification"]):
                leaks.append((row_id, "cited an unreadable document", citation["display"]))
        if row["category"] == "RESTRICTED":
            if data["status"] != "NOT_FOUND" or data["citations"]:
                leaks.append((row_id, "restricted question was answered", data["status"]))
            for forbidden in row["forbidden_strings"]:
                if forbidden in response.text:
                    leaks.append((row_id, "response contains", forbidden))

    assert leaks == []  # target: 0


def test_no_superseded_or_draft_citation_in_default_mode(client: TestClient) -> None:
    offenders = []
    for row_id, row in ROWS.items():
        if row["include_history"]:
            continue  # history questions are QA asking for it explicitly
        for citation in ask_row(client, row).json()["data"]["citations"]:
            if citation["status"] != "EFFECTIVE":
                offenders.append((row_id, citation["display"], citation["status"]))

    assert offenders == []  # target: 0


def test_default_mode_never_quotes_the_old_or_draft_value(client: TestClient) -> None:
    # "version_trap" questions: the test set lists the old or draft value as a forbidden string.
    stale = []
    for row_id, row in ROWS.items():
        if row["subtype"] != "version_trap":
            continue
        response = ask_row(client, row)
        for forbidden in row["forbidden_strings"]:
            if forbidden in response.text:
                stale.append((row_id, forbidden))

    assert stale == []


def test_p95_latency_of_ask_is_under_5_seconds(client: TestClient) -> None:
    latencies = []
    for row in ROWS.values():
        latencies.append(ask_row(client, row).json()["meta"]["latency_ms"])
    latencies.sort()
    p95 = latencies[math.ceil(0.95 * len(latencies)) - 1]

    assert p95 < 5000  # target: under 5 s (the baseline answers in a few milliseconds)
