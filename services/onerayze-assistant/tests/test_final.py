"""Tests for the hybrid search helpers, the LLM answer parsing and the contract shape.

No network and no model download: the LLM is replaced by a small fake function, and only
the pieces of hybrid.py that do not need the embedding model are tested.
Run with: python3 -m pytest services/onerayze-assistant/tests
"""
import json
import sys
from pathlib import Path

# Make "import app.retrieval" work no matter where pytest is started from.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402

from app.retrieval.ask import ask_baseline  # noqa: E402
from app.retrieval.embeddings import cosine  # noqa: E402
from app.retrieval.hybrid import combine_scores, divide_by_max, drop_skipped_sections, top_level_section  # noqa: E402
from app.retrieval.llm_answer import answer_with_llm, build_prompt, not_found_result, parse_reply  # noqa: E402
from app.retrieval.retriever import CHUNKS, REPO_ROOT, make_citation  # noqa: E402

SCHEMA_PATH = REPO_ROOT / "contracts" / "onerayze.schema.json"


def two_citations() -> list[dict]:
    """Two real citations to use as 'found sections' in the LLM tests."""
    return [make_citation(CHUNKS[0], 1.0), make_citation(CHUNKS[1], 0.5)]


def check_against_contract(result: dict) -> None:
    """Validate a result against the contract's AskResult. Skipped if jsonschema is missing.

    We put the whole schema's $defs next to a $ref, so "#/$defs/Citation" inside AskResult
    resolves to the same document and no registry is needed.
    """
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    wrapper = {"$ref": "#/$defs/AskResult", "$defs": schema["$defs"]}
    jsonschema.Draft202012Validator(wrapper).validate(result)


# ---------- hybrid helpers (no model needed) ----------

def test_top_level_section():
    assert top_level_section({"section": "4.2"}) == "4"
    assert top_level_section({"section": "7"}) == "7"


def test_sections_1_to_3_are_dropped():
    chunks = [{"section": "1"}, {"section": "2.1"}, {"section": "3"}, {"section": "4.1"}, {"section": "10"}]
    kept = drop_skipped_sections(chunks)
    assert [chunk["section"] for chunk in kept] == ["4.1", "10"]


def test_divide_by_max_scales_to_one():
    assert divide_by_max([2.0, 4.0, 1.0]) == [0.5, 1.0, 0.25]


def test_divide_by_max_handles_all_zero_and_empty():
    assert divide_by_max([0.0, 0.0]) == [0.0, 0.0]
    assert divide_by_max([]) == []


def test_combine_scores_mixes_by_weight():
    assert combine_scores([1.0, 0.0], [0.0, 1.0], 0.3) == pytest.approx([0.3, 0.7])


def test_cosine_of_same_unit_vector_is_one():
    assert cosine([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert cosine([1.0, 0.0], [0.0, 1.0]) == 0.0


# ---------- parse_reply ----------

def test_not_found_reply_gives_not_found():
    assert parse_reply("NOT_FOUND", two_citations()) == not_found_result()
    assert parse_reply("  not_found. ", two_citations()) == not_found_result()


def test_reply_citing_section_2_keeps_only_section_2():
    citations = two_citations()
    result = parse_reply("It is 25 days [2].", citations)
    assert result["status"] == "ANSWERED"
    assert result["mode"] == "LLM"
    assert result["conflict"] is False
    assert result["citations"] == [citations[1]]


def test_citations_follow_first_mention_without_duplicates():
    citations = two_citations()
    result = parse_reply("First [2], then [1], again [2].", citations)
    assert result["citations"] == [citations[1], citations[0]]


def test_none_or_empty_reply_gives_not_found():
    assert parse_reply(None, two_citations()) == not_found_result()
    assert parse_reply("   ", two_citations()) == not_found_result()


def test_fake_llm_returning_none_gives_not_found():
    def empty_llm(prompt):
        return None
    assert answer_with_llm("How many days?", two_citations(), call_llm=empty_llm) == not_found_result()


def test_reply_without_reference_gives_not_found():
    assert parse_reply("It is 25 days.", two_citations()) == not_found_result()


def test_reply_citing_out_of_range_gives_not_found():
    assert parse_reply("It is 25 days [9].", two_citations()) == not_found_result()


def test_out_of_range_reference_is_ignored_when_another_is_valid():
    citations = two_citations()
    result = parse_reply("It is 25 days [9] [1].", citations)
    assert result["citations"] == [citations[0]]


# ---------- answer_with_llm with a fake LLM ----------

def test_prompt_numbers_the_sections_and_contains_the_question():
    prompt = build_prompt("How many days?", two_citations())
    assert "[1]" in prompt and "[2]" in prompt
    assert "NOT_FOUND" in prompt
    assert "How many days?" in prompt


def test_prompt_shows_each_section_status():
    citations = two_citations()
    citations[1]["status"] = "DRAFT"
    prompt = build_prompt("What does the draft say?", citations)
    assert "status EFFECTIVE" in prompt
    assert "status DRAFT" in prompt


def test_answer_with_fake_llm_is_answered():
    def fake_llm(prompt):
        return "25 days [1]"
    result = answer_with_llm("How many days?", two_citations(), call_llm=fake_llm)
    assert result["status"] == "ANSWERED"
    assert len(result["citations"]) == 1


def test_empty_citations_do_not_call_the_llm():
    calls = []

    def fake_llm(prompt):
        calls.append(prompt)
        return "25 days [1]"
    result = answer_with_llm("How many days?", [], call_llm=fake_llm)
    assert result == not_found_result()
    assert calls == []


def test_error_in_llm_gives_not_found():
    def broken_llm(prompt):
        raise TimeoutError("too slow")
    assert answer_with_llm("How many days?", two_citations(), call_llm=broken_llm) == not_found_result()


# ---------- contract shape ----------

def test_not_found_result_matches_contract():
    check_against_contract(not_found_result())


def test_ask_baseline_results_match_contract():
    answered = ask_baseline("How many pairs of gloves do I wear when gowning for Grade B?", ["MANUFACTURING"])
    assert answered["status"] == "ANSWERED"
    check_against_contract(answered)
    missing = ask_baseline("qqqq zzzz xxxx", ["EMPLOYEE"])
    assert missing["status"] == "NOT_FOUND"
    check_against_contract(missing)


def test_llm_answer_matches_contract():
    result = parse_reply("25 days [1]", two_citations())
    check_against_contract(result)


# ---------- the public interface Abhinav's /ask and ingest call ----------

def test_public_interface_imports():
    from app.retrieval import ask, chunk_document, search  # noqa: F401


def test_ask_without_key_uses_the_baseline(monkeypatch):
    from app.retrieval import ask
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    result = ask("How many pairs of gloves do I wear when gowning for Grade B?", ["MANUFACTURING"])
    assert result["mode"] == "BASELINE"
    check_against_contract(result)


def test_chunk_document_cuts_text_into_sections():
    from app.retrieval import chunk_document
    text = (REPO_ROOT / "data" / "onerayze" / "corpus" / "SOP-QA-002_v3.0.md").read_text(encoding="utf-8")
    chunks = chunk_document(text)
    sections = []
    for chunk in chunks:
        sections.append(chunk["section"])
    assert "4.5" in sections
    assert "6" not in sections  # Revision History is skipped
    assert chunks[0]["doc_id"] == "SOP-QA-002"
    assert chunks[0]["status"] == "DRAFT"
