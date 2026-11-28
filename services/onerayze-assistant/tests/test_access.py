"""The role rules in app/auth/access.py (PM rule: a user reads the union of their roles)."""

from app.auth.access import ROLE_CLASSIFICATIONS, Principal, known_roles
from app.retrieval import retriever


def principal(*roles: str) -> Principal:
    return Principal(subject="test-user", roles=known_roles(roles))


def test_each_role_reads_what_the_permission_matrix_says() -> None:
    assert principal("EMPLOYEE").allowed_classifications == {"GENERAL"}
    assert principal("MANUFACTURING").allowed_classifications == {"GENERAL", "GMP_RESTRICTED"}
    assert principal("CLINICAL").allowed_classifications == {"GENERAL", "CLINICAL_CONFIDENTIAL"}
    assert principal("QA").allowed_classifications == {"GENERAL", "GMP_RESTRICTED", "CLINICAL_CONFIDENTIAL"}


def test_several_roles_read_the_union() -> None:
    both = principal("MANUFACTURING", "CLINICAL")

    assert both.allowed_classifications == {"GENERAL", "GMP_RESTRICTED", "CLINICAL_CONFIDENTIAL"}
    assert both.can_read("GMP_RESTRICTED") and both.can_read("CLINICAL_CONFIDENTIAL")


def test_a_single_role_cannot_read_the_other_roles_documents() -> None:
    assert not principal("MANUFACTURING").can_read("CLINICAL_CONFIDENTIAL")
    assert not principal("CLINICAL").can_read("GMP_RESTRICTED")
    assert not principal("EMPLOYEE").can_read("GMP_RESTRICTED")
    assert not principal("EMPLOYEE").can_read("CLINICAL_CONFIDENTIAL")


def test_unknown_roles_grant_nothing() -> None:
    nobody = principal("INTERN", "ADMIN", "qa")

    assert nobody.roles == frozenset()
    assert nobody.allowed_classifications == frozenset()
    assert not nobody.can_read("GENERAL")
    assert not nobody.is_qa


def test_only_qa_is_qa() -> None:
    assert principal("QA").is_qa
    assert principal("EMPLOYEE", "QA").is_qa
    assert not principal("MANUFACTURING", "CLINICAL").is_qa


def test_access_table_equals_the_one_in_the_search_code() -> None:
    # Two copies of the rule exist (ours, and Divyum's in app/retrieval/retriever.py).
    # They must never drift apart: if this fails, one of them was edited alone.
    ours = {role: sorted(classes) for role, classes in ROLE_CLASSIFICATIONS.items()}
    theirs = {role: sorted(classes) for role, classes in retriever.ACCESS.items()}

    assert ours == theirs
