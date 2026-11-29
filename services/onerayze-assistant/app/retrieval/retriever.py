"""The search function the /ask endpoint calls.

Example: search("How many pairs of gloves for Grade B?", ["MANUFACTURING"])
returns citations (dicts) for SOP-MFG-014 v3.0, best first. [] means "not found".
Order of work: filter by role and status, then score with BM25, then apply the threshold.
"""
from pathlib import Path

from app.retrieval.bm25 import bm25_scores, tokenize
from app.retrieval.loader import load_chunks

# Repo root is 4 folders above this file
# (retrieval/ -> app/ -> onerayze-assistant/ -> services/ -> root).
# Using the file location means it works from any current directory.
REPO_ROOT = Path(__file__).resolve().parents[4]
CORPUS_DIR = REPO_ROOT / "data" / "onerayze" / "corpus"

# Which classifications each role may read. Copied from docs/onerayze/permission-matrix.md.
ACCESS = {
    "EMPLOYEE": ["GENERAL"],
    "MANUFACTURING": ["GENERAL", "GMP_RESTRICTED"],
    "CLINICAL": ["GENERAL", "CLINICAL_CONFIDENTIAL"],
    "QA": ["GENERAL", "GMP_RESTRICTED", "CLINICAL_CONFIDENTIAL"],
}

# Default status: only the current version of a document is searched.
DEFAULT_STATUS = "EFFECTIVE"

# How many citations to return. The brief measures recall@5, so 5.
TOP_K = 5

# Below this best BM25 score we answer "not found". Picked on the dev half of the test set
# (odd question numbers) only: the highest value in the sweep that still keeps dev recall@5
# at 0.85 or more. Sweep table: docs/onerayze/baseline-results.md.
NOT_FOUND_THRESHOLD = 12

# Loaded once when the module is imported (about 450 sections, so it is fast).
CHUNKS = load_chunks(CORPUS_DIR)


def allowed_classifications(roles: list[str]) -> list[str]:
    """Union of what the roles may read. Unknown roles add nothing."""
    allowed = []
    for role in roles:
        for classification in ACCESS.get(role, []):
            if classification not in allowed:
                allowed.append(classification)
    return allowed


def allowed_statuses(roles: list[str], include_history: bool) -> list[str]:
    """Only QA may ask for SUPERSEDED and DRAFT versions; everyone else gets EFFECTIVE only."""
    if "QA" in roles and include_history:
        return ["EFFECTIVE", "SUPERSEDED", "DRAFT"]
    return [DEFAULT_STATUS]


def filter_chunks(roles: list[str], include_history: bool) -> list[dict]:
    """Keep only chunks this caller may see. Done BEFORE scoring so hidden text
    is never scored and does not even change the word statistics."""
    classifications = allowed_classifications(roles)
    statuses = allowed_statuses(roles, include_history)
    kept = []
    for chunk in CHUNKS:
        if chunk["classification"] not in classifications:
            continue
        if chunk["status"] not in statuses:
            continue
        kept.append(chunk)
    return kept


def indexed_text(chunk: dict) -> str:
    """Text we search in: doc title + section title + body (so 'gowning' in a title helps)."""
    return chunk["title"] + " " + chunk["section_title"] + " " + chunk["text"]


def make_citation(chunk: dict, score: float) -> dict:
    """Shape one result like the citation in the API contract."""
    display = chunk["doc_id"] + " v" + chunk["version"] + " §" + chunk["section"]
    return {
        "doc_id": chunk["doc_id"],
        "version": chunk["version"],
        "section": chunk["section"],
        "display": display,
        "section_title": chunk["section_title"],
        "status": chunk["status"],
        "text": chunk["text"],
        "score": round(score, 2),
    }


def first_item(pair: tuple) -> float:
    """Sort key: the score is the first item of each (score, chunk) pair."""
    return pair[0]


def rank_by_score(chunks: list[dict], scores: list[float]) -> list[tuple]:
    """Return (score, chunk) pairs, best score first. Ties keep corpus order (stable sort)."""
    pairs = []
    for index in range(len(chunks)):
        pairs.append((scores[index], chunks[index]))
    pairs.sort(key=first_item, reverse=True)
    return pairs


def search(question: str, roles: list[str], include_history: bool = False,
           top_k: int = TOP_K, threshold: float = None) -> list[dict]:
    """Return up to top_k citations, best first, or [] when nothing matches well enough.

    threshold is only passed in by the evaluation sweep; normally the constant is used.
    """
    if threshold is None:
        threshold = NOT_FOUND_THRESHOLD
    chunks = filter_chunks(roles, include_history)
    if len(chunks) == 0:
        return []

    docs_tokens = []
    for chunk in chunks:
        docs_tokens.append(tokenize(indexed_text(chunk)))
    scores = bm25_scores(tokenize(question), docs_tokens)

    ranked = rank_by_score(chunks, scores)
    if ranked[0][0] < threshold:
        return []

    citations = []
    for score, chunk in ranked[:top_k]:
        citations.append(make_citation(chunk, score))
    return citations
