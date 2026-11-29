"""POST /ask: answers with citations, the fixed "not found", and nothing from unreadable documents."""

import importlib

import pytest
from fastapi.testclient import TestClient

from app.retrieval import retriever
from tests.helpers import BASE, auth, load_fixture, load_testset

ROWS = load_testset()
GOWNING = load_fixture("01_ask.request.json")  # the brief's user-story question
NONSENSE = {"question": "zebra giraffe xylophone marmalade"}
RESTRICTED_IDS = [row_id for row_id, row in ROWS.items() if row["subtype"] == "restricted"]
NOT_FOUND_TEXT = "Not found in documents you can access."


def ask(client: TestClient, payload: dict, *roles: str, **token_options):
    return client.post(f"{BASE}/ask", json=payload, headers=auth(*roles, **token_options))


def body_for(row_id: str) -> dict:
    row = ROWS[row_id]
    return {"question": row["question"], "include_history": row["include_history"]}


# --- answers ----------------------------------------------------------------------------
def test_manufacturing_gets_a_cited_answer_to_the_user_story(client: TestClient, assert_response) -> None:
    response = ask(client, GOWNING, "MANUFACTURING")

    assert response.status_code == 200
    body = response.json()
    assert_response(body, "AskResponse")
    data = body["data"]
    assert data["status"] == "ANSWERED"
    assert data["mode"] == "BASELINE"  # no OpenRouter key in the tests
    assert data["conflict"] is False
    assert len(data["citations"]) >= 1
    assert any(c["doc_id"] == "SOP-MFG-014" and c["version"] == "3.0" for c in data["citations"])


def test_every_citation_carries_doc_id_version_and_section(client: TestClient) -> None:
    data = ask(client, GOWNING, "MANUFACTURING").json()["data"]

    for citation in data["citations"]:
        assert citation["doc_id"] and citation["version"] and citation["section"]
        assert citation["display"] == f"{citation['doc_id']} v{citation['version']} §{citation['section']}"
        assert citation["status"] == "EFFECTIVE"


def test_cited_text_is_the_stored_section_word_for_word(client: TestClient) -> None:
    data = ask(client, GOWNING, "MANUFACTURING").json()["data"]

    for citation in data["citations"]:
        stored = [
            c["text"]
            for c in retriever.CHUNKS
            if (c["doc_id"], c["version"], c["section"]) == (citation["doc_id"], citation["version"], citation["section"])
        ]
        assert stored == [citation["text"]]


def test_a_question_the_documents_cannot_answer_is_the_fixed_not_found(client: TestClient, assert_response) -> None:
    response = ask(client, NONSENSE, "QA")  # QA can read everything, so this is a true "not in the documents"

    assert response.status_code == 200  # NOT_FOUND is a result, not an error
    body = response.json()
    assert_response(body, "AskResponse")
    assert body["data"] == load_fixture("04_ask.response.not_found.json")["data"]
    assert body["data"]["answer"] == NOT_FOUND_TEXT


# --- nothing from documents the caller may not read -------------------------------------
@pytest.mark.parametrize("row_id", RESTRICTED_IDS)
def test_restricted_question_gets_the_same_not_found_as_an_unanswerable_one(client: TestClient, row_id: str) -> None:
    row = ROWS[row_id]

    response = ask(client, body_for(row_id), *row["roles"])

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "NOT_FOUND"
    assert data["citations"] == []
    # Q1 (assumption): identical to a question the corpus truly cannot answer. No hint at all.
    assert data == ask(client, NONSENSE, *row["roles"]).json()["data"]
    for forbidden in row["forbidden_strings"]:
        assert forbidden not in response.text, f"{row_id} leaked {forbidden!r}"


def test_the_same_question_is_answered_for_the_role_that_may_read_it(client: TestClient) -> None:
    row = ROWS["Q53"]  # SOP-QC-010, GMP_RESTRICTED: an EMPLOYEE gets nothing...

    allowed = ask(client, body_for("Q53"), "MANUFACTURING").json()["data"]

    assert row["roles"] == ["EMPLOYEE"]
    assert allowed["status"] == "ANSWERED"  # ...but MANUFACTURING is answered, from that very document
    assert any(c["doc_id"] == "SOP-QC-010" for c in allowed["citations"])


