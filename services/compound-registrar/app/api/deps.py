"""Dependencies that FastAPI injects into endpoints (dependency injection).

An endpoint asks for what it needs, e.g. `engine: ChemistryEngine = Depends(get_engine)`,
and FastAPI supplies it. Tests can swap the real object for a fake one.
"""

from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api.envelope import ErrorCode
from app.api.errors import ApiError
from app.auth.rbac import Permission, Principal
from app.auth.tokens import AuthenticationError, decode_token
from app.chemistry.interface import ChemistryEngine
from app.services.registration import RegistrationService
from app.services.similarity import SimilarityService

# auto_error=False: we raise our own enveloped 401 instead of FastAPI's default 403.
# HTTPBearer also adds the "Authorize" button to Swagger UI.
_bearer = HTTPBearer(auto_error=False, description="JWT with `sub` and `role` claims")


def get_engine(request: Request) -> ChemistryEngine:
    """The chemistry engine chosen at startup (see create_app)."""
    return request.app.state.engine  # type: ignore[no-any-return]


def get_registration_service(request: Request) -> RegistrationService:
    return request.app.state.registration_service  # type: ignore[no-any-return]


def get_similarity_service(request: Request) -> SimilarityService:
    return request.app.state.similarity_service  # type: ignore[no-any-return]


def get_session(request: Request) -> Iterator[Session]:
    """A database session for one request, always closed afterwards (the `yield` pattern)."""
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


def get_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Principal:
    """401 unless the request carries a valid `Authorization: Bearer <JWT>` header."""
    if credentials is None:
        raise _unauthorised("Missing bearer token.")
    try:
        principal = decode_token(credentials.credentials, request.app.state.settings)
    except AuthenticationError as exc:
        raise _unauthorised(str(exc)) from exc
    request.state.principal = principal  # lets the access log record the role
    return principal


def require_permission(permission: Permission) -> Callable[..., Principal]:
    """Build a dependency that allows only roles holding `permission` (else 403).

    Usage: principal: Principal = Depends(require_permission(Permission.VALIDATE))
    """

    def _check(principal: Annotated[Principal, Depends(get_principal)]) -> Principal:
        if not principal.can(permission):
            raise ApiError(403, ErrorCode.FORBIDDEN, f"Your role is not permitted to {permission.value}.")
        return principal

    return _check


def _unauthorised(message: str) -> ApiError:
    return ApiError(401, ErrorCode.UNAUTHORIZED, message, headers={"WWW-Authenticate": "Bearer"})
