import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.api.deps import get_similarity_service, require_permission
from app.api.envelope import ErrorCode, success_response
from app.api.errors import ApiError
from app.auth.rbac import Permission, Principal
from app.schemas.envelope import Envelope, ErrorEnvelope
from app.schemas.requests import SimilaritySearchRequest
from app.schemas.results import SimilarityResult
from app.services.similarity import InvalidQueryStructure, SimilarityService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["search"])


@router.post(
    "/search/similarity",
    response_model=Envelope[SimilarityResult],
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
        403: {"model": ErrorEnvelope, "description": "Role not permitted"},
        422: {"model": ErrorEnvelope, "description": "Malformed request, or query structure cannot be standardised"},
    },
    summary="Nearest registered parents by Tanimoto similarity (default top 10)",
)
def similarity_search(
    request: Request,
    body: SimilaritySearchRequest,
    service: Annotated[SimilarityService, Depends(get_similarity_service)],
    _principal: Annotated[Principal, Depends(require_permission(Permission.SEARCH))],
) -> JSONResponse:
    """Unlike /validate and /register, an invalid query structure is an API error here
    (422 INVALID_STRUCTURE): there is no decision to report, only nothing to search with."""
    try:
        result = service.search(body.smiles, body.top_k)
    except InvalidQueryStructure as exc:
        raise ApiError(422, ErrorCode.INVALID_STRUCTURE, f"Query structure cannot be standardised: {exc}") from exc
    logger.info("similarity search done", extra={"fields": {"top_k": body.top_k, "hits": len(result.hits)}})
    return success_response(request, result)