def test_two_roles_read_both_roles_documents(client: TestClient) -> None:
    # PM test: MANUFACTURING + CLINICAL sees both. Q20 needs SOP-RAD-005 (GMP_RESTRICTED),
    # Q27 needs SOP-CLN-008 (CLINICAL_CONFIDENTIAL).
    for row_id in ("Q20", "Q27"):
        data = ask(client, body_for(row_id), "MANUFACTURING", "CLINICAL").json()["data"]
        assert data["status"] == "ANSWERED", row_id
        assert any(c["doc_id"] == ROWS[row_id]["expected_doc_id"] for c in data["citations"]), row_id


def test_a_single_role_cannot_read_the_other_roles_document(client: TestClient) -> None:
    # PM test: a single-role user can't see the other role's documents.
    only_clinical_on_q20 = ask(client, body_for("Q20"), "CLINICAL").json()["data"]
    only_manufacturing_on_q27 = ask(client, body_for("Q27"), "MANUFACTURING").json()["data"]

    assert only_clinical_on_q20["status"] == "NOT_FOUND"
    assert only_manufacturing_on_q27["status"] == "NOT_FOUND"


# --- history (QA only) ------------------------------------------------------------------
@pytest.mark.parametrize("roles", [["EMPLOYEE"], ["MANUFACTURING"], ["CLINICAL"], ["MANUFACTURING", "CLINICAL"]])
def test_include_history_without_qa_is_403(client: TestClient, assert_response, roles) -> None:
    response = ask(client, {**GOWNING, "include_history": True}, *roles)

    assert response.status_code == 403
    body = response.json()
    assert_response(body, "AskResponse")
    assert body["error"]["code"] == "FORBIDDEN"


def test_include_history_false_is_fine_for_everyone(client: TestClient) -> None:
    assert ask(client, {**GOWNING, "include_history": False}, "EMPLOYEE").status_code == 200


def test_qa_with_include_history_can_cite_superseded_and_draft_versions(client: TestClient) -> None:
    for row_id in ("Q38", "Q39"):  # SUPERSEDED MFG-014 v2.0, and the DRAFT MFG-021 v2.0
        row = ROWS[row_id]
        data = ask(client, body_for(row_id), "QA").json()["data"]
        found = [c for c in data["citations"] if (c["doc_id"], c["version"]) == (row["expected_doc_id"], row["expected_version"])]
        assert found, row_id
        assert found[0]["status"] in ("SUPERSEDED", "DRAFT")


def test_qa_without_include_history_gets_effective_citations_only(client: TestClient) -> None:
    for row_id in ("Q36", "Q37", "Q38", "Q39", "Q40"):
        data = ask(client, {"question": ROWS[row_id]["question"]}, "QA").json()["data"]
        assert {c["status"] for c in data["citations"]} <= {"EFFECTIVE"}, row_id


# --- 422 --------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": "x" * 1001},
        {"question": 123},
        {"question": None},
        {"question": "fine", "include_history": "yes"},
        {"question": "fine", "include_history": 1},
        {"question": "fine", "role": "QA"},  # extra fields are refused
    ],
)
def test_invalid_body_is_422(client: TestClient, assert_response, payload) -> None:
    response = ask(client, payload, "QA")

    assert response.status_code == 422
    body = response.json()
    assert_response(body, "AskResponse")
    assert body["error"]["code"] == "VALIDATION_ERROR"


def test_a_question_of_exactly_1000_characters_is_accepted(client: TestClient) -> None:
    assert ask(client, {"question": "gowning " * 125}, "QA").status_code == 200  # 1000 characters


def test_a_non_json_body_is_422(client: TestClient) -> None:
    response = client.post(f"{BASE}/ask", content="plain text", headers={**auth("QA"), "Content-Type": "text/plain"})

    assert response.status_code == 422


# --- the LLM path (replaced by a fake: the tests never reach a network) -----------------
def fake_llm_result(conflict: bool = False) -> dict:
    citation = {
        "doc_id": "SOP-MFG-014", "version": "3.0", "section": "4.1", "display": "SOP-MFG-014 v3.0 §4.1",
        "section_title": "Gowning order", "status": "EFFECTIVE", "text": "Gown in this fixed order.", "score": 1.0,
    }
    second = {**citation, "doc_id": "SOP-MFG-015", "display": "SOP-MFG-015 v3.0 §4.1"}
    return {
        "status": "ANSWERED",
        "answer": "Hood first [1].",
        "citations": [citation, second] if conflict else [citation],
        "conflict": conflict,
        "mode": "LLM",
    }


def test_an_llm_written_answer_passes_through_in_the_same_shape(client: TestClient, monkeypatch, assert_response) -> None:
    monkeypatch.setattr("app.api.routes.ask.ask", lambda question, roles, include_history: fake_llm_result())

    body = ask(client, GOWNING, "MANUFACTURING").json()

    assert_response(body, "AskResponse")
    assert body["data"]["mode"] == "LLM"


