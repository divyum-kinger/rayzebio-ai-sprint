"""Stereochemistry labels and stereo_key. Expected values for the fixtures are read from the contract fixtures."""

import json
import random
from pathlib import Path

import pytest

pytest.importorskip("rdkit")

from rdkit import Chem  # noqa: E402

from app.chemistry.rdkit_engine.stereo import (  # noqa: E402
    PSEUDO_ASYMMETRIC_WARNING,
    analyse_stereo,
    parse_parent,
)
from app.chemistry.rdkit_engine.standardise import standardise  # noqa: E402

FIXTURES = Path(__file__).resolve().parents[3] / "contracts" / "fixtures" / "compound-registrar"


def stereo(smiles: str):
    result = standardise(smiles)
    assert result.valid, result.errors
    return analyse_stereo(parse_parent(result.parent_smiles))


def centres(smiles: str) -> list[tuple[int, str]]:
    return [(c.atom_index, c.label.value) for c in stereo(smiles).stereochemistry.stereocentres]


def bonds(smiles: str) -> list[tuple[list[int], str]]:
    return [(b.atom_indices, b.label.value) for b in stereo(smiles).stereochemistry.double_bonds]


def fixture_parent(name: str) -> dict:
    """The compound's parent fields (canonical_smiles, stereochemistry, ...) from the fixture."""
    return json.loads((FIXTURES / f"{name}.response.json").read_text(encoding="utf-8"))["data"]["compound"]


# ===== fixtures ======================================================================================


@pytest.mark.parametrize("name", ["01_register_new_parent", "04_register_new_labelled_form"])
def test_fixture_stereochemistry_is_reproduced(name: str) -> None:
    expected = fixture_parent(name)
    submitted = json.loads((FIXTURES / f"{name}.response.json").read_text(encoding="utf-8"))["data"]["submitted_smiles"]
    result = stereo(submitted)
    assert result.stereochemistry.model_dump(mode="json") == expected["stereochemistry"]


def test_fixture_04_has_ten_specified_centres_and_no_undefined_label() -> None:
    result = stereo(json.loads((FIXTURES / "04_register_new_labelled_form.response.json").read_text(encoding="utf-8"))["data"]["submitted_smiles"])
    assert len(result.stereochemistry.stereocentres) == 10
    assert all(c.label.value in ("R", "S") for c in result.stereochemistry.stereocentres)
    assert result.warnings == ()


# ===== labels ==========================================================================================


@pytest.mark.parametrize(
    ("smiles", "label"),
    [("C[C@H](N)C(=O)O", "S"), ("C[C@@H](N)C(=O)O", "R"), ("N[C@@H](C)C(=O)O", "S")],
)
def test_alanine_enantiomers(smiles: str, label: str) -> None:
    assert [lab for _, lab in centres(smiles)] == [label]


def test_centre_index_points_at_the_stereocentre_of_the_stored_parent() -> None:
    result = standardise("C[C@H](N)C(=O)O")
    parent = parse_parent(result.parent_smiles)
    [(index, _)] = centres("C[C@H](N)C(=O)O")
    atom = parent.GetAtomWithIdx(index)
    assert atom.GetSymbol() == "C" and atom.GetDegree() == 3 and atom.GetTotalNumHs() == 1


@pytest.mark.parametrize(("smiles", "label"), [("C/C=C/C", "E"), (r"C/C=C\C", "Z")])
def test_double_bond_labels(smiles: str, label: str) -> None:
    [(ends, lab)] = bonds(smiles)
    assert lab == label and ends[0] < ends[1]


def test_double_bond_indices_point_at_the_double_bond_of_the_stored_parent() -> None:
    parent = parse_parent(standardise("C/C=C/C").parent_smiles)
    [(ends, _)] = bonds("C/C=C/C")
    assert parent.GetBondBetweenAtoms(*ends).GetBondType() == Chem.BondType.DOUBLE


def test_a_structure_without_stereo_elements_has_empty_lists() -> None:
    result = stereo("CCO")
    assert result.stereochemistry.stereocentres == [] and result.stereochemistry.double_bonds == []


def test_ring_double_bond_in_a_small_ring_is_not_a_stereo_element() -> None:
    assert bonds("C1=CCCCC1") == []


def test_double_bond_in_an_eight_membered_ring_has_a_label() -> None:
    assert [lab for _, lab in bonds(r"C1CC/C=C/CCC1")] == ["E"]
    assert [lab for _, lab in bonds(r"C1CC/C=C\CCC1")] == ["Z"]


def test_meso_compound_centres_are_both_specified() -> None:
    assert sorted(lab for _, lab in centres("C[C@H](O)[C@@H](C)O")) == ["R", "S"]


def test_allene_double_bonds_are_not_reported() -> None:
    assert bonds("CC=C=CC") == []


# ===== unspecified stereo (D4) ================================================================================


def test_unspecified_centre_is_reported_as_undefined() -> None:
    assert [lab for _, lab in centres("CC(N)C(=O)O")] == ["UNDEFINED"]


