"""Isotope handling: labels are recorded with a position, stripped from the parent, and reported.

Position identity (decision D1): the label's atom_index is the carrying atom's position in the
parent's canonical SMILES, using the lowest position within the atom's symmetry class.
"""

import random

import pytest

pytest.importorskip("rdkit")

from rdkit import Chem  # noqa: E402

from app.chemistry.rdkit_engine.standardise import ISOTOPE_WARNING, standardise  # noqa: E402
from app.schemas.common import CounterionCode  # noqa: E402

PARACETAMOL = "CC(=O)Nc1ccc(O)cc1"
DMA = "CN(C)C(=O)C"  # N,N-dimethylacetamide: two equivalent N-methyls


def labels(smiles: str) -> list[tuple[str, int, int, int | None]]:
    result = standardise(smiles)
    assert result.valid, result.errors
    return [(i.element, i.mass_number, i.count, i.atom_index) for i in result.isotopes]


def shuffled(smiles: str, seed: int) -> str:
    mol = Chem.MolFromSmiles(smiles)
    order = list(range(mol.GetNumAtoms()))
    random.Random(seed).shuffle(order)
    return Chem.MolToSmiles(Chem.RenumberAtoms(mol, order), canonical=False)


# ===== the parent never carries isotopes ======================================================


@pytest.mark.parametrize(
    "labelled",
    ["[13CH3]C(=O)Nc1ccc(O)cc1", "CC(=O)N[13c]1ccc(O)cc1", "[2H]C([2H])([2H])C(=O)Nc1ccc(O)cc1", "CC(=O)Nc1ccc(O[2H])cc1"],
)
def test_parent_equals_the_unlabelled_parent(labelled: str) -> None:
    assert standardise(labelled).parent_smiles == standardise(PARACETAMOL).parent_smiles


def test_parent_is_idempotent_for_labelled_input() -> None:
    parent = standardise("[13CH3]C(=O)Nc1ccc(O)cc1").parent_smiles
    assert standardise(parent).parent_smiles == parent
    assert standardise(parent).isotopes == ()


def test_unlabelled_structures_have_no_isotopes_or_isotope_warnings() -> None:
    result = standardise(PARACETAMOL)
    assert result.isotopes == ()
    assert not any("Isotope" in w for w in result.warnings)


# ===== what is recorded ==============================================================================


def test_carbon_13_is_one_label_on_its_atom() -> None:
    [(element, mass, count, position)] = labels("[13CH3]C(=O)Nc1ccc(O)cc1")
    assert (element, mass, count) == ("C", 13, 1)
    parent = Chem.MolFromSmiles(standardise(PARACETAMOL).parent_smiles)
    assert parent.GetAtomWithIdx(position).GetSymbol() == "C"


def test_trideuteromethyl_is_one_label_with_count_three_on_the_carbon() -> None:
    [(element, mass, count, position)] = labels("[2H]C([2H])([2H])C(=O)Nc1ccc(O)cc1")
    assert (element, mass, count) == ("H", 2, 3)
    parent = Chem.MolFromSmiles(standardise(PARACETAMOL).parent_smiles)
    carrier = parent.GetAtomWithIdx(position)
    assert carrier.GetSymbol() == "C" and carrier.GetTotalNumHs() == 3  # the methyl, not another atom


def test_label_on_a_heavy_atom_and_its_hydrogens_gives_two_labels_at_one_position() -> None:
    result = labels("[2H][13C]([2H])([2H])C(=O)Nc1ccc(O)cc1")
    assert sorted((e, m, c) for e, m, c, _ in result) == [("C", 13, 1), ("H", 2, 3)]
    assert len({p for *_, p in result}) == 1


def test_deuterium_on_a_heteroatom_is_recorded_on_that_atom() -> None:
    [(element, mass, count, position)] = labels("CC(=O)Nc1ccc(O[2H])cc1")
    parent = Chem.MolFromSmiles(standardise(PARACETAMOL).parent_smiles)
    assert (element, mass, count) == ("H", 2, 1)
    assert parent.GetAtomWithIdx(position).GetSymbol() == "O"


# ===== position identity (D1) =========================================================================


def test_labels_at_different_positions_are_different() -> None:
    assert labels("[13CH3]C(=O)Nc1ccc(O)cc1") != labels("CC(=O)N[13c]1ccc(O)cc1")
    assert labels("CC(=O)N[13c]1ccc(O)cc1") != labels("CC(=O)Nc1cc[13c](O)cc1")


def test_equivalent_symmetric_positions_give_the_same_label() -> None:
    """Either N-methyl of dimethylacetamide, and either ortho carbon of the ring, is the same site."""
    assert labels("[13CH3]N(C)C(=O)C") == labels("CN([13CH3])C(=O)C")
    assert labels("CC(=O)Nc1[13cH]cc(O)cc1") == labels("CC(=O)Nc1ccc(O)c[13cH]1")  # the two ortho carbons
    assert labels("CC(=O)Nc1c[13cH]c(O)cc1") == labels("CC(=O)Nc1ccc(O)[13cH]c1")  # the two meta carbons
    assert labels("CC(=O)Nc1[13cH]cc(O)cc1") != labels("CC(=O)Nc1c[13cH]c(O)cc1")  # ortho is not meta


