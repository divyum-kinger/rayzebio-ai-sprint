"""Split a sanitised molecule into fragments and say what each one is.

Every fragment ends up as exactly one of: ligand, approved counterion, supported metal ion, or an
error. Nothing is dropped silently (radiometal-representation.md, rule 12): a fragment that is
none of the first three is reported with its SMILES.

Approved counterions come from the contract enum (TFA, ACETATE, FORMATE, CHLORIDE, SODIUM). The
table below lists the neutral and ionic drawings of each, matched on canonical SMILES. It is a
small fixed table for this sprint, not a general recogniser.
"""

from collections import Counter
from dataclasses import dataclass, field

from rdkit import Chem

from app.chemistry.rdkit_engine.parsing import invalid_structure
from app.schemas.common import CounterionCode, MetalElement, RejectionReasonCode
from app.schemas.results import ValidationIssue


def _canon(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles)
    assert mol is not None, smiles
    return Chem.MolToSmiles(mol)


# Neutral and ionic drawings of each approved counterion (rule 15).
_COUNTERION_DRAWINGS: dict[CounterionCode, tuple[str, ...]] = {
    CounterionCode.CHLORIDE: ("Cl", "[Cl-]"),
    CounterionCode.TFA: ("OC(=O)C(F)(F)F", "[O-]C(=O)C(F)(F)F"),
    CounterionCode.ACETATE: ("CC(=O)O", "CC(=O)[O-]"),
    CounterionCode.FORMATE: ("OC=O", "[O-]C=O"),
    CounterionCode.SODIUM: ("[Na+]",),
}
COUNTERION_BY_SMILES: dict[str, CounterionCode] = {
    _canon(drawing): code for code, drawings in _COUNTERION_DRAWINGS.items() for drawing in drawings
}

SUPPORTED_METALS = frozenset(element.value for element in MetalElement)

# Atomic numbers treated as metals: alkali, alkaline earth, transition, post-transition,
# lanthanides and actinides. Metalloids (B, Si, Ge, As, Sb, Te) are not metals here.
_METAL_NUMBERS = frozenset(
    {3, 4, 11, 12, 13}
    | set(range(19, 32))
    | set(range(37, 51))
    | set(range(55, 85))
    | set(range(87, 104))
)

NO_LIGAND_MESSAGE = (
    "No ligand structure found: the submission contains only approved counterions, metal ions "
    "or unsupported fragments."
)


@dataclass(frozen=True)
class MetalFragment:
    """A supported metal ion written as its own fragment, e.g. [177Lu+3]. mass_number None = natural."""

    element: MetalElement
    mass_number: int | None
    smiles: str


@dataclass(frozen=True)
class FragmentClassification:
    ligand: Chem.Mol | None
    counterions: dict[CounterionCode, int]
    metals: tuple[MetalFragment, ...]
    errors: tuple[ValidationIssue, ...] = field(default_factory=tuple)


def _is_metal(atom: Chem.Atom) -> bool:
    return atom.GetAtomicNum() in _METAL_NUMBERS


def classify_fragments(mol: Chem.Mol) -> FragmentClassification:
    counterions: Counter[CounterionCode] = Counter()
    metals: list[MetalFragment] = []
    candidates: list[tuple[int, str, Chem.Mol]] = []  # ligand candidates: (heavy atoms, SMILES, fragment)
    unsupported_metal: list[tuple[str, str]] = []  # (fragment SMILES, element symbols)
    errors: list[ValidationIssue] = []

    for frag in Chem.GetMolFrags(mol, asMols=True):
        smiles = Chem.MolToSmiles(frag)
        code = COUNTERION_BY_SMILES.get(smiles)
        if code is not None:
            counterions[code] += 1
            continue

        metal_atoms = [a for a in frag.GetAtoms() if _is_metal(a)]
        if not metal_atoms:
            candidates.append((frag.GetNumHeavyAtoms(), smiles, frag))
            continue

        symbols = sorted({a.GetSymbol() for a in metal_atoms})
        if frag.GetNumAtoms() == 1 and symbols[0] in SUPPORTED_METALS:
            isotope = metal_atoms[0].GetIsotope()
            metals.append(MetalFragment(MetalElement(symbols[0]), isotope or None, smiles))
        elif set(symbols) <= SUPPORTED_METALS:
            # Lu or Ac bonded into a larger fragment: coordination is deliberately not modelled.
            errors.append(
                invalid_structure(
                    f"{'/'.join(symbols)} is bonded to other atoms in this fragment; coordination is not modelled, "
                    "so a metal must be written as a separate ion (for example [177Lu+3]).",
                    [smiles],
                )
            )
        else:
            unsupported_metal.append((smiles, "/".join(s for s in symbols if s not in SUPPORTED_METALS)))

    if unsupported_metal:
        elements = ", ".join(sorted({el for _, el in unsupported_metal}))
        errors.append(
            ValidationIssue(
                code=RejectionReasonCode.UNSUPPORTED_METAL,
                message=f"Unsupported metal ({elements}): only {' and '.join(sorted(SUPPORTED_METALS))} are supported.",
                offending_fragments=[s for s, _ in unsupported_metal],
            )
        )

    if len(metals) > 1:
        # The contract's form identity holds a single metal (Lu or Ac), so several cannot be represented.
        errors.append(
            invalid_structure(
                "More than one metal ion found; only one Lu or Ac ion per structure is supported.",
                [m.smiles for m in metals],
            )
        )

    ligand: Chem.Mol | None = None
    # Largest fragment is the ligand; ties are broken on SMILES so the result is deterministic.
    # A fragment without heavy atoms (for example a bare proton) can never be the ligand.
    candidates.sort(key=lambda c: (-c[0], c[1]))
    if candidates and candidates[0][0] > 0:
        ligand = candidates[0][2]
        leftovers = candidates[1:]
    else:
        leftovers = candidates
    if leftovers:
        errors.append(
            ValidationIssue(
                code=RejectionReasonCode.UNKNOWN_FRAGMENT,
                message="Fragment is not the ligand, an approved counterion or a supported metal ion.",
                offending_fragments=[smiles for _, smiles, _ in leftovers],
            )
        )
    if ligand is None:
        errors.append(invalid_structure(NO_LIGAND_MESSAGE))

    return FragmentClassification(
        ligand=None if errors else ligand,
        counterions=dict(counterions),
        metals=tuple(metals),
        errors=tuple(errors),
    )
