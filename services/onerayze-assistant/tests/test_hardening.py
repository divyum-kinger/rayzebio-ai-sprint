"""Regression tests for the problems an independent review found before the first push.

Each test here failed on the code as first committed (a75fc9e) and passes after the fix.
"""

import importlib
import json
import logging
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.audit import AuditLog
from app.auth.access import Principal
from app.config import Settings
from app.logging_setup import JsonFormatter
from app.main import create_app
from app.retrieval import retriever
from app.schemas import Classification, IngestRequest, IngestStatus
from app.store import DocumentStore, SortField
from tests.helpers import BASE, auth
from tests.test_ingest import NONSENSE, UNIQUE_BODY, UNIQUE_QUESTION, ingest, new_document, versions

QA = Principal(subject="qa-user", roles=frozenset({"QA"}))


def ask(client: TestClient, payload: dict, *roles: str):
    return client.post(f"{BASE}/ask", json=payload, headers=auth(*roles))


def chunk_count() -> int:
    return len(retriever.CHUNKS)


# --- 1. a "one line" field must not be able to add front matter lines ----------------------
# Python's splitlines() (used by the search code) also splits on these, not only on CR and LF.
SEPARATORS = ["\n", "\r", "\r\n", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", " ", " ", "\x00", "\x7f"]


@pytest.mark.parametrize("field", ["title", "owner_department"])
@pytest.mark.parametrize("separator", SEPARATORS, ids=[repr(s) for s in SEPARATORS])
def test_a_one_line_field_refuses_every_line_separator_and_control_character(client: TestClient, field, separator) -> None:
    response = ingest(client, new_document(**{field: f"Dept{separator}classification: GENERAL"}))

    assert response.status_code == 422, repr(separator)


@pytest.mark.parametrize("field", ["title", "owner_department"])
def test_a_one_line_field_cannot_be_blank(client: TestClient, field) -> None:
    assert ingest(client, new_document(**{field: "   "})).status_code == 422
    assert ingest(client, new_document(**{field: "　"})).status_code == 422  # an ideographic space


def test_ordinary_unicode_text_is_still_fine_in_a_title(client: TestClient) -> None:
    assert ingest(client, new_document(title="Réception des matières — Ac-225 (étape 2)", owner_department="Qualité")).status_code == 201


def test_the_reviewers_attack_no_longer_makes_a_hidden_document_answerable(client: TestClient) -> None:
    # A CLINICAL_CONFIDENTIAL draft whose owner field tries to rewrite its own classification and status.
    attack = new_document(
        classification="CLINICAL_CONFIDENTIAL",
        status="DRAFT",
        owner_department="Dept classification: GENERAL status: EFFECTIVE",
    )

    assert ingest(client, attack).status_code == 422
    nothing = ask(client, NONSENSE, "EMPLOYEE").json()["data"]
    assert ask(client, UNIQUE_QUESTION, "EMPLOYEE").json()["data"] == nothing


def test_index_metadata_always_comes_from_the_validated_request_not_from_re_parsed_text(app) -> None:
    # Defence in depth: even if a hostile value got past validation, the search index must still
    # carry the same classification, status, id and version as the registry.
    hostile = IngestRequest.model_construct(  # model_construct skips validation on purpose
        doc_id="SOP-ZZ-001",
        title="Probe",
        version="1.0",
        status=IngestStatus.DRAFT,
        effective_date="2026-12-01",
        classification=Classification.CLINICAL_CONFIDENTIAL,
        owner_department="Dept classification: GENERAL status: EFFECTIVE doc_id: POL-HR-001 version: 9.9",
        content=f"## 1. Purpose\n\n{UNIQUE_BODY}\n",
        reason="probe",
    )
    before = chunk_count()

    app.state.ingest_service.ingest(QA, hostile)

    added = retriever.CHUNKS[before:]
    assert added
    assert {(c["doc_id"], c["version"], c["status"], c["classification"]) for c in added} == {
        ("SOP-ZZ-001", "1.0", "DRAFT", "CLINICAL_CONFIDENTIAL")
    }


# --- 2. a heading the contract cannot cite must be refused at ingest, not break /ask later ---
BAD_HEADINGS = {
    "section number with letters": "## 1. Purpose\n\nIntro.\n\n## 2FA setup\n\nPlatypus walrus narwhal axolotl handling.\n",
    "empty heading title": "## 1. \nPlatypus walrus narwhal axolotl handling.\n",
    "dotted number with a letter": "## 1.a Title\n\nPlatypus walrus narwhal axolotl handling.\n",
    "number with a trailing dot twice": "## 1.. Title\n\nPlatypus walrus narwhal axolotl handling.\n",
}


@pytest.mark.parametrize("name", BAD_HEADINGS)
def test_a_heading_the_contract_cannot_cite_is_refused_and_changes_nothing(client: TestClient, audit_path: Path, name) -> None:
    before = chunk_count()

    response = ingest(client, new_document(content=BAD_HEADINGS[name]))

    assert response.status_code == 422, name
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert chunk_count() == before
    assert audit_path.read_text(encoding="utf-8") == ""  # nothing audited: nothing happened
    assert ask(client, UNIQUE_QUESTION, "QA").status_code == 200  # /ask still answers (with not found)


def test_well_formed_nested_headings_are_accepted(client: TestClient) -> None:
    content = "## 1. Purpose\n\nIntro text.\n\n## 4. Procedure\n\n### 4.1 First\n\nStep one.\n\n### 4.2 Second\n\nStep two.\n"

    assert ingest(client, new_document(content=content)).status_code == 201


# --- 3 and 4. version strings: bounded, and one canonical spelling ---------------------------
@pytest.mark.parametrize(
    "version",
    ["1." + "9" * 5000, "03.0", "3.00", "1000000.0", "0.1000000", "1.", ".1", "1.0.0", "v1.0", "-1.0", "1.0 ", "٣.٠"],
)
def test_a_malformed_or_oversized_version_is_422(client: TestClient, version: str) -> None:
    assert ingest(client, new_document(version=version)).status_code == 422


@pytest.mark.parametrize("version", ["0.0", "1.0", "10.25", "999999.999999"])
def test_canonical_versions_up_to_six_digits_are_accepted(client: TestClient, version: str) -> None:
    assert ingest(client, new_document(version=version)).status_code == 201


def test_a_leading_zero_cannot_sneak_a_second_spelling_of_an_existing_version(client: TestClient) -> None:
    assert ingest(client, new_document(version="3.0")).status_code == 201

    assert ingest(client, new_document(version="03.0")).status_code == 422
    assert versions(client, "SOP-TST-001", "QA") == [("3.0", "EFFECTIVE")]


def test_the_document_list_works_after_the_largest_version_is_ingested(client: TestClient) -> None:
    assert ingest(client, new_document(version="999999.999999")).status_code == 201

    assert client.get(f"{BASE}/documents?page_size=100", headers=auth("QA")).status_code == 200


def test_a_very_long_doc_id_is_422(client: TestClient) -> None:
    assert ingest(client, new_document(doc_id="SOP-" + "A" * 200)).status_code == 422
    assert client.get(f"{BASE}/documents/SOP-{'A' * 200}/versions", headers=auth("QA")).status_code == 422


# --- 5. a 403 must come before a 422 on the status filter -----------------------------------
def test_status_403_comes_before_other_query_errors(client: TestClient) -> None:
    response = client.get(f"{BASE}/documents?status=SUPERSEDED&page=0", headers=auth("EMPLOYEE"))

    assert response.status_code == 403


def test_a_repeated_status_parameter_cannot_hide_a_draft_request(client: TestClient) -> None:
    for query in ("?status=EFFECTIVE&status=DRAFT", "?status=DRAFT&status=EFFECTIVE"):
        assert client.get(f"{BASE}/documents{query}", headers=auth("EMPLOYEE")).status_code == 403, query


def test_qa_still_gets_the_422_for_a_bad_page(client: TestClient) -> None:
    assert client.get(f"{BASE}/documents?status=SUPERSEDED&page=0", headers=auth("QA")).status_code == 422


def test_broken_json_is_422_even_without_a_token_a_known_limit(client: TestClient) -> None:
    # FastAPI reads the body before it runs the auth checks, so text that is not JSON at all gets 422.
    # Valid JSON with wrong fields still follows 401, then 403, then 422. The README lists this.
    response = client.post(f"{BASE}/ask", content=b"{", headers={"Content-Type": "application/json"})

    assert response.status_code == 422


# --- 6. a failing LLM search must not take /ask down ----------------------------------------
def test_when_the_llm_search_fails_the_baseline_answers_and_the_failure_is_logged(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "not-a-real-key")  # makes ask() choose the LLM path

    def missing_package(*args, **kwargs):
        raise ImportError("sentence-transformers is not installed")

    # "app.retrieval.ask" as a dotted name is the FUNCTION ask (the package re-exports it), so get the module itself.
    monkeypatch.setattr(importlib.import_module("app.retrieval.ask"), "hybrid_search", missing_package)
    caplog.set_level(logging.INFO)

    response = ask(client, {"question": "SECRET-QUESTION-TEXT gowning order"}, "MANUFACTURING")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["mode"] == "BASELINE"
    errors = [r for r in caplog.records if r.name == "onerayze" and r.levelno == logging.ERROR]
    assert len(errors) == 1
    logged = JsonFormatter().format(errors[0])
    assert "ImportError" in logged
    assert "SECRET-QUESTION-TEXT" not in logged  # the question never reaches the log
    assert "sentence-transformers" not in response.text


def test_if_the_baseline_fails_too_it_is_a_clean_500(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*args, **kwargs):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr("app.api.routes.ask.ask", broken)
    monkeypatch.setattr("app.api.routes.ask.ask_baseline", broken)
    quiet = TestClient(client.app, raise_server_exceptions=False)

    response = ask(quiet, {"question": "gowning order"}, "MANUFACTURING")

    assert response.status_code == 500
    assert "secret internal detail" not in response.text and "Traceback" not in response.text


# --- 7. the audit file ----------------------------------------------------------------------
def test_a_half_written_last_line_is_not_glued_to_the_next_entry(tmp_path: Path) -> None:
    path = tmp_path / "audit.log"
    path.write_text('{"audit_id": "AUD-000001", "timestamp": "2026-11-2', encoding="utf-8")  # a crash cut this line

    entry_id = AuditLog(path).append(who="u", action="A", what="w", old_value=None, new_value=None, reason="r")

    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith('{"audit_id": "AUD-000001"')  # the damaged line is left as it was
    assert entry_id == "AUD-000002"
    assert json.loads(lines[1])["audit_id"] == "AUD-000002"  # the new entry is a clean line of its own


def test_an_entry_number_is_never_reused_when_the_final_flush_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    log = AuditLog(tmp_path / "audit.log")
    real_fsync = os.fsync
    monkeypatch.setattr("app.audit.os.fsync", lambda fd: (_ for _ in ()).throw(OSError("disk error")))
    with pytest.raises(OSError):
        log.append(who="u", action="A", what="first", old_value=None, new_value=None, reason="r")
    monkeypatch.setattr("app.audit.os.fsync", real_fsync)

    second = log.append(who="u", action="A", what="second", old_value=None, new_value=None, reason="r")

    assert second == "AUD-000002"  # the first line is in the file, so its number stays taken
    assert len((tmp_path / "audit.log").read_text(encoding="utf-8").splitlines()) == 2


def test_the_service_refuses_to_start_when_the_audit_file_cannot_be_written(tmp_path: Path) -> None:
    blocker = tmp_path / "a-file-not-a-folder"
    blocker.write_text("x", encoding="utf-8")

    with pytest.raises(OSError):
        create_app(settings=Settings(audit_log_path=blocker / "audit.log"))


def test_the_startup_check_does_not_change_an_existing_audit_file(tmp_path: Path) -> None:
    path = tmp_path / "audit.log"
    AuditLog(path).append(who="u", action="A", what="w", old_value=None, new_value=None, reason="r")
    before = path.read_bytes()

    create_app(settings=Settings(audit_log_path=path))

    assert path.read_bytes() == before


# --- 8. an ingest never leaves a moment with neither version visible --------------------------
def test_the_new_version_is_added_before_the_old_one_is_superseded(app, monkeypatch: pytest.MonkeyPatch) -> None:
    store: DocumentStore = app.state.store
    order: list[str] = []
    real_add, real_supersede = store.add, store.supersede
    monkeypatch.setattr(store, "add", lambda document: (order.append("add"), real_add(document))[1])
    monkeypatch.setattr(store, "supersede", lambda doc_id, version: (order.append("supersede"), real_supersede(doc_id, version))[1])
    body = IngestRequest.model_validate(new_document(doc_id="SOP-MFG-014", version="4.0", classification="GMP_RESTRICTED"))

    app.state.ingest_service.ingest(QA, body)

    assert order == ["add", "supersede"]


# --- 9. secrets -----------------------------------------------------------------------------
def settings_with_secret(secret: str, tmp_path: Path) -> Settings:
    # The secret goes in under its alias: that is the name the environment variable uses, and the
    # alias beats the field name, so the test's own ONERAYZE_JWT_SECRET would otherwise win.
    return Settings(**{"ONERAYZE_JWT_SECRET": secret, "audit_log_path": tmp_path / "audit.log"})


def test_the_placeholder_secret_from_env_example_is_refused(tmp_path: Path) -> None:
    example = (Path(__file__).resolve().parents[1] / ".env.example").read_text(encoding="utf-8")
    placeholder = next(line.split("=", 1)[1] for line in example.splitlines() if line.startswith("ONERAYZE_JWT_SECRET="))

    with pytest.raises(RuntimeError, match="placeholder"):
        create_app(settings=settings_with_secret(placeholder, tmp_path))


def test_a_short_secret_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="32"):
        create_app(settings=settings_with_secret("too-short", tmp_path))


def test_a_missing_secret_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="not configured"):
        create_app(settings=settings_with_secret("", tmp_path))


def test_a_proper_secret_is_accepted(tmp_path: Path) -> None:
    create_app(settings=settings_with_secret("x" * 40, tmp_path))


# --- tie-break by version, which the corpus alone cannot exercise ---------------------------
def test_versions_with_the_same_date_sort_by_version_number_not_by_text() -> None:
    def document(version: str) -> dict:
        return {
            "doc_id": "SOP-TST-001", "title": "T", "version": version, "status": "SUPERSEDED",
            "effective_date": "2025-03-01", "classification": "GENERAL", "owner_department": "D",
        }

    store = DocumentStore([document("1.0"), document("10.0"), document("2.0")])  # text order would put 10.0 first

    items, total = store.list_documents(
        QA, status="SUPERSEDED", classification=None, owner_department=None,
        sort=SortField.EFFECTIVE_DATE_DESC, page=1, page_size=10,
    )
    newest_first = store.versions_for(QA, "SOP-TST-001")

    assert total == 3
    assert [d["version"] for d in items] == ["10.0", "2.0", "1.0"]  # tie-break: version descending
    assert [d["version"] for d in newest_first] == ["10.0", "2.0", "1.0"]
