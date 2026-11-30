"""JWT checking. Knows nothing about HTTP; the API layer turns errors into 401.

Claims we read (contract: JwtClaims in contracts/onerayze.schema.json):
  sub    who the caller is (required)
  roles  a list of role names; or
  role   a single role name, treated as a list of one (used only when "roles" is absent)
  exp    expiry (required unless ONERAYZE_JWT_REQUIRE_EXP is false)
"""

import jwt

from app.auth.access import Principal, known_roles
from app.config import Settings


class AuthenticationError(Exception):
    """The token is missing, malformed, wrongly signed, expired or lacks required claims (-> 401)."""


def _role_names(claims: dict) -> list[str]:
    """Role names from "roles" (preferred) or "role". Raises if the claim has the wrong shape."""
    if "roles" in claims:
        roles = claims["roles"]
        if not isinstance(roles, list) or not all(isinstance(r, str) for r in roles):
            raise AuthenticationError("Token has an invalid roles claim.")
        return roles
    if "role" in claims:
        role = claims["role"]
        if not isinstance(role, str):
            raise AuthenticationError("Token has an invalid role claim.")
        return [role]
    raise AuthenticationError("Token has no roles claim.")


def decode_token(token: str, settings: Settings) -> Principal:
    """Verify the signature and claims, and return who the caller is."""
    if settings.jwt_secret is None:  # create_app refuses to start without one; this is a safety net
        raise AuthenticationError("Authentication is not configured.")

    required = ["sub"] + (["exp"] if settings.jwt_require_exp else [])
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

    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject:
        raise AuthenticationError("Token has no valid subject.")

    # A well-formed but unknown role is not an authentication failure: the caller is known,
    # just not permitted. known_roles() drops unknown names, and an empty set gives 403 later.
    return Principal(subject=subject, roles=known_roles(_role_names(claims)))
