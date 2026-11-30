"""Isotope labels on the ligand: find them, strip them from the parent, and give each a position.

The parent never carries isotopes (radiometal-representation.md, rule 2), so labels are recorded
first and stripped afterwards. Each label keeps the position of the atom that carries it, as an
index into the parent's canonical SMILES (decision D1, agreed 2026-11-28: position is part of
form identity).

Symmetric atoms get the lowest position in their symmetry class, so two drawings of one molecule
give the same label. Known limit: one D on each of two equivalent methyls and two D on a single
methyl produce the same label (both are H, 2, count 2, at the lowest methyl position).
"""

from collections import Counter
from dataclasses import dataclass

from rdkit import Chem

from app.schemas.compound import IsotopeLabel

_SOURCE_ATOM = "_ligand_atom"


@dataclass(frozen=True)
class IsotopeSite:
    """An isotope label on, or directly attached to, one heavy atom of the ligand before stripping."""

    atom: int  # index of the heavy atom in the ligand, before stripping
    element: str
    mass_number: int
    count: int


def find_isotopes(ligand: Chem.Mol) -> list[IsotopeSite]:
    """Labelled heavy atoms (count 1) and isotopic hydrogens (counted on the heavy atom they sit on)."""
    sites: list[IsotopeSite] = []
    for atom in ligand.GetAtoms():
        if atom.GetAtomicNum() <= 1:
            continue
        if atom.GetIsotope():
            sites.append(IsotopeSite(atom.GetIdx(), atom.GetSymbol(), atom.GetIsotope(), 1))
        hydrogens = Counter(
            n.GetIsotope() for n in atom.GetNeighbors() if n.GetAtomicNum() == 1 and n.GetIsotope()
        )
        for mass_number, count in sorted(hydrogens.items()):
            sites.append(IsotopeSite(atom.GetIdx(), "H", mass_number, count))
    return sites


def strip_isotopes(ligand: Chem.Mol) -> Chem.Mol:
    """Copy of the ligand with every isotope cleared and the now-ordinary explicit hydrogens removed.

    Heavy atoms keep a private property with their original index, so labels can be located after
    neutralisation and canonicalisation have renumbered the atoms.
    """
    work = Chem.RWMol(ligand)
    for atom in work.GetAtoms():
        atom.SetIntProp(_SOURCE_ATOM, atom.GetIdx())
        atom.SetIsotope(0)
    return Chem.RemoveHs(work)


def locate_labels(parent: Chem.Mol, sites: list[IsotopeSite]) -> tuple[IsotopeLabel, ...]:
    """Contract labels with positions in the canonical SMILES of `parent`.

    `parent` must be the stripped molecule and Chem.MolToSmiles must already have been called on this
    very object: RDKit leaves the SMILES atom order on it, and that order is what positions mean.
    """
    if not sites:
        return ()
    order = list(parent.GetPropsAsDict(includePrivate=True, includeComputed=True)["_smilesAtomOutputOrder"])
    position = {atom_index: place for place, atom_index in enumerate(order)}
    ranks = list(Chem.CanonicalRankAtoms(parent, breakTies=False))  # equal rank = symmetric atoms
    lowest: dict[int, int] = {}
    for atom_index, place in position.items():
        rank = ranks[atom_index]
        lowest[rank] = min(lowest.get(rank, place), place)
    carrier = {a.GetIntProp(_SOURCE_ATOM): a.GetIdx() for a in parent.GetAtoms() if a.HasProp(_SOURCE_ATOM)}

    totals: Counter[tuple[str, int, int]] = Counter()
    for site in sites:
        atom_index = carrier[site.atom]
        totals[(site.element, site.mass_number, lowest[ranks[atom_index]])] += site.count
    return tuple(
        IsotopeLabel(element=element, mass_number=mass_number, count=count, atom_index=place)
        for (element, mass_number, place), count in sorted(totals.items(), key=lambda kv: (kv[0][2], kv[0][0], kv[0][1]))
    )
