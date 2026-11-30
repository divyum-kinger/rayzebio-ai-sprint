"""Stereochemistry labels and the stereo_key of a canonical parent.

Atom indices are positions in the parent's canonical SMILES, so the parent is re-parsed from that
string: RDKit numbers atoms in string order.

Labels come from RDKit's CIP labeller (rdCIPLabeler). Every stereo element that could carry
stereochemistry is listed: specified ones with their CIP label, unspecified ones as UNDEFINED
(decision D4).

Pseudo-asymmetric centres (CIP r/s) have no label in the contract enum (R, S, UNDEFINED only). By
decision D3 they are NOT mapped to R or S: they are reported as UNDEFINED together with a warning
that says the structure does specify them, which tells them apart from genuinely unspecified
centres. The parent's canonical SMILES still carries the real configuration, so identity is
unaffected. Only tetrahedral centres and double bonds are listed; cumulenes, atropisomers and
other stereo types are not (documented limit), and a double bond that is part of an allene or
cumulene is skipped.
"""

from dataclasses import dataclass

from rdkit import Chem, rdBase
from rdkit.Chem import rdCIPLabeler

from app.schemas.common import DoubleBondLabel, StereocentreLabel
from app.schemas.compound import DoubleBondStereo, Stereocentre, Stereochemistry

PSEUDO_ASYMMETRIC_WARNING = (
    "Stereocentre at atom {index} is pseudo-asymmetric (CIP r/s). The structure specifies it, but the contract "
    "has no label for it, so it is reported as UNDEFINED; the parent's canonical SMILES keeps its configuration."
)
UNLABELLED_WARNING = (
    "Stereo element at {where} is specified in the structure but RDKit could not assign a CIP label, "
    "so it is reported as UNDEFINED; the parent's canonical SMILES keeps its configuration."
)


@dataclass(frozen=True)
class StereoAnalysis:
    stereochemistry: Stereochemistry
    stereo_key: str
    warnings: tuple[str, ...]


def parse_parent(parent_smiles: str) -> Chem.Mol:
    """The parent as RDKit reads its canonical SMILES (atom i = i-th atom of the string)."""
    mol = Chem.MolFromSmiles(parent_smiles)
    if mol is None:
        raise ValueError("a canonical parent SMILES produced by this engine failed to re-parse")
    return mol


def stereo_key(parent: Chem.Mol) -> str:
    """Canonical SMILES of the parent with all stereochemistry removed (same constitution = same key)."""
    flat = Chem.Mol(parent)
    Chem.RemoveStereochemistry(flat)
    return Chem.MolToSmiles(flat, isomericSmiles=False)


def _in_cumulene(bond: Chem.Bond) -> bool:
    def double_bonds(atom: Chem.Atom) -> int:
        return sum(1 for b in atom.GetBonds() if b.GetBondType() == Chem.BondType.DOUBLE)

    return double_bonds(bond.GetBeginAtom()) > 1 or double_bonds(bond.GetEndAtom()) > 1


def analyse_stereo(parent: Chem.Mol) -> StereoAnalysis:
    """Stereo labels, key and warnings for a parent produced by `parse_parent`."""
    centres: list[Stereocentre] = []
    bonds: list[DoubleBondStereo] = []
    warnings: list[str] = []

    with rdBase.BlockLogs():
        labelled = Chem.Mol(parent)
        rdCIPLabeler.AssignCIPLabels(labelled)
        elements = Chem.FindPotentialStereo(labelled)

    for info in elements:
        specified = info.specified == Chem.StereoSpecified.Specified
        if info.type == Chem.StereoType.Atom_Tetrahedral:
            index = info.centeredOn
            cip = labelled.GetAtomWithIdx(index).GetProp("_CIPCode") if labelled.GetAtomWithIdx(index).HasProp("_CIPCode") else None
            if not specified:
                label = StereocentreLabel.UNDEFINED
            elif cip in ("R", "S"):
                label = StereocentreLabel(cip)
            else:
                label = StereocentreLabel.UNDEFINED
                warnings.append(
                    PSEUDO_ASYMMETRIC_WARNING.format(index=index)
                    if cip in ("r", "s")
                    else UNLABELLED_WARNING.format(where=f"atom {index}")
                )
            centres.append(Stereocentre(atom_index=index, label=label))
        elif info.type == Chem.StereoType.Bond_Double:
            bond = labelled.GetBondWithIdx(info.centeredOn)
            if _in_cumulene(bond):
                continue
            ends = sorted((bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()))
            cip = bond.GetProp("_CIPCode") if bond.HasProp("_CIPCode") else None
            if specified and cip in ("E", "Z"):
                label = DoubleBondLabel(cip)
            else:
                label = DoubleBondLabel.UNDEFINED
                if specified:
                    warnings.append(UNLABELLED_WARNING.format(where=f"bond between atoms {ends[0]} and {ends[1]}"))
            bonds.append(DoubleBondStereo(atom_indices=ends, label=label))

    centres.sort(key=lambda c: c.atom_index)
    bonds.sort(key=lambda b: b.atom_indices)
    return StereoAnalysis(
        stereochemistry=Stereochemistry(stereocentres=centres, double_bonds=bonds),
        stereo_key=stereo_key(parent),
        warnings=tuple(warnings),
    )
