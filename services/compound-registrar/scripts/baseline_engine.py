"""Naive canonical-SMILES baseline (evaluation only; never used by the service).

Exact behaviour, so the comparison with the real engine is honest:
- Parse with RDKit's default `Chem.MolFromSmiles` (sanitised, whitespace and trailing text tolerated as RDKit allows).
  If it does not parse, the structure is rejected as INVALID_STRUCTURE. Nothing else is ever rejected.
- The parent is the canonical isomeric SMILES of the WHOLE submitted molecule: all fragments, counterions,
  metals, charges and isotopes are kept. Nothing is stripped, neutralised or classified.
- Form components are always empty and the form type is always BASE.
- Stereo labels are not computed (empty lists); stereo_key is the non-isomeric canonical SMILES.

What this means for results: two drawings are "the same parent" only if their whole canonical strings are identical,
so any salt, charge state, isotope or metal makes a new parent; unknown fragments and unsupported metals are accepted;
stereoisomers stay separate because canonical SMILES keeps stereo. It is the simplest thing that could work, not a
strawman for stereo, but it cannot do the salt, labelled-form or rejection work.
"""

from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, rdMolDescriptors

from app.chemistry.interface import ChemistryAnalysis
from app.schemas.common import FormType, RejectionReasonCode
from app.schemas.compound import FormComponents, ParentStructure, Stereochemistry
from app.schemas.results import ValidationIssue


class NaiveCanonicalEngine:
    version = "baseline-naive-canonical-smiles"

    def analyse(self, smiles: str) -> ChemistryAnalysis:
        with rdBase.BlockLogs():
            mol = Chem.MolFromSmiles(smiles)
        if mol is None or mol.GetNumHeavyAtoms() == 0:
            issue = ValidationIssue(
                code=RejectionReasonCode.INVALID_STRUCTURE, message="RDKit could not parse the structure.", offending_fragments=[]
            )
            return ChemistryAnalysis(submitted_smiles=smiles, valid=False, errors=[issue])
        canonical = Chem.MolToSmiles(mol)
        flat = Chem.Mol(mol)
        Chem.RemoveStereochemistry(flat)
        return ChemistryAnalysis(
            submitted_smiles=smiles,
            valid=True,
            parent=ParentStructure(
                canonical_smiles=canonical,
                stereochemistry=Stereochemistry(stereocentres=[], double_bonds=[]),
                molecular_formula=rdMolDescriptors.CalcMolFormula(mol),
                molecular_weight=round(Descriptors.MolWt(mol), 3),
                heavy_atom_count=mol.GetNumHeavyAtoms(),
            ),
            form_components=FormComponents(metal=None, counterions={}, isotope_labels=[]),
            form_type=FormType.BASE,
            stereo_key=Chem.MolToSmiles(flat, isomericSmiles=False),
        )
