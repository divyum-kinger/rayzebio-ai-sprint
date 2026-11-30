"""POST /documents (QA only) and the append-only audit trail."""

import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.audit import AuditLog
from app.retrieval import retriever
from tests.helpers import BASE, auth, load_fixture

INGEST = load_fixture("07_document_ingest.request.json")  # a hypothetical SOP-MFG-014 v4.0, EFFECTIVE
GOWNING = {"question": "What is the gowning sequence for the Grade B area?"}
NONSENSE = {"question": "zebra giraffe xylophone marmalade"}

# Made-up words that appear nowhere in the corpus, so a question can find only the ingested document.
UNIQUE_BODY = "Quokka marmoset wombat handling: feed the quokka, then weigh the marmoset and the wombat."
UNIQUE_QUESTION = {"question": "How do we handle the quokka, the marmoset and the wombat?"}


def new_document(**changes) -> dict:
    """A small valid document that is not in the corpus."""
    document = {
        "doc_id": "SOP-TST-001",
        "title": "Quokka Handling",
        "version": "1.0",
        "status": "EFFECTIVE",
        "effective_date": "2026-12-01",
        "classification": "GMP_RESTRICTED",
        "owner_department": "Manufacturing",
        "content": f"# Quokka Handling\n\n## 1. Purpose\n\n{UNIQUE_BODY}\n",
        "reason": "New procedure for the test.",
    }
    document.update(changes)
    return document


def ingest(client: TestClient, payload: dict, *roles: str):
    return client.post(f"{BASE}/documents", json=payload, headers=auth(*roles or ("QA",)))


def ask(client: TestClient, payload: dict, *roles: str):
    return client.post(f"{BASE}/ask", json=payload, headers=auth(*roles)).json()["data"]


