"""The Pydantic models must agree with Ansh's contract and fixtures.

Round-trip test: fixture JSON -> model -> JSON must give back exactly the
fixture. If it does, the models accept everything the contract shows and
produce nothing the contract does not allow.
"""

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from app.schemas.compound import Compound
from app.schemas.requests import ListCompoundsQuery, RegisterRequest, SimilaritySearchRequest
from app.schemas.results import CompoundPage, RegistrationResult, ValidationResult
from tests.conftest import REPO_ROOT

FIXTURES = REPO_ROOT / "contracts" / "fixtures" / "compound-registrar"
REGISTER_FIXTURES = sorted(p.name for p in FIXTURES.glob("0[1-5]_register_*.response.json"))
T3_PATH = FIXTURES / "scenarios" / "T3_dotatate_protonation.json"


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def round_trip(model: type[BaseModel], data: dict[str, Any]) -> dict[str, Any]:
    return model.model_validate(data).model_dump(mode="json")


def test_all_five_registration_fixtures_found() -> None:
    assert len(REGISTER_FIXTURES) == 5


@pytest.mark.parametrize("name", REGISTER_FIXTURES)
def test_registration_fixture_round_trips(name: str, assert_matches_def) -> None:
    data = load(FIXTURES / name)["data"]

    output = round_trip(RegistrationResult, data)

    assert output == data
    assert_matches_def(output, "RegistrationResult")


def test_t3_scenario_responses_round_trip(assert_matches_def) -> None:
    models = {"#/$defs/RegisterResponse": RegistrationResult, "#/$defs/CompoundResponse": Compound}
    for step in load(T3_PATH)["steps"]:
        model = models[step["expected_response_schema"]]
        data = step["expected_response"]["data"]

        output = round_trip(model, data)

        assert output == data, f"T3 step {step['step']} changed in round trip"
        assert_matches_def(output, model.__name__)


# ----- Rules the models must enforce (each case breaks one rule) -------------------


@pytest.fixture
def salt_result() -> dict[str, Any]:
    """Fixture 03 (NEW_SALT_FORM): compound RZ-000002 with BASE, ACETATE and TFA forms."""
    return copy.deepcopy(load(FIXTURES / "03_register_new_salt_form.response.json")["data"])


def test_rejects_unknown_field(salt_result: dict[str, Any]) -> None:
    salt_result["unexpected"] = 1
    with pytest.raises(ValidationError, match="Extra inputs"):
        RegistrationResult.model_validate(salt_result)


def test_rejects_bad_registration_id(salt_result: dict[str, Any]) -> None:
    salt_result["registration_id"] = "RZ-12"
    with pytest.raises(ValidationError):
        RegistrationResult.model_validate(salt_result)


def test_rejects_two_base_forms(salt_result: dict[str, Any]) -> None:
    acetate = salt_result["compound"]["forms"][1]
    acetate["form_type"] = "BASE"
    acetate["identity"]["counterions"] = {}  # a valid BASE on its own, so only the count rule can fail
    with pytest.raises(ValidationError, match="exactly one BASE"):
        RegistrationResult.model_validate(salt_result)


def test_rejects_salt_with_metal(salt_result: dict[str, Any]) -> None:
    salt_result["compound"]["forms"][2]["identity"]["metal"] = {"element": "Lu", "mass_number": 177}
    with pytest.raises(ValidationError, match="SALT"):
        RegistrationResult.model_validate(salt_result)


def test_rejects_unsupported_metal(salt_result: dict[str, Any]) -> None:
    form = salt_result["compound"]["forms"][2]
    form["form_type"] = "LABELLED"
    form["identity"]["metal"] = {"element": "Ga", "mass_number": 68}
    with pytest.raises(ValidationError):
        RegistrationResult.model_validate(salt_result)


def test_rejects_form_of_another_parent(salt_result: dict[str, Any]) -> None:
    salt_result["compound"]["forms"][2]["identity"]["registration_id"] = "RZ-000099"
    with pytest.raises(ValidationError, match="belongs to"):
        RegistrationResult.model_validate(salt_result)


