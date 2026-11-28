"""End to end on the real corpus and the contract fixtures (brief: "at least one end-to-end test on a fixture").

The whole app runs as it does in production: the real 48 corpus files, real tokens, the real
search. Only the audit file is a temporary one. One story, told through the API:

  a technician asks the brief's user-story question, QA issues a new version, the technician
  asks again, and QA looks back at what changed.
"""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from tests.helpers import BASE, auth, load_fixture

USER_STORY = load_fixture("01_ask.request.json")  # "What is the gowning sequence for the Grade B area?"


def test_user_story_from_question_to_new_version_to_history(client: TestClient, assert_response, audit_path: Path) -> None:
    # 1. The manufacturing technician asks and gets the current SOP, with number, version and section.
    answer = client.post(f"{BASE}/ask", json=USER_STORY, headers=auth("MANUFACTURING", sub="technician-1"))
    body = answer.json()
    assert answer.status_code == 200
    assert_response(body, "AskResponse")
    assert body["data"]["status"] == "ANSWERED"
    assert any(c["doc_id"] == "SOP-MFG-014" and c["version"] == "3.0" for c in body["data"]["citations"])
    assert all(c["status"] == "EFFECTIVE" for c in body["data"]["citations"])

    # 2. A visitor from another department asks the same thing and learns nothing, not even that the SOP exists.
    employee = client.post(f"{BASE}/ask", json=USER_STORY, headers=auth("EMPLOYEE")).json()["data"]
    assert employee == load_fixture("04_ask.response.not_found.json")["data"]

    # 3. QA issues version 4.0 (the contract's ingest fixture).
    ingested = client.post(f"{BASE}/documents", json=load_fixture("07_document_ingest.request.json"), headers=auth("QA", sub="qa-lead"))
    assert ingested.status_code == 201
    assert_response(ingested.json(), "DocumentIngestResponse")
    assert ingested.json()["data"] == load_fixture("08_document_ingest.response.json")["data"]

    # 4. The technician asks again and now gets version 4.0 only. Version 3.0 is out of the default answers.
    again = client.post(f"{BASE}/ask", json=USER_STORY, headers=auth("MANUFACTURING")).json()["data"]
    cited_versions = {c["version"] for c in again["citations"] if c["doc_id"] == "SOP-MFG-014"}
    assert cited_versions == {"4.0"}

    # 5. QA looks back: every version is listed, and the old text can still be found on request.
    history = client.get(f"{BASE}/documents/SOP-MFG-014/versions", headers=auth("QA")).json()["data"]["versions"]
    assert [(v["version"], v["status"]) for v in history] == [("4.0", "EFFECTIVE"), ("3.0", "SUPERSEDED"), ("2.0", "SUPERSEDED")]
    old = client.post(f"{BASE}/ask", json={**USER_STORY, "include_history": True}, headers=auth("QA")).json()["data"]
    assert "SUPERSEDED" in {c["status"] for c in old["citations"]}

    # 6. The audit trail has one entry for the change, naming who made it and why.
    entries = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    assert len(entries) == 1
    assert entries[0]["who"] == "qa-lead"
    assert entries[0]["reason"] == load_fixture("07_document_ingest.request.json")["reason"]
    assert entries[0]["old_value"]["version"] == "3.0"
    assert entries[0]["new_value"]["version"] == "4.0"
