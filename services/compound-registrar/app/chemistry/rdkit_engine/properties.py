"""Molecular properties of the neutral, isotope-free parent (formula, molecular weight, heavy atoms).

Computed from the parent only, so a salt, a labelled drawing and the plain structure all report the
same values. Weight is the average molecular weight, rounded to 3 decimals as in the contract fixtures.
"""

from dataclasses import dataclass

from rdkit import Chem
from rdkit.Chem import Descriptors, rdMolDescriptors


@dataclass(frozen=True)
class Properties:
    molecular_formula: str
    molecular_weight: float
    heavy_atom_count: int


def calculate_properties(parent: Chem.Mol) -> Properties:
    return Properties(
        molecular_formula=rdMolDescriptors.CalcMolFormula(parent),
        molecular_weight=round(Descriptors.MolWt(parent), 3),
        heavy_atom_count=parent.GetNumHeavyAtoms(),
    )
