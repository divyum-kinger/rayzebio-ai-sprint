import math
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import JSONResponse

from app.api.deps import get_ingest_service, get_store, require_known_role, require_qa, require_qa_for_history_status
from app.api.envelope import ErrorCode, success_response
from app.api.errors import ApiError
from app.auth.access import Principal
from app.ingest import IngestService
from app.schemas import (
    DOC_ID_PATTERN,
    MAX_DOC_ID_LENGTH,
    Classification,
    DocumentsPage,
    DocumentVersions,
    Envelope,
    ErrorEnvelope,
    IngestRequest,
    IngestResult,
    Status,
)
from app.store import DocumentStore, SortField

router = APIRouter(tags=["documents"])

# The contract (DocumentsQuery) allows only these query parameters.
LIST_PARAMETERS = {"page", "page_size", "sort", "classification", "status", "owner_department"}


@router.get(
    "/documents",
    summary="List the documents the caller may read",
    responses={
        200: {"model": Envelope[DocumentsPage]},
        401: {"model": ErrorEnvelope, "description": "Missing, invalid or expired token."},
        403: {"model": ErrorEnvelope, "description": "No known role, or a status other than EFFECTIVE without QA."},
        422: {"model": ErrorEnvelope, "description": "Invalid query parameter."},
    },
)
def list_documents(
    request: Request,
    principal: Principal = Depends(require_qa_for_history_status),
    store: DocumentStore = Depends(get_store),
    page: Annotated[int, Query(ge=1, description="1-based page number.")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page, 1 to 100.")] = 20,
    sort: Annotated[SortField, Query(description="A leading '-' means descending.")] = SortField.DOC_ID,
    classification: Classification | None = None,
    status: Annotated[Status, Query(description="EFFECTIVE unless QA asks for SUPERSEDED or DRAFT.")] = Status.EFFECTIVE,
    owner_department: Annotated[str | None, Query(min_length=1)] = None,
) -> JSONResponse:
    """Metadata only (never the text), limited to what the caller may read.

    total_items and total_pages count only readable documents. Asking for a classification
    the caller may not read gives an empty page, not an error.
    """
    # (The 403 for a status other than EFFECTIVE without QA is raised earlier, in the dependency.)
    unknown = sorted(set(request.query_params) - LIST_PARAMETERS)
    if unknown:
        # Names only, never values.
        names = ", ".join(name[:50] for name in unknown[:5])
        raise ApiError(422, ErrorCode.VALIDATION_ERROR, f"Request is invalid: unknown query parameter: {names}")

    items, total = store.list_documents(
        principal,
        status=status.value,
        classification=None if classification is None else classification.value,
        owner_department=owner_department,
        sort=sort,
        page=page,
        page_size=page_size,
    )
    data = DocumentsPage(
        items=items, page=page, page_size=page_size, total_items=total, total_pages=math.ceil(total / page_size)
    )
    return success_response(request, data)


@router.get(
    "/documents/{doc_id}/versions",
    summary="List the versions of one document",
    responses={
        200: {"model": Envelope[DocumentVersions]},
        401: {"model": ErrorEnvelope, "description": "Missing, invalid or expired token."},
        403: {"model": ErrorEnvelope, "description": "No known role."},
        404: {"model": ErrorEnvelope, "description": "Unknown document, or one the caller may not read (same answer)."},
        422: {"model": ErrorEnvelope, "description": "Malformed doc_id."},
    },
)
def list_versions(
    request: Request,
    doc_id: Annotated[str, Path(pattern=DOC_ID_PATTERN, max_length=MAX_DOC_ID_LENGTH, description="For example SOP-MFG-014.")],
    principal: Principal = Depends(require_known_role),
    store: DocumentStore = Depends(get_store),
) -> JSONResponse:
    """QA sees every version, newest first. Everyone else sees only the EFFECTIVE versions they may read."""
    versions = store.versions_for(principal, doc_id)
    if versions is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, "Document not found.")
    return success_response(request, DocumentVersions(doc_id=doc_id, versions=versions))


@router.post(
    "/documents",
    status_code=201,
    summary="Ingest a document version (QA only)",
    responses={
        201: {"model": Envelope[IngestResult]},
        401: {"model": ErrorEnvelope, "description": "Missing, invalid or expired token."},
        403: {"model": ErrorEnvelope, "description": "QA is not among the caller's roles."},
        409: {"model": ErrorEnvelope, "description": "That doc_id and version already exist, or a newer one is effective."},
        422: {"model": ErrorEnvelope, "description": "Invalid body (no numbered section, missing reason, ...)."},
    },
)
def ingest_document(
    request: Request,
    body: IngestRequest,
    principal: Principal = Depends(require_qa),
    service: IngestService = Depends(get_ingest_service),
) -> JSONResponse:
    """Add a version. A newer EFFECTIVE version marks the previous one SUPERSEDED.

    Writes one audit entry (who, what, when, old value, new value, reason) that is never changed.
    """
    result = service.ingest(principal, body)
    return success_response(request, IngestResult.model_validate(result), status_code=201)
