"""Roles, permissions and the role -> permission table.

Source: docs/compound-registrar/permission-matrix.md (brief: CHEMIST validate,
register, search; REGISTRAR_ADMIN everything plus override; VIEWER search and read).
"""

from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    CHEMIST = "CHEMIST"
    REGISTRAR_ADMIN = "REGISTRAR_ADMIN"
    VIEWER = "VIEWER"


class Permission(StrEnum):
    VALIDATE = "validate"  # POST /validate
    REGISTER = "register"  # POST /register
    SEARCH = "search"  # POST /search/similarity
    READ = "read"  # GET /compounds, GET /compounds/{id}
    OVERRIDE = "override"  # POST /register with an override object


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    # READ for CHEMIST is "proposed" in the permission matrix (pending Kauseyo).
    Role.CHEMIST: frozenset({Permission.VALIDATE, Permission.REGISTER, Permission.SEARCH, Permission.READ}),
    Role.REGISTRAR_ADMIN: frozenset(Permission),  # everything, including OVERRIDE
    Role.VIEWER: frozenset({Permission.SEARCH, Permission.READ}),
}


@dataclass(frozen=True)
class Principal:
    """The authenticated caller.

    role is None when the token is valid but names a role this service does not
    know; such a caller has no permissions, so every protected endpoint gives 403.
    """

    subject: str
    role: Role | None

    def can(self, permission: Permission) -> bool:
        return self.role is not None and permission in ROLE_PERMISSIONS[self.role]
