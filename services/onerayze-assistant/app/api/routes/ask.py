from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.api.deps import require_known_role
from app.api.envelope import ErrorCode, success_response
from app.api.errors import ApiError
from app.auth.access import Principal
from app.retrieval import ask
from app.schemas import AskRequest, AskResult, Envelope, ErrorEnvelope

router = APIRouter(tags=["ask"])


@router.post(
    "/ask",
    summary="Ask a question about the controlled documents",
    responses={
        200: {"model": Envelope[AskResult]},
        401: {"model": ErrorEnvelope, "description": "Missing, invalid or expired token."},
        403: {"model": ErrorEnvelope, "description": "No known role, or include_history without QA."},
        422: {"model": ErrorEnvelope, "description": "Invalid request body."},
    },
)
def ask_question(
    request: Request,
    body: AskRequest,
    principal: Principal = Depends(require_known_role),
) -> JSONResponse:
    """Answer from the EFFECTIVE documents the caller may read, citing doc_id, version and section.

    Documents the caller may not read are filtered out BEFORE searching, so they can never be
    cited, quoted or hinted at. If nothing matches, the answer is the fixed "not found" text.
    SUPERSEDED and DRAFT versions are searched only for QA, and only with include_history true.
    """
    if body.include_history and not principal.is_qa:
        raise ApiError(403, ErrorCode.FORBIDDEN, "Only QA may request superseded and draft versions.")

    # The roles are already limited to the ones we know. Divyum's search does the filtering.
    result = ask(body.question, sorted(principal.roles), body.include_history)
    return success_response(request, AskResult.model_validate(result))
