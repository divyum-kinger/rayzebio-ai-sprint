"""Who may read what: the one place that turns roles into allowed classifications.

Source: docs/onerayze/permission-matrix.md, section 1. A test checks that the search code
(app/retrieval/retriever.py, ACCESS) holds the same table, so the two cannot drift apart.

PM rule (25 Nov): a user may have several roles and reads the UNION of what their roles
may read. A role name this service does not know grants nothing.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    EMPLOYEE = "EMPLOYEE"
    MANUFACTURING = "MANUFACTURING"
    CLINICAL = "CLINICAL"
    QA = "QA"


# Which document classifications each role may read.
ROLE_CLASSIFICATIONS: dict[str, frozenset[str]] = {
    Role.EMPLOYEE: frozenset({"GENERAL"}),
    Role.MANUFACTURING: frozenset({"GENERAL", "GMP_RESTRICTED"}),
    Role.CLINICAL: frozenset({"GENERAL", "CLINICAL_CONFIDENTIAL"}),
    Role.QA: frozenset({"GENERAL", "GMP_RESTRICTED", "CLINICAL_CONFIDENTIAL"}),
}


def known_roles(names: Iterable[str]) -> frozenset[str]:
    """Keep only the role names this service knows. Unknown names are dropped."""
    return frozenset(name for name in names if name in ROLE_CLASSIFICATIONS)


@dataclass(frozen=True)
class Principal:
    """The authenticated caller.

    roles holds KNOWN role names only. It can be empty: the token is valid, but none of its
    roles is one we know, so the caller has no permissions and gets 403 on every protected
    endpoint.
    """

    subject: str
    roles: frozenset[str]

    @property
    def is_qa(self) -> bool:
        """Only QA may ask for SUPERSEDED and DRAFT versions, and may ingest documents."""
        return Role.QA in self.roles

    @property
    def allowed_classifications(self) -> frozenset[str]:
        """Union of what all of the caller's roles may read."""
        allowed: set[str] = set()
        for role in self.roles:
            allowed |= ROLE_CLASSIFICATIONS[role]
        return frozenset(allowed)

    def can_read(self, classification: str) -> bool:
        return classification in self.allowed_classifications
