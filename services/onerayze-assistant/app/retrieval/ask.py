"""Builds the /ask result (the contract's AskResult), either without an LLM or with one.

Example: ask_baseline("How many pairs of gloves for Grade B?", ["MANUFACTURING"])
returns {"status": "ANSWERED", "answer": "Top matching sections: ...", "citations": [...], ...}.
ask_final(...) returns the same shape, but the answer is written by the LLM (mode "LLM").
ask(...) picks one of the two: the final one when an OpenRouter key is set.
"""
import os

from app.retrieval.hybrid import BM25_WEIGHT, MIN_COSINE, hybrid_search
from app.retrieval.llm_answer import answer_with_llm, not_found_result
from app.retrieval.retriever import search

# How many top results the baseline answer cites. The evaluation's "supported citations"
# metric also uses the top 3, so the two stay comparable.
CITED_IN_ANSWER = 3


def build_answer_text(citations: list[dict]) -> str:
    """Join the cited sections into one sentence, e.g. 'SOP-X v1.0 §2 (Title); ...'."""
    parts = []
    for citation in citations:
        parts.append(citation["display"] + " (" + citation["section_title"] + ")")
    return "Top matching sections: " + "; ".join(parts) + "."


def ask_baseline(question: str, roles: list[str], include_history: bool = False) -> dict:
    """Answer from BM25 search alone (no LLM), or say NOT_FOUND."""
    results = search(question, roles, include_history)
    if len(results) == 0:
        return not_found_result()

    cited = results[:CITED_IN_ANSWER]
    return {
        "status": "ANSWERED",
        "answer": build_answer_text(cited),
        "citations": cited,
        # The baseline cannot tell when two EFFECTIVE documents disagree.
        "conflict": False,
        "mode": "BASELINE",
    }


def ask_final(question: str, roles: list[str], include_history: bool = False, call_llm=None,
              bm25_weight: float = BM25_WEIGHT, min_cosine: float = MIN_COSINE) -> dict:
    """Hybrid search, then the LLM writes the answer from the found sections.

    bm25_weight and min_cosine are only passed in by the evaluation; call_llm only by tests.
    """
    citations = hybrid_search(question, roles, include_history,
                              bm25_weight=bm25_weight, min_cosine=min_cosine)
    return answer_with_llm(question, citations, call_llm)


def ask(question: str, roles: list[str], include_history: bool = False) -> dict:
    """The one function the /ask endpoint calls.

    With an OpenRouter key set it uses the final system (hybrid search + LLM, mode "LLM").
    Without a key it falls back to the BM25 baseline (mode "BASELINE"), so the service
    still works and the non-LLM baseline the brief asks for stays available.
    """
    if os.environ.get("OPENROUTER_API_KEY", "") == "":
        return ask_baseline(question, roles, include_history)
    return ask_final(question, roles, include_history)
