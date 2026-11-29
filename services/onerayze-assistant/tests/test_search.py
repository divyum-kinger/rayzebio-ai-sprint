"""Tests for the BM25 baseline search. Each test shows one behaviour.

Run with: python3 -m pytest services/onerayze-assistant/tests
"""
import sys
from pathlib import Path

# Make "import app.retrieval" work no matter where pytest is started from.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.retrieval import search  # noqa: E402
from app.retrieval.retriever import CHUNKS  # noqa: E402

GOWNING_GLOVES = "How many pairs of gloves do I wear when gowning for Grade B?"


def test_revision_history_is_not_a_chunk():
    for chunk in CHUNKS:
        assert chunk["section_title"] != "Revision History"


def test_no_chunk_has_an_empty_body():
    for chunk in CHUNKS:
        assert chunk["text"] != ""


def test_employee_cannot_see_gmp_sections():
    citations = search(GOWNING_GLOVES, ["EMPLOYEE"])
    for citation in citations:
        assert citation["doc_id"] != "SOP-MFG-014"


def test_employee_never_gets_gmp_or_clinical_chunks():
    questions = [GOWNING_GLOVES, "How do I report a serious adverse event?"]
    for question in questions:
        for citation in search(question, ["EMPLOYEE"]):
            matching = [c for c in CHUNKS if c["doc_id"] == citation["doc_id"]]
            assert matching[0]["classification"] == "GENERAL"


def test_manufacturing_plus_clinical_sees_both():
    roles = ["MANUFACTURING", "CLINICAL"]
    gowning = search(GOWNING_GLOVES, roles)
    sae = search("How do I report a serious adverse event in the study?", roles)
    assert gowning[0]["doc_id"] == "SOP-MFG-014"
    assert sae[0]["doc_id"] == "SOP-CLN-002"


def test_manufacturing_gets_no_clinical_citation_for_sae_question():
    citations = search("How do I report a serious adverse event in the study?", ["MANUFACTURING"])
    for citation in citations:
        assert citation["doc_id"] != "SOP-CLN-002"


def test_default_gowning_question_cites_v3_not_v2():
    citations = search(GOWNING_GLOVES, ["MANUFACTURING"])
    assert citations[0]["doc_id"] == "SOP-MFG-014"
    assert citations[0]["version"] == "3.0"
    for citation in citations:
        assert citation["status"] == "EFFECTIVE"
        assert not (citation["doc_id"] == "SOP-MFG-014" and citation["version"] == "2.0")


def test_qa_with_history_can_get_a_draft_capa_version():
    question = "What is the CAPA effectiveness check for corrective and preventive actions?"
    citations = search(question, ["QA"], include_history=True, top_k=20)
    statuses = []
    for citation in citations:
        if citation["doc_id"] == "SOP-QA-002":
            statuses.append(citation["status"])
    assert "DRAFT" in statuses


def test_include_history_is_ignored_for_non_qa():
    citations = search(GOWNING_GLOVES, ["MANUFACTURING"], include_history=True)
    for citation in citations:
        assert citation["status"] == "EFFECTIVE"


def test_unknown_role_gets_nothing():
    assert search(GOWNING_GLOVES, ["INTERN"]) == []


def test_nonsense_question_returns_not_found():
    assert search("zxqv plorb wumble frazzle", ["QA"]) == []


def test_citation_has_the_contract_fields():
    citation = search(GOWNING_GLOVES, ["MANUFACTURING"])[0]
    assert citation["display"] == "SOP-MFG-014 v3.0 §" + citation["section"]
    for key in ["doc_id", "version", "section", "section_title", "status", "text", "score"]:
        assert key in citation
