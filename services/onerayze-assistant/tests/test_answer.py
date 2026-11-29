"""Tests for the baseline ask() result. Each test shows one behaviour.

Run with: python3 -m pytest services/onerayze-assistant/tests
"""
import json
import sys
from pathlib import Path

# Make "import app.retrieval" work no matter where pytest is started from.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from jsonschema import Draft202012Validator  # noqa: E402

# These tests check the baseline answer only, so they never call the LLM or the network.
from app.retrieval.ask import ask_baseline as ask  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPO_ROOT / "contracts" / "onerayze.schema.json"

GOWNING_GLOVES = "How many pairs of gloves do I wear when gowning for Grade B?"
SAE_QUESTION = "How do I report a serious adverse event in the study?"
NOT_FOUND_RESULT = {
    "status": "NOT_FOUND",
    "answer": "Not found in documents you can access.",
    "citations": [],
    "conflict": False,
    "mode": "BASELINE",
}


def test_gowning_question_is_answered_with_citations():
    result = ask(GOWNING_GLOVES, ["MANUFACTURING"])
    assert result["status"] == "ANSWERED"
    assert result["mode"] == "BASELINE"
    assert 1 <= len(result["citations"]) <= 3
    first = result["citations"][0]
    assert first["doc_id"] == "SOP-MFG-014"
    assert first["version"] == "3.0"
    assert first["display"] in result["answer"]


def test_nonsense_question_is_not_found():
    assert ask("zxqv plorb wumble frazzle", ["QA"]) == NOT_FOUND_RESULT


def test_manufacturing_never_sees_the_clinical_sop():
    result = ask(SAE_QUESTION, ["MANUFACTURING"])
    assert "SOP-CLN-002" not in str(result)


def test_answered_and_not_found_results_match_the_contract():
    schema_file = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    schema = {"$ref": "#/$defs/AskResult", "$defs": schema_file["$defs"]}
    if "$schema" in schema_file:
        schema["$schema"] = schema_file["$schema"]
    validator = Draft202012Validator(schema)

    answered = ask(GOWNING_GLOVES, ["MANUFACTURING"])
    not_found = ask("zxqv plorb wumble frazzle", ["QA"])
    for result in [answered, not_found]:
        errors = list(validator.iter_errors(result))
        assert errors == []
