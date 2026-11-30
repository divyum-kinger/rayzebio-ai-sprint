"""The logic behind POST /documents, kept out of the route so it can be tested on its own.

Order of work, chosen so a failure never leaves a half-done change:
  1. check everything that can fail (duplicate, older version, headings, content with no section),
  2. write the audit entry (if this fails, nothing has changed yet),
  3. only then change the registry and the search index (this cannot fail).

Rule (assumption Q8): ingesting a newer EFFECTIVE version marks the previous EFFECTIVE
version SUPERSEDED. There is no separate retire endpoint in the brief.
"""

import hashlib
import re
import threading

from app.api.envelope import ErrorCode
from app.api.errors import ApiError
from app.audit import AuditLog
from app.auth.access import Principal
from app.retrieval import chunk_document, retriever
from app.schemas import SECTION_PATTERN, IngestRequest
from app.store import FIELDS, DocumentStore, version_key

# The one-line fields end up in the front matter of the text we hand to the search code.
HEADING_HELP = "every numbered heading must look like '## 1. Title' or '### 1.2 Title'"


def build_markdown(body: IngestRequest) -> str:
    """The same file format as the corpus: front matter, then the Markdown content."""
    return (
        "---\n"
        f"doc_id: {body.doc_id}\n"
        f"title: {body.title}\n"
        f'version: "{body.version}"\n'
        f"status: {body.status.value}\n"
        f"effective_date: {body.effective_date}\n"
        f"classification: {body.classification.value}\n"
        f"owner_department: {body.owner_department}\n"
        "---\n\n"
        f"{body.content}\n"
    )


def check_headings(chunks: list[dict]) -> None:
    """Refuse a section the contract could never cite.

    A section number like "2FA" or an empty title would pass ingest but later make every
    /ask that matches the section fail its response check (contract: Citation).
    """
    for chunk in chunks:
        if re.fullmatch(SECTION_PATTERN, chunk["section"]) is None or chunk["section_title"].strip() == "":
            raise ApiError(422, ErrorCode.VALIDATION_ERROR, f"Request is invalid: content: {HEADING_HELP}.")


class IngestService:
    def __init__(self, store: DocumentStore, audit_log: AuditLog) -> None:
        self._store = store
        self._audit_log = audit_log
        # Two ingests at the same moment must not both pass the checks, so one runs at a time.
        self._lock = threading.Lock()

    def ingest(self, principal: Principal, body: IngestRequest) -> dict:
        """Add one document version. Returns {document, superseded, audit_id} (contract IngestResult)."""
        with self._lock:
            if self._store.get(body.doc_id, body.version) is not None:
                raise ApiError(409, ErrorCode.CONFLICT, f"{body.doc_id} version {body.version} already exists.")

            current = self._store.effective_version(body.doc_id) if body.status.value == "EFFECTIVE" else None
            if current is not None and version_key(body.version) < version_key(current["version"]):
                # An older version must not replace a newer effective one.
                raise ApiError(409, ErrorCode.CONFLICT, f"A newer version of {body.doc_id} is already effective.")

            document = {
                "doc_id": body.doc_id,
                "title": body.title,
                "version": body.version,
                "status": body.status.value,
                "effective_date": body.effective_date,
                "classification": body.classification.value,
                "owner_department": body.owner_department,
            }
            assert tuple(document) == FIELDS  # keeps this dict in step with the registry's fields

            chunks = chunk_document(build_markdown(body))
            if not chunks:
                raise ApiError(
                    422,
                    ErrorCode.VALIDATION_ERROR,
                    "Request is invalid: content: needs at least one numbered section with text.",
                )
            check_headings(chunks)
            # The search index must hold exactly what the registry holds. The chunks came from
            # re-reading text, so their facts are set from the validated request, never from the
            # text itself: nothing written inside a field can change a document's identity,
            # version, status or classification in the index.
            for chunk in chunks:
                chunk["doc_id"] = document["doc_id"]
                chunk["title"] = document["title"]
                chunk["version"] = document["version"]
                chunk["status"] = document["status"]
                chunk["classification"] = document["classification"]

            # One entry covers the whole change: the new version and the one it supersedes.
            audit_id = self._audit_log.append(
                who=principal.subject,
                action="INGEST_DOCUMENT",
                what=f"Ingested {body.doc_id} version {body.version}",
                old_value=None if current is None else {"version": current["version"], "status": "EFFECTIVE"},
                new_value={
                    **document,
                    "content_sha256": hashlib.sha256(body.content.encode("utf-8")).hexdigest(),
                    "superseded": None if current is None else {"version": current["version"], "status": "SUPERSEDED"},
                },
                reason=body.reason,
            )

            # From here on nothing can fail. The new version goes in BEFORE the old one is marked
            # SUPERSEDED, so a request that arrives in between sees both, never neither.
            self._store.add(document)
            retriever.CHUNKS.extend(chunks)
            superseded = None
            if current is not None:
                superseded = self._store.supersede(body.doc_id, current["version"])
                for chunk in retriever.CHUNKS:
                    if chunk["doc_id"] == body.doc_id and chunk["version"] == current["version"]:
                        chunk["status"] = "SUPERSEDED"
            return {"document": document, "superseded": superseded, "audit_id": audit_id}
