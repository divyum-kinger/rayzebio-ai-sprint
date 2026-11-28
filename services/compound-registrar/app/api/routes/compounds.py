from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_session, require_permission
from app.api.envelope import ErrorCode, success_response
from app.api.errors import ApiError
from app.auth.rbac import Permission, Principal
from app.db import repository as repo
from app.schemas.compound import Compound
from app.schemas.envelope import Envelope, ErrorEnvelope
from app.schemas.requests import ListCompoundsQuery
from app.schemas.results import CompoundPage

router = APIRouter(tags=["compounds"])

_ERRORS = {
    401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
    403: {"model": ErrorEnvelope, "description": "Role not permitted"},
    422: {"model": ErrorEnvelope, "description": "Malformed request"},
}

ReadPermission = Annotated[Principal, Depends(require_permission(Permission.READ))]
DbSession = Annotated[Session, Depends(get_session)]


@router.get(
    "/compounds",
    response_model=Envelope[CompoundPage],
    responses=_ERRORS,
    summary="List registered compounds (paginated, sortable, filterable)",
)
def list_compounds(
    request: Request,
    query: Annotated[ListCompoundsQuery, Query()],
    session: DbSession,
    _principal: ReadPermission,
) -> JSONResponse:
    """`page` starts at 1; `page_size` 1-100 (default 20). A page past the end returns no items, not an error.
    A compound matches a form filter when any of its forms matches."""
    return success_response(request, repo.list_compounds(session, query))


@router.get(
    "/compounds/{registration_id}",
    response_model=Envelope[Compound],
    responses={**_ERRORS, 404: {"model": ErrorEnvelope, "description": "No compound with this ID"}},
    summary="Get one registered compound with all its forms",
)
def get_compound(
    request: Request,
    registration_id: Annotated[str, Path(pattern=r"^RZ-[0-9]{6}$", examples=["RZ-000001"])],
    session: DbSession,
    _principal: ReadPermission,
) -> JSONResponse:
    compound = repo.load_compound(session, registration_id)
    if compound is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, f"No compound is registered as {registration_id}.")
    return success_response(request, compound)
