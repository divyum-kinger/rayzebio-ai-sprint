import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.api.deps import get_engine, require_permission
from app.api.envelope import success_response
from app.auth.rbac import Permission, Principal
from app.chemistry.interface import ChemistryEngine
from app.schemas.envelope import Envelope, ErrorEnvelope
from app.schemas.requests import ValidateRequest
from app.schemas.results import ValidationResult

logger = logging.getLogger(__name__)
router = APIRouter(tags=["validation"])


@router.post(
    "/validate",
    response_model=Envelope[ValidationResult],
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
        403: {"model": ErrorEnvelope, "description": "Role not permitted (VIEWER)"},
        422: {"model": ErrorEnvelope, "description": "Malformed request"},
    },
    summary="Standardise a structure and report warnings and errors (does not register)",
)
def validate(
    request: Request,
    body: ValidateRequest,
    engine: Annotated[ChemistryEngine, Depends(get_engine)],
    _principal: Annotated[Principal, Depends(require_permission(Permission.VALIDATE))],
) -> JSONResponse:
    """A chemically invalid structure is still HTTP 200 with `valid: false` and the reasons.
    Only a malformed request (e.g. missing `smiles`) returns 422."""
    analysis = engine.analyse(body.smiles)
    # Log the outcome only, never the structure.
    logger.info(
        "structure validated",
        extra={"fields": {"valid": analysis.valid, "error_codes": [e.code.value for e in analysis.errors]}},
    )
    return success_response(request, analysis.to_validation_result())
