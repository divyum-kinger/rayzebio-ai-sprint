"""RdkitChemistryEngine: assembled ChemistryAnalysis objects, fixture parity, and the engine inside the real API.

Expected values come from the contract fixtures and T3 scenario, never copied here. Form IDs are NOT compared:
the fixture UUID serialisation is unresolved (docs/compound-registrar/decisions.md), so these tests check decisions, registration IDs,
form relationships and idempotency instead.
"""

import logging
import random
from typing import Any

import pytest

pytest.importorskip("rdkit")

from fastapi.testclient import TestClient  # noqa: E402
from rdkit import Chem  # noqa: E402

from app.chemistry.interface import ChemistryAnalysis, ChemistryEngine  # noqa: E402
from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.schemas.common import FormType  # noqa: E402
from tests.conftest import BASE, auth  # noqa: E402
from tests.test_contract_models import FIXTURES, load  # noqa: E402

ENGINE = RdkitChemistryEngine()


def fixture_data(name: str) -> dict[str, Any]:
    return load(FIXTURES / name)["data"]


F01 = fixture_data("01_register_new_parent.response.json")
F02 = fixture_data("02_register_duplicate.response.json")
F03 = fixture_data("03_register_new_salt_form.response.json")
F04 = fixture_data("04_register_new_labelled_form.response.json")
F05 = fixture_data("05_register_rejected.response.json")
T3 = load(FIXTURES / "scenarios" / "T3_dotatate_protonation.json")

ACETATE = next(f["submitted_smiles"] for f in F03["compound"]["forms"] if f["identity"]["counterions"] == {"ACETATE": 1})
PARACETAMOL = "CC(=O)Nc1ccc(O)cc1"


def analyse(smiles: str) -> ChemistryAnalysis:
    return ENGINE.analyse(smiles)


def without_submitted(analysis: ChemistryAnalysis) -> dict[str, Any]:
    return analysis.model_dump(mode="json", exclude={"submitted_smiles"})


def expected_form(data: dict[str, Any]) -> dict[str, Any]:
    """The form a fixture's submission resolved to."""
    return next(f for f in data["compound"]["forms"] if f["form_id"] == data["form_id"])


# ===== basics =====================================================================================


def test_engine_satisfies_the_interface_and_reports_its_version() -> None:
    engine: ChemistryEngine = RdkitChemistryEngine()
    assert engine.version == "rdkit-2025.09.2"


def test_engine_is_a_pure_function_of_the_input() -> None:
    assert analyse(F04["submitted_smiles"]) == analyse(F04["submitted_smiles"])


def test_empty_string_is_the_one_input_the_engine_cannot_represent() -> None:
    """ChemistryAnalysis needs a non-empty submitted_smiles; the API rejects '' with 422 first."""
    with pytest.raises(ValueError):
        analyse("")


def test_whitespace_only_is_a_normal_rejection() -> None:
    result = analyse("   ")
    assert not result.valid and result.errors[0].code.value == "INVALID_STRUCTURE"


