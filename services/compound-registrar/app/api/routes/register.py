import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.api.deps import get_registration_service, require_permission
from app.api.envelope import ErrorCode, success_response
from app.api.errors import ApiError
from app.auth.rbac import Permission, Principal
from app.schemas.envelope import Envelope, ErrorEnvelope
from app.schemas.requests import RegisterRequest
from app.schemas.results import RegistrationResult
from app.services.registration import OverrideNotApplicable, RegistrationService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["registration"])


@router.post(
    "/register",
    response_model=Envelope[RegistrationResult],
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
        403: {"model": ErrorEnvelope, "description": "Role not permitted, or override by a non-admin"},
        422: {
            "model": ErrorEnvelope,
            "description": "Malformed request, or an override on a submission that is not a DUPLICATE",
        },
    },
    summary="Register a structure: NEW_PARENT, DUPLICATE, NEW_SALT_FORM, NEW_LABELLED_FORM or REJECTED",
)
def register(
    request: Request,
    body: RegisterRequest,
    service: Annotated[RegistrationService, Depends(get_registration_service)],
    principal: Annotated[Principal, Depends(require_permission(Permission.REGISTER))],
) -> JSONResponse:
    """REJECTED is still HTTP 200 with `success: true`: the request worked, the structure was refused."""
    # Permission matrix rule 7: an override from a non-admin is refused as a whole, never ignored.
    if body.override is not None and not principal.can(Permission.OVERRIDE):
        raise ApiError(403, ErrorCode.FORBIDDEN, "Only REGISTRAR_ADMIN may override a duplicate decision.")

    try:
        result = service.register(body.smiles, principal, request.state.request_id, body.override)
    except OverrideNotApplicable as exc:
        raise ApiError(422, ErrorCode.VALIDATION_ERROR, str(exc)) from exc
    logger.info(
        "registration decided",
        extra={
            "fields": {
                "decision": result.decision.value,
                "registration_id": result.registration_id,
                "override": result.override is not None,
            }
        },
    )
    return success_response(request, result)
