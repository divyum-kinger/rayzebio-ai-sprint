"""Standardisation: SMILES in, canonical neutral parent plus fragment and isotope information out.

Pipeline: strict parse and sanitise -> classify fragments -> strip approved counterions and
supported metal ions -> record and strip ligand isotope labels -> neutralise the ligand ->
canonical isomeric SMILES. Every removal is reported as a warning (rule 12), and the parent is
isotope-free.

Stereochemistry labels, stereo_key and molecular properties are computed from `parent_smiles` by
`stereo.py` and `properties.py`; `engine.py` assembles the ChemistryAnalysis.
"""

from collections import Counter
from dataclasses import dataclass

from rdkit import Chem, rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize

from app.chemistry.rdkit_engine.fragments import MetalFragment, classify_fragments
from app.chemistry.rdkit_engine.isotopes import find_isotopes, locate_labels, strip_isotopes
from app.chemistry.rdkit_engine.parsing import invalid_structure, parse_smiles
from app.schemas.common import CounterionCode
from app.schemas.compound import IsotopeLabel
from app.schemas.results import ValidationIssue

# Wording follows contract fixtures 02-04 exactly.
COUNTERION_WARNING = "Counterion {code} x{count} recognised and removed to derive the parent; the form keeps it."
ISOTOPE_WARNING = "Isotope label {label} x{count} removed to derive the parent; the form keeps it."  # new wording, no fixture
METAL_WARNING = "Metal {label} removed to derive the parent; the form keeps it."
RADIOMETAL_WARNING = (
    "Radiometal is represented as a separate charged ion with no metal-chelator bonds; "
    "coordination is not modelled (provisional)."
)


@dataclass(frozen=True)
class StandardisedStructure:
    """Outcome of Stage 1. valid=True: parent_smiles is set and errors is empty; otherwise the reverse."""

    submitted_smiles: str
    parent_smiles: str | None
    counterions: dict[CounterionCode, int]
    metals: tuple[MetalFragment, ...]
    warnings: tuple[str, ...]
    errors: tuple[ValidationIssue, ...]
    isotopes: tuple[IsotopeLabel, ...] = ()  # ligand isotope labels, positioned in parent_smiles

    @property
    def valid(self) -> bool:
        return not self.errors


def _rejected(smiles: str, errors: tuple[ValidationIssue, ...]) -> StandardisedStructure:
    return StandardisedStructure(smiles, None, {}, (), (), errors)


def _warnings(
    counterions: dict[CounterionCode, int], isotopes: tuple[IsotopeLabel, ...], metals: tuple[MetalFragment, ...]
) -> tuple[str, ...]:
    out = [COUNTERION_WARNING.format(code=code.value, count=n) for code, n in sorted(counterions.items())]
    totals: Counter[tuple[str, int]] = Counter()  # one warning per isotope, however many positions carry it
    for label in isotopes:
        totals[(label.element, label.mass_number)] += label.count
    out += [
        ISOTOPE_WARNING.format(label=f"{mass}{element}", count=count)
        for (element, mass), count in sorted(totals.items())
    ]
    for metal in metals:
        label = f"{metal.element.value}-{metal.mass_number}" if metal.mass_number else f"{metal.element.value} (natural abundance)"
        out.append(METAL_WARNING.format(label=label))
    if metals:
        out.append(RADIOMETAL_WARNING)
    return tuple(out)


def standardise(smiles: str) -> StandardisedStructure:
    """Run Stage 1 on one submitted SMILES. Invalid input is returned as errors, never raised."""
    parsed = parse_smiles(smiles)
    if parsed.mol is None:
        assert parsed.error is not None
        return _rejected(smiles, (parsed.error,))

    classified = classify_fragments(parsed.mol)
    if classified.errors or classified.ligand is None:
        return _rejected(smiles, classified.errors)

    sites = find_isotopes(classified.ligand)
    try:
        with rdBase.BlockLogs():
            ligand = strip_isotopes(classified.ligand) if sites else classified.ligand
            neutral = rdMolStandardize.Uncharger().uncharge(ligand)
            Chem.SanitizeMol(neutral)
            parent_smiles = Chem.MolToSmiles(neutral)  # canonical, isomeric
            isotopes = locate_labels(neutral, sites)
    except (Chem.MolSanitizeException, ValueError, RuntimeError) as exc:
        return _rejected(smiles, (invalid_structure(f"Structure failed sanitisation after neutralisation: {exc}"),))

    return StandardisedStructure(
        submitted_smiles=smiles,
        parent_smiles=parent_smiles,
        counterions=classified.counterions,
        metals=classified.metals,
        warnings=_warnings(classified.counterions, isotopes, classified.metals),
        errors=(),
        isotopes=isotopes,
    )