def test_rejects_duplicate_identity_even_if_key_order_differs(salt_result: dict[str, Any]) -> None:
    forms = salt_result["compound"]["forms"]
    forms[1]["identity"]["counterions"] = {"TFA": 1, "ACETATE": 1}
    forms[2]["identity"]["counterions"] = {"ACETATE": 1, "TFA": 1}
    with pytest.raises(ValidationError, match="same identity"):
        RegistrationResult.model_validate(salt_result)


def test_rejects_form_id_not_in_compound(salt_result: dict[str, Any]) -> None:
    salt_result["form_id"] = "not-a-form-of-this-compound"
    with pytest.raises(ValidationError, match="form_id"):
        RegistrationResult.model_validate(salt_result)


def test_rejected_decision_must_not_issue_an_id() -> None:
    data = load(FIXTURES / "05_register_rejected.response.json")["data"]
    data["registration_id"] = "RZ-000004"
    with pytest.raises(ValidationError, match="REJECTED"):
        RegistrationResult.model_validate(data)


def test_unknown_fragment_must_name_the_fragment() -> None:
    data = load(FIXTURES / "05_register_rejected.response.json")["data"]
    data["reason_code"] = "UNKNOWN_FRAGMENT"
    data["offending_fragments"] = []
    with pytest.raises(ValidationError, match="offending fragment"):
        RegistrationResult.model_validate(data)


def test_override_echo_is_omitted_when_absent(salt_result: dict[str, Any]) -> None:
    output = round_trip(RegistrationResult, salt_result)
    assert "override" not in output


def test_validation_result_invalid_needs_an_error() -> None:
    with pytest.raises(ValidationError, match="valid:false"):
        ValidationResult.model_validate(
            {"valid": False, "submitted_smiles": "C", "parent": None,
             "form_components": None, "warnings": [], "errors": []}
        )


def test_compound_page_total_pages_must_match() -> None:
    with pytest.raises(ValidationError, match="total_pages"):
        CompoundPage.model_validate({"items": [], "page": 1, "page_size": 20, "total_items": 41, "total_pages": 2})
    page = CompoundPage.model_validate({"items": [], "page": 1, "page_size": 20, "total_items": 41, "total_pages": 3})
    assert page.total_pages == 3


# ----- Requests -----------------------------------------------------------------------


def test_register_request_override_needs_non_empty_reason() -> None:
    assert RegisterRequest.model_validate({"smiles": "C", "override": {"reason": "approved"}}).override
    with pytest.raises(ValidationError):
        RegisterRequest.model_validate({"smiles": "C", "override": {"reason": ""}})
    with pytest.raises(ValidationError):
        RegisterRequest.model_validate({"smiles": "C", "override": {}})


def test_register_request_rejects_empty_smiles_and_extra_fields() -> None:
    with pytest.raises(ValidationError):
        RegisterRequest.model_validate({"smiles": ""})
    with pytest.raises(ValidationError):
        RegisterRequest.model_validate({"smiles": "C", "role": "REGISTRAR_ADMIN"})


def test_similarity_top_k_defaults_to_10() -> None:
    assert SimilaritySearchRequest.model_validate({"smiles": "C"}).top_k == 10


@pytest.mark.parametrize("bad_top_k", [0, 101, "5", 5.0, True])
def test_similarity_top_k_out_of_range_or_mistyped(bad_top_k: Any) -> None:
    with pytest.raises(ValidationError):
        SimilaritySearchRequest.model_validate({"smiles": "C", "top_k": bad_top_k})


def test_list_query_defaults_and_limits() -> None:
    query = ListCompoundsQuery.model_validate({})
    assert (query.page, query.page_size, query.sort) == (1, 20, "registration_id")
    # Query strings arrive as text, so "2" must be accepted here.
    assert ListCompoundsQuery.model_validate({"page": "2", "sort": "-molecular_weight"}).page == 2
    with pytest.raises(ValidationError):
        ListCompoundsQuery.model_validate({"page_size": 101})
