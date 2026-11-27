"""The search package: a small BM25 keyword search over the SOP corpus.

Use it like this:
    from search import search
    citations = search("How many glove pairs for Grade B?", ["MANUFACTURING"])
An empty list means "not found".
"""
from search.loader import load_chunks
from search.search import search

__all__ = ["search", "load_chunks"]