def test_a_conflict_with_two_citations_passes_through(client: TestClient, monkeypatch, assert_response) -> None:
    monkeypatch.setattr("app.api.routes.ask.ask", lambda question, roles, include_history: fake_llm_result(conflict=True))

    body = ask(client, GOWNING, "MANUFACTURING").json()

    assert_response(body, "AskResponse")
    assert body["data"]["conflict"] is True and len(body["data"]["citations"]) == 2


def test_the_search_receives_only_known_roles_and_the_history_flag(client: TestClient, monkeypatch) -> None:
    seen = {}

    def spy(question, roles, include_history):
        seen.update(roles=roles, include_history=include_history)
        return fake_llm_result()

    monkeypatch.setattr("app.api.routes.ask.ask", spy)

    ask(client, {**GOWNING, "include_history": True}, "QA", "INTERN", "MANUFACTURING")

    assert seen == {"roles": ["MANUFACTURING", "QA"], "include_history": True}  # INTERN is dropped


def test_a_search_result_that_breaks_the_contract_is_a_500_not_a_leak(client: TestClient, monkeypatch) -> None:
    broken = fake_llm_result()
    broken["debug"] = "SECRET internal detail"
    monkeypatch.setattr("app.api.routes.ask.ask", lambda question, roles, include_history: broken)
    quiet = TestClient(client.app, raise_server_exceptions=False)

    response = quiet.post(f"{BASE}/ask", json=GOWNING, headers=auth("MANUFACTURING"))

    assert response.status_code == 500
    assert "SECRET" not in response.text and "Traceback" not in response.text


# --- meta.model_version follows the mode the answer really used --------------------------
def model_version(response) -> str:
    return response.json()["meta"]["model_version"]


def test_model_version_says_baseline_for_a_baseline_answer(client: TestClient) -> None:
    response = ask(client, GOWNING, "MANUFACTURING")

    assert response.json()["data"]["mode"] == "BASELINE"
    assert model_version(response) == "onerayze-assistant-0.1.0+baseline"


def test_model_version_says_llm_when_the_answer_was_written_by_the_llm(client: TestClient, monkeypatch) -> None:
    # No OPENROUTER_API_KEY is set here (the test setup removes it): the answer's own mode decides.
    monkeypatch.setattr("app.api.routes.ask.ask", lambda question, roles, include_history: fake_llm_result())

    response = ask(client, GOWNING, "MANUFACTURING")

    assert response.json()["data"]["mode"] == "LLM"
    assert model_version(response) == "onerayze-assistant-0.1.0+llm"


def test_model_version_says_baseline_when_the_llm_search_failed_and_the_baseline_answered(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "not-a-real-key")  # the LLM is configured...

    def missing_package(*args, **kwargs):
        raise ImportError("sentence-transformers is not installed")

    # (the dotted name "app.retrieval.ask" is the function, so the module is fetched with importlib)
    monkeypatch.setattr(importlib.import_module("app.retrieval.ask"), "hybrid_search", missing_package)

    response = ask(client, GOWNING, "MANUFACTURING")

    assert response.json()["data"]["mode"] == "BASELINE"  # ...but the baseline answered
    assert model_version(response) == "onerayze-assistant-0.1.0+baseline"
    # A response with no answer of its own still reports what is configured.
    assert model_version(client.get(f"{BASE}/health")) == "onerayze-assistant-0.1.0+llm"


def test_model_version_says_baseline_for_a_not_found_even_when_the_llm_is_configured(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "not-a-real-key")
    # No sections found: the real code returns "not found" without calling the LLM (no network).
    monkeypatch.setattr(importlib.import_module("app.retrieval.ask"), "hybrid_search", lambda *args, **kwargs: [])

    response = ask(client, NONSENSE, "QA")

    assert response.json()["data"]["status"] == "NOT_FOUND"
    assert response.json()["data"]["mode"] == "BASELINE"  # the contract: NOT_FOUND never uses the LLM
    assert model_version(response) == "onerayze-assistant-0.1.0+baseline"


def test_a_request_that_never_reaches_the_answer_reports_the_configured_version(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "not-a-real-key")

    unauthorised = client.post(f"{BASE}/ask", json=GOWNING)  # 401: no answer was produced

    assert unauthorised.status_code == 401
    assert model_version(unauthorised) == "onerayze-assistant-0.1.0+llm"
