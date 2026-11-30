"""Dependencies that FastAPI injects into endpoints (dependency injection).

An endpoint asks for what it needs, e.g. `principal: Principal = Depends(require_qa)`,
and FastAPI supplies it. Tests can swap the real object for a fake one.

Check order on a protected endpoint: 401 (bad token), then 403 (wrong role), then 422.
"""

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.envelope import ErrorCode
from app.api.errors import ApiError
from app.audit import AuditLog
from app.auth.access import Principal
from app.auth.tokens import AuthenticationError, decode_token
from app.ingest import IngestService
from app.store import DocumentStore

# auto_error=False: we raise our own enveloped 401 instead of FastAPI's default 403.
# HTTPBearer also adds the "Authorize" button to Swagger UI.
_bearer = HTTPBearer(auto_error=False, description="JWT with a `sub` claim and a `roles` list (or a single `role`)")


def get_store(request: Request) -> DocumentStore:
    """The document registry built at startup (see create_app)."""
    return request.app.state.store  # type: ignore[no-any-return]


def get_ingest_service(request: Request) -> IngestService:
    return request.app.state.ingest_service  # type: ignore[no-any-return]


def get_audit_log(request: Request) -> AuditLog:
    return request.app.state.audit_log  # type: ignore[no-any-return]


def get_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Principal:
    """401 unless the request carries a valid `Authorization: Bearer <JWT>` header."""
    if credentials is None:
        raise _unauthorised("Missing bearer token.")
    try:
        return decode_token(credentials.credentials, request.app.state.settings)
    except AuthenticationError as exc:
        raise _unauthorised(str(exc)) from exc


def require_known_role(principal: Annotated[Principal, Depends(get_principal)]) -> Principal:
    """403 when none of the token's roles is one we know (unknown roles grant nothing)."""
    if not principal.roles:
        raise ApiError(403, ErrorCode.FORBIDDEN, "Your role is not permitted to use this service.")
    return principal


def require_qa_for_history_status(
    request: Request, principal: Annotated[Principal, Depends(require_known_role)]
) -> Principal:
    """403 when a non-QA caller asks to list SUPERSEDED or DRAFT versions (GET /documents?status=...).

    This is a dependency, not a check in the route, so it runs BEFORE the query parameters are
    validated: a forbidden request gets 403 even if it also has a bad page number (check order
    401, 403, 422). It reads every `status` value, so a repeated parameter cannot hide one.
    """
    asked = set(request.query_params.getlist("status"))
    if not principal.is_qa and asked & {"SUPERSEDED", "DRAFT"}:
        raise ApiError(403, ErrorCode.FORBIDDEN, "Only QA may list superseded and draft versions.")
    return principal


def require_qa(principal: Annotated[Principal, Depends(require_known_role)]) -> Principal:
    """403 unless QA is among the caller's roles."""
    if not principal.is_qa:
        raise ApiError(403, ErrorCode.FORBIDDEN, "Your role is not permitted to perform this action.")
    return principal


def _unauthorised(message: str) -> ApiError:
    return ApiError(401, ErrorCode.UNAUTHORIZED, message, headers={"WWW-Authenticate": "Bearer"})
