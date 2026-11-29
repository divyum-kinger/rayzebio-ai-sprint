"""The retrieval package: search the SOP sections and build the /ask answer.

Use it like this:
    from app.retrieval import ask
    result = ask("How many glove pairs for Grade B?", ["MANUFACTURING"])
result["status"] is "ANSWERED" or "NOT_FOUND". search() returns the raw BM25 citations,
and chunk_document() cuts a new document's Markdown into sections (used by ingest).
"""
from app.retrieval.ask import ask
from app.retrieval.loader import chunk_document, load_chunks
from app.retrieval.retriever import search

__all__ = ["ask", "search", "chunk_document", "load_chunks"]
