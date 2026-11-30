"""Stage 1 of the RDKit engine: strict parsing, fragment handling, neutralisation, canonical parent.

Expected values for fixtures 01-05 and T3 are read from the contract fixtures, never copied here.
"""

import json
import random
from pathlib import Path

import pytest

pytest.importorskip("rdkit")

from rdkit import Chem  # noqa: E402

from app.chemistry.rdkit_engine.fragments import classify_fragments  # noqa: E402
from app.chemistry.rdkit_engine.parsing import MAX_SMILES_LENGTH, parse_smiles  # noqa: E402
from app.chemistry.rdkit_engine.standardise import standardise  # noqa: E402
from app.schemas.common import CounterionCode, RejectionReasonCode  # noqa: E402
from tests.conftest import BASE, auth  # noqa: E402

FIXTURES = Path(__file__).resolve().parents[3] / "contracts" / "fixtures" / "compound-registrar"


def fixture_data(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.response.json").read_text(encoding="utf-8"))["data"]


# ===== parsing.py: strict parser ===========================================================


@pytest.mark.parametrize("smiles", ["CCO", "c1ccccc1", "C[C@H](N)C(=O)O", "CC(=O)[O-].[Na+]", "[177Lu+3]", "[2H]C([2H])C"])
def test_valid_smiles_are_accepted_unchanged(smiles: str) -> None:
    outcome = parse_smiles(smiles)
    assert outcome.error is None and outcome.mol is not None


@pytest.mark.parametrize(
    ("smiles", "expected_in_message"),
    [
        (" ", "empty"),
        ("\t\n", "empty"),
        ("CCO ethanol", "Whitespace"),  # trailing molecule name
        ("CCO ", "Whitespace"),
        (" CCO", "Whitespace"),
        ("CCO\n", "Whitespace"),
        ("CCO |$;;_R1$|", "CXSMILES"),  # CXSMILES extension
        ("CCO|$;;_R1$|", "CXSMILES"),
        ("*CC", "Dummy"),
        ("[*]CC", "Dummy"),
        ("[H]", "no heavy atoms"),
        ("[H][H]", "no heavy atoms"),
        ("CC[Xq]", "could not be parsed"),  # unknown element
        ("CC(C", "could not be parsed"),  # unbalanced parenthesis
        ("C1CC", "could not be parsed"),  # unclosed ring
    ],
)
def test_strict_parser_rejects_unsupported_input(smiles: str, expected_in_message: str) -> None:
    outcome = parse_smiles(smiles)
    assert outcome.mol is None
    assert outcome.error is not None
    assert outcome.error.code == RejectionReasonCode.INVALID_STRUCTURE
    assert expected_in_message in outcome.error.message


def test_fixture_05_rejection_uses_the_fixture_wording() -> None:
    data = fixture_data("05_register_rejected")
    outcome = parse_smiles(data["submitted_smiles"])
    assert outcome.error is not None
    assert outcome.error.code == RejectionReasonCode(data["reason_code"])
    assert outcome.error.message == data["reason"]


def test_kekulisation_failure_is_a_rejection_not_an_exception() -> None:
    outcome = parse_smiles("c1cccc1")  # five aromatic atoms cannot be kekulised
    assert outcome.error is not None and "Structure failed sanitisation" in outcome.error.message


def test_empty_string_is_rejected_at_the_api_boundary(client) -> None:
    """The contract's Smiles type has min_length=1, so "" never reaches the engine."""
    for path in ("validate", "register"):
        response = client.post(f"{BASE}/{path}", json={"smiles": ""}, headers=auth("CHEMIST"))
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# ===== fragments.py: what each fragment is ==================================================

PROCAINAMIDE = "CCN(CC)CCNC(=O)c1ccc(N)cc1"  # basic amine, no stereo: a simple salt-forming ligand
PROCAINAMIDE_PARENT = Chem.MolToSmiles(Chem.MolFromSmiles(PROCAINAMIDE))


def classify(smiles: str):
    outcome = parse_smiles(smiles)
    assert outcome.mol is not None, outcome.error
    return classify_fragments(outcome.mol)


@pytest.mark.parametrize(
    ("counterion", "code", "count"),
    [
        ("Cl", CounterionCode.CHLORIDE, 1),  # HCl drawn neutral
        ("[Cl-]", CounterionCode.CHLORIDE, 1),
        ("OC(=O)C(F)(F)F", CounterionCode.TFA, 1),
        ("[O-]C(=O)C(F)(F)F", CounterionCode.TFA, 1),
        ("CC(=O)O", CounterionCode.ACETATE, 1),
        ("CC(=O)[O-]", CounterionCode.ACETATE, 1),
        ("OC=O", CounterionCode.FORMATE, 1),
        ("[O-]C=O", CounterionCode.FORMATE, 1),
        ("CC(=O)O.CC(=O)O", CounterionCode.ACETATE, 2),  # one acetate and two acetates differ
        ("Cl.Cl", CounterionCode.CHLORIDE, 2),
    ],
)
def test_approved_counterions_are_recognised_with_counts(counterion: str, code: CounterionCode, count: int) -> None:
    result = classify(f"{PROCAINAMIDE}.{counterion}")
    assert not result.errors
    assert result.counterions == {code: count}
    assert Chem.MolToSmiles(result.ligand) == PROCAINAMIDE_PARENT


def test_fragment_order_does_not_matter() -> None:
    a, b = classify(f"{PROCAINAMIDE}.Cl"), classify(f"Cl.{PROCAINAMIDE}")
    assert a.counterions == b.counterions == {CounterionCode.CHLORIDE: 1}


def test_sodium_salt_is_recognised() -> None:
    result = classify("CC(=O)c1ccccc1C(=O)[O-].[Na+]")
    assert not result.errors and result.counterions == {CounterionCode.SODIUM: 1}


def test_mixed_counterions_are_all_counted() -> None:
    result = classify(f"{PROCAINAMIDE}.Cl.OC(=O)C(F)(F)F")
    assert result.counterions == {CounterionCode.CHLORIDE: 1, CounterionCode.TFA: 1}


@pytest.mark.parametrize("fragment", ["CCO", "c1ccccc1", "CS(=O)(=O)O", "CCN(CC)CC", "[2H]O[2H]", "O", "[H+]"])
def test_unknown_fragments_are_reported_never_discarded(fragment: str) -> None:
    result = classify(f"{PROCAINAMIDE}.{fragment}")
    assert result.ligand is None
    (issue,) = result.errors
    assert issue.code == RejectionReasonCode.UNKNOWN_FRAGMENT
    assert issue.offending_fragments == [Chem.MolToSmiles(Chem.MolFromSmiles(fragment))]


def test_heavy_water_is_not_silently_discarded_as_a_solvate() -> None:
    result = classify("CC(N)C(=O)O.[2H]O[2H]")
    assert [i.code for i in result.errors] == [RejectionReasonCode.UNKNOWN_FRAGMENT]
    assert result.errors[0].offending_fragments == ["[2H]O[2H]"]


def test_several_unknown_fragments_are_all_named() -> None:
    (issue,) = classify(f"{PROCAINAMIDE}.CCO.c1ccccc1").errors
    assert sorted(issue.offending_fragments) == ["CCO", "c1ccccc1"]


@pytest.mark.parametrize("ion", ["[Cu+2]", "[Ga+3]", "[Y+3]", "[In+3]", "[68Ga+3]", "[K+]"])
def test_unsupported_metals_are_named(ion: str) -> None:
    result = classify(f"{PROCAINAMIDE}.{ion}")
    (issue,) = result.errors
    assert issue.code == RejectionReasonCode.UNSUPPORTED_METAL
    assert issue.offending_fragments == [Chem.MolToSmiles(Chem.MolFromSmiles(ion))]


@pytest.mark.parametrize(("ion", "mass"), [("[177Lu+3]", 177), ("[Lu+3]", None), ("[225Ac+3]", 225)])
def test_supported_metals_are_recorded_with_mass_number(ion: str, mass: int | None) -> None:
    result = classify(f"{PROCAINAMIDE}.{ion}")
    assert not result.errors
    (metal,) = result.metals
    assert metal.mass_number == mass and metal.element.value == ion.strip("[]+0123456789")


def test_metal_bonded_into_the_ligand_is_rejected_as_invalid_structure() -> None:
    (issue,) = classify(f"{PROCAINAMIDE}.CC(=O)O[Lu]").errors
    assert issue.code == RejectionReasonCode.INVALID_STRUCTURE
    assert "coordination" in issue.message and issue.offending_fragments == [Chem.MolToSmiles(Chem.MolFromSmiles("CC(=O)O[Lu]"))]
    # On its own it also leaves no ligand, which is reported as well.
    assert [i.code for i in classify("CC(=O)O[Lu]").errors] == [RejectionReasonCode.INVALID_STRUCTURE] * 2


def test_covalent_sodium_is_an_unsupported_representation() -> None:
    (issue,) = classify(f"{PROCAINAMIDE}.CC(=O)O[Na]").errors
    assert issue.code == RejectionReasonCode.UNSUPPORTED_METAL


@pytest.mark.parametrize("smiles", ["CC(=O)O", "Cl", "Cl.CC(=O)O", "[177Lu+3]", "[Na+]"])
def test_no_ligand_is_invalid_structure(smiles: str) -> None:
    result = classify(smiles)
    assert result.ligand is None
    assert [i.code for i in result.errors] == [RejectionReasonCode.INVALID_STRUCTURE]
    assert "No ligand" in result.errors[0].message


def test_unsupported_metal_alone_reports_the_metal_and_the_missing_ligand() -> None:
    codes = [i.code for i in classify("[Cu+2]").errors]
    assert codes == [RejectionReasonCode.UNSUPPORTED_METAL, RejectionReasonCode.INVALID_STRUCTURE]


# ===== standardise.py: canonical neutral parent ============================================

ACCEPTED_FIXTURES = [
    "01_register_new_parent",
    "02_register_duplicate",
    "03_register_new_salt_form",
    "04_register_new_labelled_form",
]


@pytest.mark.parametrize("name", ACCEPTED_FIXTURES)
def test_fixture_parent_and_warnings_are_reproduced(name: str) -> None:
    data = fixture_data(name)
    result = standardise(data["submitted_smiles"])
    assert result.valid
    assert result.parent_smiles == data["compound"]["canonical_smiles"]
    assert list(result.warnings) == data["warnings"]  # exact fixture wording


def test_fixture_02_ion_pair_components() -> None:
    result = standardise(fixture_data("02_register_duplicate")["submitted_smiles"])
    assert result.counterions == {CounterionCode.ACETATE: 1} and not result.metals


def test_fixture_03_tfa_components() -> None:
    result = standardise(fixture_data("03_register_new_salt_form")["submitted_smiles"])
    assert result.counterions == {CounterionCode.TFA: 1} and not result.metals


def test_fixture_04_lutetium_components() -> None:
    result = standardise(fixture_data("04_register_new_labelled_form")["submitted_smiles"])
    (metal,) = result.metals
    assert (metal.element.value, metal.mass_number) == ("Lu", 177) and not result.counterions


def test_fixture_05_is_rejected_with_the_fixture_wording() -> None:
    data = fixture_data("05_register_rejected")
    result = standardise(data["submitted_smiles"])
    assert not result.valid and result.parent_smiles is None
    (issue,) = result.errors
    assert (issue.code.value, issue.message) == (data["reason_code"], data["reason"])


def test_t3_two_protonation_states_give_the_same_parent() -> None:
    scenario = json.loads((FIXTURES / "scenarios" / "T3_dotatate_protonation.json").read_text(encoding="utf-8"))
    expected = scenario["steps"][0]["expected_response"]["data"]["compound"]["canonical_smiles"]
    a = standardise(scenario["drawings"]["A"]["smiles"])
    b = standardise(scenario["drawings"]["B"]["smiles"])
    assert a.parent_smiles == b.parent_smiles == expected
    assert a.metals == b.metals and a.warnings == b.warnings
    neutral_source = standardise(scenario["source_structure"]["smiles"])
    assert neutral_source.parent_smiles == expected and neutral_source.warnings == ()


@pytest.mark.parametrize("name", ["01_register_new_parent", "04_register_new_labelled_form"])
def test_canonical_parent_is_independent_of_atom_order(name: str) -> None:
    """Brief: the same molecule written differently (other atom order) must give one parent."""
    data = fixture_data(name)
    mol = Chem.MolFromSmiles(data["submitted_smiles"])
    rng = random.Random(7)
    seen = set()
    for _ in range(100):
        Chem.rdBase.SeedRandomNumberGenerator(rng.randrange(1 << 30))
        seen.add(standardise(Chem.MolToSmiles(mol, doRandom=True, canonical=False)).parent_smiles)
    assert seen == {data["compound"]["canonical_smiles"]}


def test_all_drawings_of_one_salt_share_a_parent() -> None:
    parents = {
        standardise(s).parent_smiles
        for s in (
            PROCAINAMIDE,
            f"{PROCAINAMIDE}.Cl",
            f"Cl.{PROCAINAMIDE}",
            "CC[NH+](CC)CCNC(=O)c1ccc(N)cc1.[Cl-]",
            f"{PROCAINAMIDE}.CC(=O)O",
            "CC[NH+](CC)CCNC(=O)c1ccc(N)cc1.CC(=O)[O-]",
            f"{PROCAINAMIDE}.OC(=O)C(F)(F)F",
        )
    }
    assert parents == {PROCAINAMIDE_PARENT}


def test_hcl_and_acetate_warnings_use_fixture_wording() -> None:
    assert standardise(f"{PROCAINAMIDE}.Cl").warnings == (
        "Counterion CHLORIDE x1 recognised and removed to derive the parent; the form keeps it.",
    )
    assert standardise(f"{PROCAINAMIDE}.CC(=O)O.CC(=O)O").warnings == (
        "Counterion ACETATE x2 recognised and removed to derive the parent; the form keeps it.",
    )


def test_sodium_carboxylate_is_neutralised_to_the_acid_parent() -> None:
    result = standardise("CC(=O)c1ccccc1C(=O)[O-].[Na+]")
    assert result.parent_smiles == Chem.MolToSmiles(Chem.MolFromSmiles("CC(=O)c1ccccc1C(=O)O"))
    assert result.counterions == {CounterionCode.SODIUM: 1}


def test_natural_lutetium_gets_its_own_warning_wording() -> None:
    result = standardise(f"{PROCAINAMIDE}.[Lu+3]")
    assert result.warnings[0] == "Metal Lu (natural abundance) removed to derive the parent; the form keeps it."
    assert result.warnings[-1].startswith("Radiometal is represented as a separate charged ion")


@pytest.mark.parametrize(
    ("smiles", "expected"),
    [
        ("[NH3+]CC(=O)[O-]", "NCC(=O)O"),  # zwitterion -> neutral
        ("NCC(=O)O", "NCC(=O)O"),
        ("[NH3+]CCS(=O)(=O)[O-]", "NCCS(=O)(=O)O"),
        ("C[NH3+]", "CN"),  # lone cation
        ("CC(=O)[O-].[NH3+]C(C)C(=O)O", "CC(N)C(=O)O"),  # acetate removed, ligand neutralised
    ],
)
def test_neutralisation(smiles: str, expected: str) -> None:
    result = standardise(smiles)
    assert result.parent_smiles == Chem.MolToSmiles(Chem.MolFromSmiles(expected))


@pytest.mark.parametrize(
    "smiles",
    ["C[N+](=O)[O-]", "CN=[N+]=[N-]", "C[N+](C)(C)[O-]", "C[N+](C)(C)CC(=O)[O-]", "[O-][n+]1ccccc1", "C[N+](C)(C)C"],
)
def test_charge_separated_groups_and_permanent_charges_are_left_alone(smiles: str) -> None:
    """Nitro, azide, N-oxides, betaine and quaternary ammonium cannot be neutralised by adding or removing H."""
    assert standardise(smiles).parent_smiles == Chem.MolToSmiles(Chem.MolFromSmiles(smiles))


def test_stereochemistry_is_kept_in_the_parent() -> None:
    assert standardise("C[C@H](N)C(=O)O").parent_smiles != standardise("C[C@@H](N)C(=O)O").parent_smiles
    assert standardise("C/C=C/C").parent_smiles != standardise(r"C/C=C\C").parent_smiles


def test_ligand_isotopes_are_stripped_from_the_parent() -> None:
    """Replaces the Stage 1 test that documented isotopes staying in the parent; full coverage is in test_rdkit_isotopes.py."""
    result = standardise("[13CH3]C(=O)Nc1ccc(O)cc1")
    assert result.parent_smiles == standardise("CC(=O)Nc1ccc(O)cc1").parent_smiles
    assert "13" not in result.parent_smiles
    assert result.isotopes and result.warnings


@pytest.mark.parametrize(
    ("smiles", "code"),
    [
        (f"{PROCAINAMIDE}.CCO", "UNKNOWN_FRAGMENT"),
        ("CC(N)C(=O)O.[2H]O[2H]", "UNKNOWN_FRAGMENT"),
        (f"{PROCAINAMIDE}.[Cu+2]", "UNSUPPORTED_METAL"),
        ("CC(=O)O", "INVALID_STRUCTURE"),
        (" ", "INVALID_STRUCTURE"),
        ("CCO ethanol", "INVALID_STRUCTURE"),
    ],
)
def test_rejections_carry_no_parent_and_a_reason(smiles: str, code: str) -> None:
    result = standardise(smiles)
    assert not result.valid and result.parent_smiles is None and not result.warnings
    assert code in {issue.code.value for issue in result.errors}


def test_rejection_keeps_the_submitted_string_untouched() -> None:
    assert standardise("  CCO  ").submitted_smiles == "  CCO  "


# ===== review fixes: input limits, control characters, metals, ligand needs heavy atoms =====


def test_overlong_input_is_rejected_before_it_can_crash_rdkit() -> None:
    """RDKit's SMILES parser overflows the stack at roughly 4,000 atoms and kills the process."""
    for smiles in ("C" * (MAX_SMILES_LENGTH + 1), "C" * 100_000, "C(" * 50_000 + "C" + ")" * 50_000):
        outcome = parse_smiles(smiles)
        assert outcome.mol is None and outcome.error is not None
        assert "maximum accepted length" in outcome.error.message


@pytest.mark.parametrize(
    "smiles",
    ["C" * MAX_SMILES_LENGTH, "C(" + "C(" * 600 + "C" + ")" * 600 + ")", "C1" + "C" * 1990 + "1"],
)
def test_input_at_the_length_limit_is_still_parsed(smiles: str) -> None:
    assert len(smiles) <= MAX_SMILES_LENGTH
    assert parse_smiles(smiles).mol is not None


def test_real_structures_are_far_below_the_length_limit() -> None:
    longest = max(len(fixture_data(n)["submitted_smiles"]) for n in ACCEPTED_FIXTURES)
    assert longest < MAX_SMILES_LENGTH / 4


@pytest.mark.parametrize("smiles", ["CCO\x00junk", "\x00", "CC\x07O", "CCO\x7f", "C\x01C"])
def test_control_characters_are_rejected_not_truncated(smiles: str) -> None:
    outcome = parse_smiles(smiles)
    assert outcome.mol is None and outcome.error is not None
    assert "Control characters" in outcome.error.message


@pytest.mark.parametrize(
    "smiles", [f"{PROCAINAMIDE}.[Lu+3].[Ac+3]", f"{PROCAINAMIDE}.[177Lu+3].[177Lu+3]", f"{PROCAINAMIDE}.[177Lu+3].[Lu+3]"]
)
def test_more_than_one_metal_is_rejected(smiles: str) -> None:
    result = standardise(smiles)
    assert not result.valid and result.parent_smiles is None
    (issue,) = result.errors
    assert issue.code == RejectionReasonCode.INVALID_STRUCTURE
    assert "More than one metal" in issue.message and len(issue.offending_fragments) == 2


@pytest.mark.parametrize("smiles", ["CC(=O)[O-].[H+]", "Cl.[H+]", "CC(=O)O.[H][H]"])
def test_a_fragment_without_heavy_atoms_is_never_the_ligand(smiles: str) -> None:
    result = standardise(smiles)
    assert not result.valid and result.parent_smiles is None
    assert [i.code for i in result.errors] == [RejectionReasonCode.UNKNOWN_FRAGMENT, RejectionReasonCode.INVALID_STRUCTURE]
    assert "No ligand" in result.errors[1].message