def test_the_engine_never_logs_the_submitted_structure(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        analyse(F04["submitted_smiles"])
        analyse("not a smiles")
    assert "177Lu" not in caplog.text and "not a smiles" not in caplog.text


# ===== fixture parity ===================================================================================


@pytest.mark.parametrize(
    "fixture", [F01, F02, F03, F04], ids=["01_new_parent", "02_duplicate", "03_salt_form", "04_labelled_form"]
)
def test_fixture_analysis_matches_the_contract(fixture: dict[str, Any]) -> None:
    result = analyse(fixture["submitted_smiles"])
    compound, form = fixture["compound"], expected_form(fixture)
    assert result.valid and result.errors == []
    assert result.parent is not None and result.form_components is not None
    expected_parent = {
        k: compound[k]
        for k in ("canonical_smiles", "stereochemistry", "molecular_formula", "molecular_weight", "heavy_atom_count")
    }
    assert result.parent.model_dump(mode="json") == expected_parent
    components = {k: v for k, v in form["identity"].items() if k != "registration_id"}
    assert result.form_components.model_dump(mode="json") == components
    assert result.form_type == FormType(form["form_type"])
    assert result.warnings == fixture["warnings"]


@pytest.mark.parametrize("which", ["A", "B"])
def test_t3_drawings_give_the_fixture_04_analysis(which: str) -> None:
    drawing = analyse(T3["drawings"][which]["smiles"])
    reference = analyse(F04["submitted_smiles"])
    assert drawing.parent == reference.parent and drawing.form_components == reference.form_components
    assert drawing.form_type == FormType.LABELLED


def test_fixture_05_rejection_is_reproduced() -> None:
    result = analyse(F05["submitted_smiles"])
    assert not result.valid
    assert result.parent is None and result.form_components is None
    assert result.form_type is None and result.stereo_key is None
    [error] = result.errors
    assert (error.code.value, error.message, error.offending_fragments) == (
        F05["reason_code"],
        F05["reason"],
        F05["offending_fragments"],
    )


@pytest.mark.parametrize(
    ("smiles", "code"),
    [
        ("not a smiles", "INVALID_STRUCTURE"),
        ("CC(=O)Nc1ccc(O)cc1.[Cu+2]", "UNSUPPORTED_METAL"),
        ("CC(=O)Nc1ccc(O)cc1.CCO", "UNKNOWN_FRAGMENT"),
        ("[177Lu+3]", "INVALID_STRUCTURE"),
    ],
)
def test_rejections_are_complete_analyses_with_a_reason(smiles: str, code: str) -> None:
    result = analyse(smiles)
    assert not result.valid and result.errors[0].code.value == code and result.submitted_smiles == smiles


# ===== form type ===================================================================================


@pytest.mark.parametrize(
    ("smiles", "form_type"),
    [
        (PARACETAMOL, FormType.BASE),
        (PARACETAMOL + ".Cl", FormType.SALT),
        (PARACETAMOL + ".[177Lu+3]", FormType.LABELLED),
        ("[13CH3]C(=O)Nc1ccc(O)cc1", FormType.LABELLED),
        ("[13CH3]C(=O)Nc1ccc(O)cc1.Cl", FormType.LABELLED),
        (PARACETAMOL + ".[177Lu+3].Cl", FormType.LABELLED),
    ],
)
def test_form_type(smiles: str, form_type: FormType) -> None:
    assert analyse(smiles).form_type == form_type


def test_labelled_salt_keeps_its_counterions() -> None:
    components = analyse("[13CH3]C(=O)Nc1ccc(O)cc1.Cl").form_components
    assert components is not None and [c.value for c in components.counterions] == ["CHLORIDE"]
    assert len(components.isotope_labels) == 1


# ===== properties ===================================================================================


def test_properties_come_from_the_parent_not_the_submitted_form() -> None:
    plain = analyse(PARACETAMOL).parent
    for submitted in ("[13CH3]C(=O)Nc1ccc(O)cc1", "[2H]C([2H])([2H])C(=O)Nc1ccc(O)cc1", PARACETAMOL + ".Cl", PARACETAMOL + ".[177Lu+3]"):
        assert analyse(submitted).parent == plain


def test_paracetamol_properties() -> None:
    parent = analyse(PARACETAMOL).parent
    assert parent is not None
    assert (parent.molecular_formula, parent.molecular_weight, parent.heavy_atom_count) == ("C8H9NO2", 151.165, 11)


# ===== atom-order invariance =========================================================================


def shuffled(smiles: str, rng: random.Random) -> str:
    mol = Chem.MolFromSmiles(smiles)
    order = list(range(mol.GetNumAtoms()))
    rng.shuffle(order)
    return Chem.MolToSmiles(Chem.RenumberAtoms(mol, order), canonical=False)


@pytest.mark.parametrize("fixture", [F01, F04], ids=["01_tamoxifen", "04_lu_dotatate"])
def test_analysis_is_independent_of_atom_order(fixture: dict[str, Any]) -> None:
    expected = without_submitted(analyse(fixture["submitted_smiles"]))
    mol_smiles = fixture["submitted_smiles"]
    rng = random.Random(2026)
    for _ in range(100):
        assert without_submitted(analyse(shuffled(mol_smiles, rng))) == expected


@pytest.mark.parametrize(
    "smiles",
    ["[2H]C([2H])N(C)C(=O)C", "[13CH3]N(C)C(=O)C", "CC(=O)N[13c]1ccc(O)cc1.Cl", "C[C@H]1CC[C@@H](C)CC1", "C[C@H](O)[C@@H](C)O"],
)
def test_edge_cases_are_independent_of_atom_order(smiles: str) -> None:
    expected = without_submitted(analyse(smiles))
    rng = random.Random(11)
    for _ in range(40):
        assert without_submitted(analyse(shuffled(smiles, rng))) == expected


# ===== stereoisomers ======================================================================================


def test_enantiomers_are_two_parents_with_one_stereo_key() -> None:
    r, s = analyse("C[C@@H](N)C(=O)O"), analyse("C[C@H](N)C(=O)O")
    assert r.parent.canonical_smiles != s.parent.canonical_smiles
    assert r.stereo_key == s.stereo_key
    assert [c.label.value for c in r.parent.stereochemistry.stereocentres] == ["R"]
    assert [c.label.value for c in s.parent.stereochemistry.stereocentres] == ["S"]


def test_e_and_z_are_two_parents_with_one_stereo_key() -> None:
    e, z = analyse("C/C=C/C"), analyse(r"C/C=C\C")
    assert e.parent.canonical_smiles != z.parent.canonical_smiles and e.stereo_key == z.stereo_key


def test_tamoxifen_z_isomer_is_a_different_parent_from_fixture_01() -> None:
    """The Z isomer is not in the fixtures; it is made by flipping fixture 01's double bond in RDKit."""
    e_smiles = F01["submitted_smiles"]
    mol = Chem.MolFromSmiles(e_smiles)
    bond = next(b for b in mol.GetBonds() if b.GetStereo() == Chem.BondStereo.STEREOE)
    bond.SetStereo(Chem.BondStereo.STEREOZ)
    e, z = analyse(e_smiles), analyse(Chem.MolToSmiles(mol))
    assert [b.label.value for b in e.parent.stereochemistry.double_bonds] == ["E"]
    assert [b.label.value for b in z.parent.stereochemistry.double_bonds] == ["Z"]
    assert e.parent.canonical_smiles != z.parent.canonical_smiles and e.stereo_key == z.stereo_key


def test_flat_and_specified_are_separate_parents_sharing_a_stereo_key() -> None:
    flat, specified = analyse("CC(N)C(=O)O"), analyse("C[C@H](N)C(=O)O")
    assert flat.parent.canonical_smiles != specified.parent.canonical_smiles and flat.stereo_key == specified.stereo_key


def test_diastereomers_are_different_parents() -> None:
    assert analyse("C[C@H](O)[C@@H](C)O").parent.canonical_smiles != analyse("C[C@H](O)[C@H](C)O").parent.canonical_smiles


def test_meso_compound_drawn_either_way_is_one_parent() -> None:
    assert analyse("C[C@H](O)[C@@H](C)O").parent == analyse("C[C@@H](O)[C@H](C)O").parent


def test_pseudo_asymmetric_ring_is_undefined_with_a_warning_and_keeps_cis_trans_apart() -> None:
    cis, trans = analyse("C[C@H]1CC[C@@H](C)CC1"), analyse("C[C@H]1CC[C@H](C)CC1")
    assert cis.parent.canonical_smiles != trans.parent.canonical_smiles
    assert all(c.label.value == "UNDEFINED" for c in cis.parent.stereochemistry.stereocentres)
    assert len(cis.warnings) == 2 and all("pseudo-asymmetric" in w for w in cis.warnings)


def test_stereo_key_is_unchanged_by_salt_metal_and_isotopes() -> None:
    plain = analyse("C[C@H](N)C(=O)O").stereo_key
    for smiles in ("C[C@H](N)C(=O)O.Cl", "[13CH3][C@H](N)C(=O)O", "C[C@H](N)C(=O)O.[177Lu+3]"):
        assert analyse(smiles).stereo_key == plain


# ===== isotopologues =========================================================================================


def test_isotopologues_share_a_parent_but_not_their_components() -> None:
    plain, c13, d3 = analyse(PARACETAMOL), analyse("[13CH3]C(=O)Nc1ccc(O)cc1"), analyse("[2H]C([2H])([2H])C(=O)Nc1ccc(O)cc1")
    assert plain.parent == c13.parent == d3.parent
    assert len({a.form_components.comparison_key() for a in (plain, c13, d3)}) == 3


def test_isotope_position_changes_form_components() -> None:
    a, b = analyse("[13CH3]C(=O)Nc1ccc(O)cc1"), analyse("CC(=O)N[13c]1ccc(O)cc1")
    assert a.parent == b.parent and a.form_components != b.form_components


def test_isotope_warning_is_present_and_comes_from_the_agreed_wording() -> None:
    assert analyse("[13CH3]C(=O)Nc1ccc(O)cc1").warnings == ["Isotope label 13C x1 removed to derive the parent; the form keeps it."]


def test_parent_is_a_fixed_point_of_the_engine() -> None:
    for smiles in (F01["submitted_smiles"], F04["submitted_smiles"], "[13CH3][C@H](N)C(=O)O.Cl", "C[C@H]1CC[C@@H](C)CC1"):
        parent = analyse(smiles).parent
        assert parent is not None
        assert analyse(parent.canonical_smiles).parent == parent


# ===== contract models and schema ===================================================================================


@pytest.mark.parametrize(
    "smiles",
    [F01["submitted_smiles"], F03["submitted_smiles"], F04["submitted_smiles"], "[13CH3]C(=O)Nc1ccc(O)cc1.Cl", "CC1CCC(C)CC1", "not a smiles", F05["submitted_smiles"]],
)
def test_validation_result_matches_the_json_schema(smiles: str, assert_matches_def) -> None:
    assert_matches_def(analyse(smiles).to_validation_result().model_dump(mode="json"), "ValidationResult")


def test_fuzzed_labelled_inputs_never_raise_and_stay_consistent() -> None:
    rng = random.Random(5)
    base = [F01["submitted_smiles"], F04["submitted_smiles"], PARACETAMOL, "[13CH3][C@H](N)C(=O)O.Cl", "C[C@H]1CC[C@@H](C)CC1"]
    alphabet = "CNOcn()[]=#@/\\+-.123Hl"
    for _ in range(300):
        s = rng.choice(base)
        i = rng.randrange(len(s))
        mutated = s[:i] + rng.choice(alphabet) + s[i + 1 :]
        result = analyse(mutated)
        assert result.valid == (not result.errors)


# ===== inside the real API ===================================================================================


@pytest.fixture
def rdkit_client(settings) -> TestClient:
    return TestClient(create_app(settings=settings, engine=RdkitChemistryEngine()))


def register(client: TestClient, smiles: str) -> dict[str, Any]:
    response = client.post(f"{BASE}/register", json={"smiles": smiles}, headers=auth("CHEMIST"))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_validate_endpoint_uses_the_rdkit_engine(rdkit_client: TestClient, assert_envelope) -> None:
    response = rdkit_client.post(f"{BASE}/validate", json={"smiles": F04["submitted_smiles"]}, headers=auth("CHEMIST"))
    assert response.status_code == 200
    body = response.json()
    assert_envelope(body)
    assert body["meta"]["model_version"].endswith("+rdkit-2025.09.2")  # service version + engine version
    assert body["data"]["valid"] is True
    assert body["data"]["parent"]["canonical_smiles"] == F04["compound"]["canonical_smiles"]
    assert body["data"]["warnings"] == F04["warnings"]


def test_validate_endpoint_rejects_invalid_structures_with_the_fixture_reason(rdkit_client: TestClient) -> None:
    response = rdkit_client.post(f"{BASE}/validate", json={"smiles": F05["submitted_smiles"]}, headers=auth("CHEMIST"))
    data = response.json()["data"]
    assert response.status_code == 200 and data["valid"] is False
    assert data["errors"][0]["message"] == F05["reason"]


def test_fixture_story_with_the_real_engine(rdkit_client: TestClient, assert_matches_def) -> None:
    def step(smiles: str) -> dict[str, Any]:
        data = register(rdkit_client, smiles)
        assert_matches_def(data, "RegistrationResult")
        return data

    first = step(ACETATE)
    assert (first["decision"], first["registration_id"]) == ("NEW_PARENT", "RZ-000001")
    redrawn = step(F02["submitted_smiles"])
    assert (redrawn["decision"], redrawn["form_id"]) == ("DUPLICATE", first["form_id"])
    again = step(ACETATE)
    assert (again["decision"], again["registration_id"], again["form_id"]) == ("DUPLICATE", "RZ-000001", first["form_id"])
    tfa = step(F03["submitted_smiles"])
    assert (tfa["decision"], tfa["registration_id"]) == ("NEW_SALT_FORM", "RZ-000001")
    lu = step(F04["submitted_smiles"])
    assert (lu["decision"], lu["registration_id"], lu["warnings"]) == ("NEW_LABELLED_FORM", "RZ-000001", F04["warnings"])
    lu_b = step(T3["drawings"]["B"]["smiles"])
    assert (lu_b["decision"], lu_b["form_id"]) == ("DUPLICATE", lu["form_id"])
    rejected = step(F05["submitted_smiles"])
    assert (rejected["decision"], rejected["registration_id"], rejected["reason_code"]) == ("REJECTED", None, "INVALID_STRUCTURE")
    assert rejected["reason"] == F05["reason"]
    tamoxifen = step(F01["submitted_smiles"])
    assert (tamoxifen["decision"], tamoxifen["registration_id"]) == ("NEW_PARENT", "RZ-000002")


def test_stereoisomers_are_never_merged_by_the_registry(rdkit_client: TestClient) -> None:
    e = register(rdkit_client, "C/C=C/C")
    z = register(rdkit_client, r"C/C=C\C")
    assert (e["decision"], z["decision"]) == ("NEW_PARENT", "NEW_PARENT")
    assert e["registration_id"] != z["registration_id"]
    assert z["compound"]["stereo_relative_of"] == [e["registration_id"]]


def test_isotopologues_become_forms_of_one_parent(rdkit_client: TestClient) -> None:
    base = register(rdkit_client, PARACETAMOL)
    c13 = register(rdkit_client, "[13CH3]C(=O)Nc1ccc(O)cc1")
    ring = register(rdkit_client, "CC(=O)N[13c]1ccc(O)cc1")
    again = register(rdkit_client, "[13CH3]C(=O)Nc1ccc(O)cc1")
    assert base["decision"] == "NEW_PARENT"
    assert (c13["decision"], ring["decision"]) == ("NEW_LABELLED_FORM", "NEW_LABELLED_FORM")
    assert c13["registration_id"] == ring["registration_id"] == base["registration_id"]
    assert c13["form_id"] != ring["form_id"]
    assert (again["decision"], again["form_id"]) == ("DUPLICATE", c13["form_id"])


def test_symmetric_drawings_of_one_labelled_form_are_duplicates(rdkit_client: TestClient) -> None:
    first = register(rdkit_client, "CC(=O)N(C)[13CH3]")
    assert first["decision"] == "NEW_PARENT"  # first sight registers the labelled drawing's parent
    second = register(rdkit_client, "CC(=O)N([13CH3])C")
    assert (second["decision"], second["form_id"]) == ("DUPLICATE", first["form_id"])