def test_symmetric_label_takes_the_lowest_position_of_its_class() -> None:
    parent = Chem.MolFromSmiles(standardise(DMA).parent_smiles)
    methyls = [a.GetIdx() for a in parent.GetAtoms() if a.GetSymbol() == "C" and a.GetDegree() == 1 and a.GetNeighbors()[0].GetSymbol() == "N"]
    assert len(methyls) == 2
    [(*_, position)] = labels("[13CH3]N(C)C(=O)C")
    assert position == min(methyls)


def test_two_deuteriums_on_one_methyl_equals_one_on_each_equivalent_methyl() -> None:
    """Documented limit of position identity: these two different molecules get the same label."""
    on_one = labels("[2H]C([2H])N(C)C(=O)C")
    on_each = labels("[2H]CN(C[2H])C(=O)C")
    assert on_one == on_each == [("H", 2, 2, on_one[0][3])]


def test_deuterium_on_two_inequivalent_methyls_stays_two_labels() -> None:
    both = labels("[2H]CC(=O)N(C)C[2H]")  # one D on the acetyl methyl, one on an N-methyl
    assert [(e, m, c) for e, m, c, _ in both] == [("H", 2, 1), ("H", 2, 1)]
    assert both[0][3] != both[1][3]


def test_isotope_position_does_not_depend_on_atom_order() -> None:
    for smiles in ["[13CH3]C(=O)Nc1ccc(O)cc1", "CC(=O)N[13c]1ccc(O)cc1", "[2H]C([2H])([2H])C(=O)Nc1ccc(O)cc1", "[2H]C([2H])N(C)C(=O)C"]:
        expected = labels(smiles)
        for seed in range(25):
            assert labels(shuffled(smiles, seed)) == expected, (smiles, seed)


# ===== warnings ============================================================================================


def test_each_isotope_removal_is_reported_in_the_agreed_wording() -> None:
    assert standardise("[13CH3]C(=O)Nc1ccc(O)cc1").warnings == (ISOTOPE_WARNING.format(label="13C", count=1),)
    assert ISOTOPE_WARNING.format(label="13C", count=1) == "Isotope label 13C x1 removed to derive the parent; the form keeps it."
    assert standardise("[2H]C([2H])([2H])C(=O)Nc1ccc(O)cc1").warnings == (ISOTOPE_WARNING.format(label="2H", count=3),)


def test_one_warning_per_isotope_even_when_it_sits_at_two_positions() -> None:
    result = standardise("[2H]CC(=O)N([2H])c1ccc(O)cc1")
    assert len(result.isotopes) == 2
    assert result.warnings == (ISOTOPE_WARNING.format(label="2H", count=2),)


def test_warnings_come_in_a_fixed_order_with_salts_and_metals() -> None:
    result = standardise("[13CH3]C(=O)Nc1ccc(O)cc1.[177Lu+3].Cl")
    assert result.warnings[0].startswith("Counterion CHLORIDE")
    assert result.warnings[1].startswith("Isotope label 13C")
    assert result.warnings[2].startswith("Metal Lu-177")
    assert result.counterions == {CounterionCode.CHLORIDE: 1}


# ===== interaction with other Stage 1 features ============================================================


def test_isotope_labels_are_independent_of_counterions_and_metal() -> None:
    plain = labels("[13CH3]C(=O)Nc1ccc(O)cc1")
    assert labels("[13CH3]C(=O)Nc1ccc(O)cc1.[Na+].[O-]C(=O)C") == plain
    assert labels("[13CH3]C(=O)Nc1ccc(O)cc1.[177Lu+3]") == plain


def test_isotopes_survive_neutralisation_and_keep_their_position() -> None:
    neutral = labels("[13CH3]C(=O)CC(=O)O")
    ion = labels("[13CH3]C(=O)CC(=O)[O-].[Na+]")
    assert neutral == ion


def test_labelled_counterion_is_not_silently_accepted_as_a_plain_counterion() -> None:
    result = standardise("CC(=O)Nc1ccc(O)cc1.[2H]C([2H])([2H])C(=O)O")
    assert not result.valid  # an isotope-labelled counterion is an unknown fragment (radiometal doc, open item 6)


def test_stereo_is_kept_alongside_isotopes() -> None:
    labelled = standardise("[13CH3][C@H](N)C(=O)O")
    assert labelled.parent_smiles == standardise("C[C@H](N)C(=O)O").parent_smiles
    assert labelled.parent_smiles != standardise("C[C@@H](N)C(=O)O").parent_smiles


def test_isotope_created_stereocentre_is_lost_in_the_parent_documented_limit() -> None:
    """CHD(F)Cl: the two enantiomers differ only by an isotope, so they share parent and label (not modelled)."""
    left = standardise("[2H][C@H](F)Cl")
    right = standardise("[2H][C@@H](F)Cl")
    assert left.parent_smiles == right.parent_smiles == "FCCl"
    assert left.isotopes == right.isotopes


def test_explicit_protium_is_a_label_too() -> None:
    [(element, mass, count, _)] = labels("[1H]C(C)(C)C(=O)O")
    assert (element, mass, count) == ("H", 1, 1)