def audit_lines(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def versions(client: TestClient, doc_id: str, *roles: str) -> list[tuple[str, str]]:
    response = client.get(f"{BASE}/documents/{doc_id}/versions", headers=auth(*roles))
    return [(v["version"], v["status"]) for v in response.json()["data"]["versions"]]


# --- the happy path -----------------------------------------------------------------------
def test_qa_ingest_is_201_and_matches_the_contract_fixture(client: TestClient, assert_response) -> None:
    response = ingest(client, INGEST)

    assert response.status_code == 201
    body = response.json()
    assert_response(body, "DocumentIngestResponse")
    assert body["data"] == load_fixture("08_document_ingest.response.json")["data"]


def test_a_newer_effective_version_supersedes_the_old_one(client: TestClient) -> None:
    ingest(client, INGEST)

    assert versions(client, "SOP-MFG-014", "QA") == [("4.0", "EFFECTIVE"), ("3.0", "SUPERSEDED"), ("2.0", "SUPERSEDED")]
    assert versions(client, "SOP-MFG-014", "MANUFACTURING") == [("4.0", "EFFECTIVE")]  # others see the effective one only


def test_the_listing_shows_the_new_version_and_still_one_effective_version_per_document(client: TestClient) -> None:
    ingest(client, INGEST)

    data = client.get(f"{BASE}/documents?page_size=100", headers=auth("MANUFACTURING")).json()["data"]

    assert data["total_items"] == 32
    assert [(i["version"], i["effective_date"]) for i in data["items"] if i["doc_id"] == "SOP-MFG-014"] == [("4.0", "2026-12-01")]


def test_after_the_ingest_default_answers_cite_the_new_version_and_never_the_old_one(client: TestClient) -> None:
    ingest(client, INGEST)

    data = ask(client, GOWNING, "MANUFACTURING")

    cited = [(c["doc_id"], c["version"]) for c in data["citations"] if c["doc_id"] == "SOP-MFG-014"]
    assert cited and set(cited) == {("SOP-MFG-014", "4.0")}
    assert {c["status"] for c in data["citations"]} == {"EFFECTIVE"}


def test_qa_can_still_find_the_superseded_version_with_include_history(client: TestClient) -> None:
    ingest(client, INGEST)

    data = ask(client, {**GOWNING, "include_history": True}, "QA")

    assert "SUPERSEDED" in {c["status"] for c in data["citations"]}


def test_an_ingested_document_is_searchable_at_once(client: TestClient) -> None:
    assert ask(client, UNIQUE_QUESTION, "MANUFACTURING")["status"] == "NOT_FOUND"  # before

    ingest(client, new_document())
    data = ask(client, UNIQUE_QUESTION, "MANUFACTURING")  # after

    assert data["status"] == "ANSWERED"
    assert data["citations"][0]["doc_id"] == "SOP-TST-001"
    assert data["citations"][0]["display"] == "SOP-TST-001 v1.0 §1"
    assert data["citations"][0]["text"] == UNIQUE_BODY


# --- an ingested document obeys the same access rules ------------------------------------
def test_an_ingested_restricted_document_is_invisible_to_the_other_roles(client: TestClient) -> None:
    ingest(client, new_document())  # GMP_RESTRICTED
    nothing = ask(client, NONSENSE, "EMPLOYEE")

    assert ask(client, UNIQUE_QUESTION, "MANUFACTURING")["status"] == "ANSWERED"
    assert ask(client, UNIQUE_QUESTION, "EMPLOYEE") == nothing  # identical to "not in the documents": no hint
    assert ask(client, UNIQUE_QUESTION, "CLINICAL") == nothing
    for roles in (["EMPLOYEE"], ["CLINICAL"]):
        listing = client.get(f"{BASE}/documents?page_size=100", headers=auth(*roles)).json()["data"]
        assert "SOP-TST-001" not in {i["doc_id"] for i in listing["items"]}
        assert client.get(f"{BASE}/documents/SOP-TST-001/versions", headers=auth(*roles)).status_code == 404


def test_a_draft_is_found_only_by_qa_with_include_history(client: TestClient) -> None:
    ingest(client, new_document(status="DRAFT", classification="GENERAL"))
    nothing = ask(client, NONSENSE, "QA")

    assert ask(client, UNIQUE_QUESTION, "EMPLOYEE") == nothing
    assert ask(client, UNIQUE_QUESTION, "QA") == nothing  # QA has to ask for history explicitly
    data = ask(client, {**UNIQUE_QUESTION, "include_history": True}, "QA")
    assert data["status"] == "ANSWERED" and data["citations"][0]["status"] == "DRAFT"


def test_a_draft_does_not_supersede_the_effective_version(client: TestClient) -> None:
    response = ingest(client, {**INGEST, "version": "5.0", "status": "DRAFT"})

    assert response.status_code == 201
    assert response.json()["data"]["superseded"] is None
    assert versions(client, "SOP-MFG-014", "MANUFACTURING") == [("3.0", "EFFECTIVE")]
    assert ("5.0", "DRAFT") in versions(client, "SOP-MFG-014", "QA")


def test_a_brand_new_document_supersedes_nothing(client: TestClient) -> None:
    body = ingest(client, new_document()).json()["data"]

    assert body["superseded"] is None
    assert body["audit_id"] == "AUD-000001"


# --- the audit trail (brief: who, what, when, old value, new value, reason) --------------
def test_an_ingest_writes_exactly_one_audit_entry_with_every_required_field(client: TestClient, audit_path: Path) -> None:
    ingest(client, INGEST)

    entries = audit_lines(audit_path)
    assert len(entries) == 1
    entry = entries[0]
    assert entry["audit_id"] == "AUD-000001"
    assert entry["who"] == "test-user"  # the token's sub
    assert entry["action"] == "INGEST_DOCUMENT"
    assert "SOP-MFG-014" in entry["what"] and "4.0" in entry["what"]
    assert entry["timestamp"].endswith("+00:00")  # UTC
    assert entry["old_value"] == {"version": "3.0", "status": "EFFECTIVE"}
    assert entry["new_value"]["version"] == "4.0" and entry["new_value"]["status"] == "EFFECTIVE"
    assert entry["new_value"]["superseded"] == {"version": "3.0", "status": "SUPERSEDED"}
    assert entry["reason"] == INGEST["reason"]


def test_the_audit_entry_holds_a_hash_of_the_text_never_the_text(client: TestClient, audit_path: Path) -> None:
    ingest(client, INGEST)

    raw = audit_path.read_text(encoding="utf-8")
    entry = json.loads(raw)
    assert entry["new_value"]["content_sha256"] == hashlib.sha256(INGEST["content"].encode("utf-8")).hexdigest()
    assert "Gown in this fixed order" not in raw


def test_a_new_document_has_no_old_value(client: TestClient, audit_path: Path) -> None:
    ingest(client, new_document())

    assert audit_lines(audit_path)[0]["old_value"] is None


def test_audit_entries_are_appended_and_earlier_lines_never_change(client: TestClient, audit_path: Path) -> None:
    ingest(client, new_document())
    first_line = audit_path.read_bytes()

    ingest(client, new_document(doc_id="SOP-TST-002", title="Second"))

    entries = audit_lines(audit_path)
    assert [e["audit_id"] for e in entries] == ["AUD-000001", "AUD-000002"]
    assert audit_path.read_bytes().startswith(first_line)  # the first entry is byte for byte unchanged


def test_audit_numbering_continues_after_a_restart(client: TestClient, audit_path: Path) -> None:
    ingest(client, new_document())

    restarted = AuditLog(audit_path)

    assert restarted.append(who="u", action="A", what="w", old_value=None, new_value=None, reason="r") == "AUD-000002"


def test_the_audit_log_can_only_append_or_check_it_can_write(tmp_path: Path) -> None:
    # Brief: "Audit entries are never updated or deleted." The class offers no way to do either:
    # a guard that fails if someone adds an update or delete method.
    public = {name for name in dir(AuditLog) if not name.startswith("_") and callable(getattr(AuditLog, name))}
    assert public == {"append", "check_writable"}

    # And what the two methods do to the file: existing lines are never changed.
    log = AuditLog(tmp_path / "audit.log")
    log.append(who="u", action="A", what="first", old_value=None, new_value=None, reason="r")
    first = (tmp_path / "audit.log").read_bytes()
    log.check_writable()
    log.append(who="u", action="A", what="second", old_value=None, new_value=None, reason="r")
    assert (tmp_path / "audit.log").read_bytes().startswith(first)


def test_a_failed_audit_write_leaves_nothing_changed(app, monkeypatch) -> None:
    quiet = TestClient(app, raise_server_exceptions=False)
    chunks_before = len(retriever.CHUNKS)

    def broken_append(self, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(AuditLog, "append", broken_append)
    response = quiet.post(f"{BASE}/documents", json=INGEST, headers=auth("QA"))

    assert response.status_code == 500
    assert "disk full" not in response.text
    assert versions(quiet, "SOP-MFG-014", "QA") == [("3.0", "EFFECTIVE"), ("2.0", "SUPERSEDED")]  # no change
    assert len(retriever.CHUNKS) == chunks_before


# --- who may ingest ----------------------------------------------------------------------
@pytest.mark.parametrize("roles", [["EMPLOYEE"], ["MANUFACTURING"], ["CLINICAL"], ["MANUFACTURING", "CLINICAL"], ["INTERN"]])
def test_only_qa_may_ingest(client: TestClient, assert_response, audit_path: Path, roles) -> None:
    response = ingest(client, INGEST, *roles)

    assert response.status_code == 403
    assert_response(response.json(), "DocumentIngestResponse")
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert audit_lines(audit_path) == []  # a refused request writes nothing
    assert versions(client, "SOP-MFG-014", "QA")[0] == ("3.0", "EFFECTIVE")


def test_qa_among_several_roles_may_ingest(client: TestClient) -> None:
    assert ingest(client, INGEST, "EMPLOYEE", "QA").status_code == 201


def test_no_token_is_401(client: TestClient) -> None:
    assert client.post(f"{BASE}/documents", json=INGEST).status_code == 401


def test_the_403_comes_before_the_422(client: TestClient) -> None:
    assert ingest(client, {}, "EMPLOYEE").status_code == 403  # check order: 401, 403, 422


# --- 409 ---------------------------------------------------------------------------------
def test_the_same_doc_id_and_version_twice_is_409(client: TestClient, assert_response, audit_path: Path) -> None:
    assert ingest(client, INGEST).status_code == 201

    response = ingest(client, INGEST)

    assert response.status_code == 409
    assert_response(response.json(), "DocumentIngestResponse")
    assert response.json()["error"]["code"] == "CONFLICT"
    assert len(audit_lines(audit_path)) == 1  # the refused request wrote no second entry


def test_an_existing_corpus_version_is_409(client: TestClient) -> None:
    assert ingest(client, {**INGEST, "version": "3.0"}).status_code == 409


def test_an_older_version_cannot_replace_a_newer_effective_one(client: TestClient, audit_path: Path) -> None:
    response = ingest(client, {**INGEST, "version": "2.5"})  # SOP-MFG-014 v3.0 is effective

    assert response.status_code == 409
    assert versions(client, "SOP-MFG-014", "MANUFACTURING") == [("3.0", "EFFECTIVE")]
    assert audit_lines(audit_path) == []


# --- 422 ---------------------------------------------------------------------------------
def without(payload: dict, key: str) -> dict:
    return {k: v for k, v in payload.items() if k != key}


BAD_BODIES = {
    "no reason": without(INGEST, "reason"),
    "blank reason": {**INGEST, "reason": "   "},
    "reason over 500 characters": {**INGEST, "reason": "x" * 501},
    "no content": without(INGEST, "content"),
    "content without a numbered section": {**INGEST, "content": "Just some text without any heading."},
    "content with only an unnumbered heading": {**INGEST, "content": "## Purpose\n\nText."},
    "numbered heading with no text under it": {**INGEST, "content": "## 1. Purpose\n"},
    "status SUPERSEDED (set by the service only)": {**INGEST, "status": "SUPERSEDED"},
    "unknown status": {**INGEST, "status": "RETIRED"},
    "unknown classification": {**INGEST, "classification": "TOP_SECRET"},
    "version is a number": {**INGEST, "version": 4.0},
    "version without a dot": {**INGEST, "version": "4"},
    "lowercase doc_id": {**INGEST, "doc_id": "sop-mfg-014"},
    "date that does not exist": {**INGEST, "effective_date": "2026-13-45"},
    "date in another format": {**INGEST, "effective_date": "20261201"},
    "title with a line break": {**INGEST, "title": "Gowning\nstatus: DRAFT"},
    "owner with a line break": {**INGEST, "owner_department": "Manufacturing\nclassification: GENERAL"},
    "empty title": {**INGEST, "title": ""},
    "extra field": {**INGEST, "role": "QA"},
    "empty body": {},
}


@pytest.mark.parametrize("name", BAD_BODIES)
def test_an_invalid_body_is_422_and_changes_nothing(client: TestClient, assert_response, audit_path: Path, name: str) -> None:
    response = ingest(client, BAD_BODIES[name])

    assert response.status_code == 422, name
    body = response.json()
    assert_response(body, "DocumentIngestResponse")
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert audit_lines(audit_path) == []
    assert versions(client, "SOP-MFG-014", "QA") == [("3.0", "EFFECTIVE"), ("2.0", "SUPERSEDED")]


def test_a_title_cannot_smuggle_extra_front_matter_into_the_index(client: TestClient) -> None:
    # If this were accepted, "status: DRAFT" on a second line could change how the document is indexed.
    assert ingest(client, new_document(title="Quokka\nclassification: GENERAL")).status_code == 422
    assert ask(client, UNIQUE_QUESTION, "EMPLOYEE")["status"] == "NOT_FOUND"
