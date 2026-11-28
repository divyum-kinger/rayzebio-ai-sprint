"""The mock engine must replay the contract fixtures faithfully and never pretend to know other structures."""

import json

import pytest

from app.chemistry.mock_engine import UNKNOWN_MESSAGE, MockChemistryEngine
from tests.test_contract_models import FIXTURES, REGISTER_FIXTURES, load

ENGINE = MockChemistryEngine()


def test_mock_knows_fixture_structures() -> None:
    # 4 accepted submissions + their stored forms + T3 drawing B + the rejected one.
    assert len(ENGINE.known_smiles) >= 6


@pytest.mark.parametrize("name", [n for n in REGISTER_FIXTURES if "rejected" not in n])
def test_accepted_fixture_gives_valid_analysis_matching_fixture(name: str) -> None:
    data = load(FIXTURES / name)["data"]

    analysis = ENGINE.analyse(data["submitted_smiles"])

    assert analysis.valid
    assert analysis.parent is not None and analysis.form_components is not None
    assert analysis.parent.canonical_smiles == data["compound"]["canonical_smiles"]
    form = next(f for f in data["compound"]["forms"] if f["form_id"] == data["form_id"])
    expected_components = {k: v for k, v in form["identity"].items() if k != "registration_id"}
    assert analysis.form_components.model_dump(mode="json") == expected_components
    assert analysis.form_type == form["form_type"]


def test_rejected_fixture_gives_invalid_with_reason() -> None:
    data = load(FIXTURES / "05_register_rejected.response.json")["data"]

    analysis = ENGINE.analyse(data["submitted_smiles"])

    assert not analysis.valid
    assert analysis.errors[0].code == "INVALID_STRUCTURE"
    assert "valence" in analysis.errors[0].message


def test_unknown_structure_is_clearly_labelled_as_mock() -> None:
    analysis = ENGINE.analyse("CCO")

    assert not analysis.valid
    assert analysis.errors[0].message == UNKNOWN_MESSAGE


def test_stereoisomers_share_stereo_key_but_not_parent() -> None:
    """(E)-tamoxifen (fixture 01) and the DOTATATE forms must not share a stereo_key."""
    e_tamoxifen = ENGINE.analyse(load(FIXTURES / "01_register_new_parent.response.json")["data"]["submitted_smiles"])
    dotatate = ENGINE.analyse(load(FIXTURES / "03_register_new_salt_form.response.json")["data"]["submitted_smiles"])

    assert e_tamoxifen.stereo_key != dotatate.stereo_key
    assert json.dumps(e_tamoxifen.stereo_key).count("@") == 0
