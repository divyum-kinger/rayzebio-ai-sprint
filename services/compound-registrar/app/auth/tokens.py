"""JWT checking. Knows nothing about HTTP; the API layer turns errors into 401."""

import jwt

from app.auth.rbac import Principal, Role
from app.config import Settings


class AuthenticationError(Exception):
    """The token is missing, malformed, wrongly signed, expired or lacks required claims (-> 401)."""


def decode_token(token: str, settings: Settings) -> Principal:
    """Verify the signature and claims, and return who the caller is."""
    if settings.jwt_secret is None:  # create_app refuses to start without one; this is a safety net
        raise AuthenticationError("Authentication is not configured.")

    required = ["sub", "role"] + (["exp"] if settings.jwt_require_exp else [])
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            # Only the configured algorithm is accepted. This blocks the classic
            # "alg: none" attack, where a token claims it needs no signature.
            algorithms=[settings.jwt_algorithm],
            options={"require": required},
            leeway=settings.jwt_leeway_seconds,
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Token has expired.") from exc
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Token is invalid.") from exc

    subject, role = claims.get("sub"), claims.get("role")
    if not isinstance(subject, str) or not subject:
        raise AuthenticationError("Token has no valid subject.")
    if not isinstance(role, str):
        raise AuthenticationError("Token has no valid role claim.")

    # A well-formed but unknown role is not an authentication failure: the caller is
    # known, just not permitted. Permission checks then return 403 (permission matrix rule 6).
    known_role = Role(role) if role in {r.value for r in Role} else None
    return Principal(subject=subject, role=known_role)