def test_unspecified_double_bond_is_reported_as_undefined() -> None:
    assert [lab for _, lab in bonds("CC=CC")] == ["UNDEFINED"]


def test_partly_specified_structure_mixes_labels() -> None:
    labels = sorted(lab for _, lab in centres("C[C@H](O)C(C)N"))
    assert labels == ["S", "UNDEFINED"] or labels == ["R", "UNDEFINED"]


def test_unspecified_stereo_adds_no_warning() -> None:
    assert stereo("CC(N)C(=O)O").warnings == ()


# ===== pseudo-asymmetric centres (D3) ===========================================================================


@pytest.mark.parametrize("smiles", ["C[C@H]1CC[C@@H](C)CC1", "C[C@H]1CC[C@H](C)CC1"])
def test_pseudo_asymmetric_centres_are_undefined_with_a_warning_never_r_or_s(smiles: str) -> None:
    result = stereo(smiles)
    assert [c.label.value for c in result.stereochemistry.stereocentres] == ["UNDEFINED", "UNDEFINED"]
    indices = [c.atom_index for c in result.stereochemistry.stereocentres]
    assert list(result.warnings) == [PSEUDO_ASYMMETRIC_WARNING.format(index=i) for i in indices]


def test_pseudo_asymmetric_warning_tells_it_apart_from_unspecified_stereo() -> None:
    flat = stereo("CC1CCC(C)CC1")
    specified = stereo("C[C@H]1CC[C@@H](C)CC1")
    assert [c.label.value for c in flat.stereochemistry.stereocentres] == ["UNDEFINED"] * 2
    assert flat.warnings == ()
    assert specified.warnings and all("pseudo-asymmetric" in w and "specifies it" in w for w in specified.warnings)


def test_pseudo_asymmetric_configuration_is_still_in_the_parent_identity() -> None:
    cis = standardise("C[C@H]1CC[C@@H](C)CC1").parent_smiles
    trans = standardise("C[C@H]1CC[C@H](C)CC1").parent_smiles
    assert cis != trans and "@" in cis and "@" in trans


# ===== stereo_key (D5) ==========================================================================================


def test_enantiomers_have_different_parents_and_the_same_stereo_key() -> None:
    r, s = standardise("C[C@@H](N)C(=O)O").parent_smiles, standardise("C[C@H](N)C(=O)O").parent_smiles
    assert r != s
    assert stereo("C[C@@H](N)C(=O)O").stereo_key == stereo("C[C@H](N)C(=O)O").stereo_key


def test_e_and_z_have_the_same_stereo_key() -> None:
    assert stereo("C/C=C/C").stereo_key == stereo(r"C/C=C\C").stereo_key


def test_flat_and_specified_share_a_stereo_key_but_not_a_parent() -> None:
    assert standardise("CC(N)C(=O)O").parent_smiles != standardise("C[C@H](N)C(=O)O").parent_smiles
    assert stereo("CC(N)C(=O)O").stereo_key == stereo("C[C@H](N)C(=O)O").stereo_key


def test_different_constitutions_have_different_stereo_keys() -> None:
    assert stereo("C[C@H](N)C(=O)O").stereo_key != stereo("C[C@H](O)C(=O)O").stereo_key


def test_stereo_key_has_no_stereo_marks() -> None:
    key = stereo("C[C@H](N)/C=C/C(=O)O").stereo_key
    assert not any(ch in key for ch in "@/\\")


def test_stereo_key_ignores_counterions_isotopes_and_charge_state() -> None:
    plain = stereo("C[C@H](N)C(=O)O").stereo_key
    assert stereo("[13CH3][C@H](N)C(=O)O").stereo_key == plain
    assert stereo("C[C@H](N)C(=O)O.Cl").stereo_key == plain
    assert stereo("C[C@H]([NH3+])C(=O)[O-]").stereo_key == plain


def test_fixture_stereo_key_is_the_flat_form_of_its_parent() -> None:
    parent = fixture_parent("01_register_new_parent")["canonical_smiles"]
    flat = Chem.MolFromSmiles(parent)
    Chem.RemoveStereochemistry(flat)
    assert analyse_stereo(parse_parent(parent)).stereo_key == Chem.MolToSmiles(flat, isomericSmiles=False)


# ===== atom-order invariance ======================================================================================


@pytest.mark.parametrize("name", ["01_register_new_parent", "04_register_new_labelled_form"])
def test_stereo_result_is_independent_of_atom_order(name: str) -> None:
    submitted = json.loads((FIXTURES / f"{name}.response.json").read_text(encoding="utf-8"))["data"]["submitted_smiles"]
    expected = stereo(submitted)
    mol = Chem.MolFromSmiles(submitted)
    rng = random.Random(7)
    for _ in range(25):
        order = list(range(mol.GetNumAtoms()))
        rng.shuffle(order)
        again = stereo(Chem.MolToSmiles(Chem.RenumberAtoms(mol, order), canonical=False))
        assert again == expected
