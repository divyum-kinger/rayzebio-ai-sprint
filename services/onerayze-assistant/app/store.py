"""The document registry: metadata of every document version (never the text).

Search works on the section text in app.retrieval. This class answers a different question:
which documents and versions exist, and which of them may this caller see. It backs
GET /documents and GET /documents/{doc_id}/versions.

It lives in memory and is filled from the corpus folder at start-up (design note: about 50
files, one instance). Documents ingested through the API stay until the service restarts.
"""

from enum import StrEnum
from pathlib import Path

from app.auth.access import Principal
from app.retrieval.loader import read_front_matter

FIELDS = ("doc_id", "title", "version", "status", "effective_date", "classification", "owner_department")
EFFECTIVE = "EFFECTIVE"


class SortField(StrEnum):
    """Sort values for GET /documents. A leading '-' means descending."""

    DOC_ID = "doc_id"
    DOC_ID_DESC = "-doc_id"
    TITLE = "title"
    TITLE_DESC = "-title"
    EFFECTIVE_DATE = "effective_date"
    EFFECTIVE_DATE_DESC = "-effective_date"


def version_key(version: str) -> tuple[int, ...]:
    """"3.0" -> (3, 0), so that "10.0" sorts after "9.0"."""
    return tuple(int(part) for part in version.split("."))


class DocumentStore:
    def __init__(self, documents: list[dict]) -> None:
        self._documents = [dict(document) for document in documents]

    @classmethod
    def from_corpus(cls, corpus_dir: Path) -> "DocumentStore":
        """Read the front matter of every .md file. A file missing a field stops the start-up."""
        documents = []
        for path in sorted(Path(corpus_dir).glob("*.md")):
            meta = read_front_matter(path.read_text(encoding="utf-8").splitlines())
            documents.append({field: meta[field] for field in FIELDS})
        return cls(documents)

    # --- reading -------------------------------------------------------------------------
    def get(self, doc_id: str, version: str) -> dict | None:
        for document in self._documents:
            if document["doc_id"] == doc_id and document["version"] == version:
                return dict(document)
        return None

    def effective_version(self, doc_id: str) -> dict | None:
        """The current EFFECTIVE version of a document (the highest, if there are ever two)."""
        effective = [d for d in self._documents if d["doc_id"] == doc_id and d["status"] == EFFECTIVE]
        if not effective:
            return None
        return dict(max(effective, key=lambda d: version_key(d["version"])))

    def list_documents(
        self,
        principal: Principal,
        *,
        status: str,
        classification: str | None,
        owner_department: str | None,
        sort: SortField,
        page: int,
        page_size: int,
    ) -> tuple[list[dict], int]:
        """One page of the documents this caller may read, plus the total count.

        The total counts only readable documents, so it never hints at hidden ones.
        """
        if not principal.is_qa and status != EFFECTIVE:
            return [], 0  # the route already answers 403; this keeps the store safe on its own

        matches = [
            d for d in self._documents if d["status"] == status and principal.can_read(d["classification"])
        ]
        if classification is not None:
            matches = [d for d in matches if d["classification"] == classification]
        if owner_department is not None:
            matches = [d for d in matches if d["owner_department"] == owner_department]

        # Ties are broken by doc_id ascending, then version descending. Two stable sorts do it:
        # first the tie-break order, then the requested field (Python keeps equal items in order).
        matches.sort(key=lambda d: (d["doc_id"], tuple(-n for n in version_key(d["version"]))))
        field = sort.value.lstrip("-")
        matches.sort(key=lambda d: d[field], reverse=sort.value.startswith("-"))

        start = (page - 1) * page_size
        return [dict(d) for d in matches[start : start + page_size]], len(matches)

    def versions_for(self, principal: Principal, doc_id: str) -> list[dict] | None:
        """Versions of one document the caller may see, newest first, or None.

        QA sees every version. Everyone else sees only the EFFECTIVE versions whose
        classification they may read. None covers both "no such document" and "you may not
        read it", so the two cannot be told apart (nothing about hidden documents leaks).
        """
        versions = [d for d in self._documents if d["doc_id"] == doc_id]
        if not principal.is_qa:
            versions = [d for d in versions if d["status"] == EFFECTIVE and principal.can_read(d["classification"])]
        if not versions:
            return None
        # Newest first: effective_date descending, then version descending.
        versions.sort(key=lambda d: version_key(d["version"]), reverse=True)
        versions.sort(key=lambda d: d["effective_date"], reverse=True)
        return [dict(d) for d in versions]

    # --- changing ------------------------------------------------------------------------
    def add(self, document: dict) -> None:
        self._documents.append({field: document[field] for field in FIELDS})

    def supersede(self, doc_id: str, version: str) -> dict:
        """Mark one version SUPERSEDED and return it."""
        for document in self._documents:
            if document["doc_id"] == doc_id and document["version"] == version:
                document["status"] = "SUPERSEDED"
                return dict(document)
        raise KeyError(f"{doc_id} v{version}")
