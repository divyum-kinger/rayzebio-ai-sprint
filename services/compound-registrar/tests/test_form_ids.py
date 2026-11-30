"""Generated form IDs must equal the form IDs in the contract fixtures.

The fixtures' form_id values are uuid5(namespace, "<registration_id>|<components JSON>").
Nothing else checked that the service builds the same IDs, which is how a placeholder
namespace went unnoticed. This regenerates every fixture form ID with the configured
namespace and the real make_form_id.
"""

from typing import Any

import pytest

from app.config import get_settings
from app.db.ids import make_form_id
from app.schemas.compound import FormComponents
from tests.test_contract_models import FIXTURES, load


def fixture_forms() -> list[tuple[str, dict[str, Any]]]:
    """Every object in the fixtures that has a form_id and an identity, with its file name."""
    found: list[tuple[str, dict[str, Any]]] = []

    def walk(node: Any, name: str) -> None:
        if isinstance(node, dict):
            if "form_id" in node and "identity" in node:
                found.append((name, node))
            for value in node.values():
                walk(value, name)
        elif isinstance(node, list):
            for value in node:
                walk(value, name)

    for path in sorted(FIXTURES.rglob("*.json")):
        walk(load(path), path.name)
    return found


FORMS = fixture_forms()


def test_fixtures_contain_forms() -> None:
    assert len({form["form_id"] for _, form in FORMS}) >= 5  # the five distinct forms of fixtures 01-04


@pytest.mark.parametrize(("name", "form"), FORMS, ids=[f"{n}:{f['form_id'][:8]}" for n, f in FORMS])
def test_generated_form_id_matches_fixture(name: str, form: dict[str, Any]) -> None:
    identity = dict(form["identity"])
    registration_id = identity.pop("registration_id")
    components = FormComponents.model_validate(identity)

    generated = make_form_id(get_settings().form_id_namespace, registration_id, components)

    assert generated == form["form_id"], f"{name}: form ID differs from the contract fixture"
