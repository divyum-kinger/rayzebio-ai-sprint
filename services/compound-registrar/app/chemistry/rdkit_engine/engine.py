"""RdkitChemistryEngine: the ChemistryEngine implementation backed by RDKit.

It only analyses a structure. Registration decisions, IDs, the database and the audit log belong
to the backend. Invalid input is a normal result (valid=False with errors), never an exception.
The one exception is an empty string, which ChemistryAnalysis cannot represent (submitted_smiles
must be non-empty); the API rejects it with 422 before it reaches the engine.
"""

import rdkit

from app.chemistry.interface import ChemistryAnalysis
from app.chemistry.rdkit_engine.properties import calculate_properties
from app.chemistry.rdkit_engine.standardise import StandardisedStructure, standardise
from app.chemistry.rdkit_engine.stereo import analyse_stereo, parse_parent
from app.schemas.common import FormType, MetalElement
from app.schemas.compound import FormComponents, Metal, ParentStructure


def _form_type(components: FormComponents) -> FormType:
    """BASE: nothing extra. LABELLED: a metal or isotope labels (counterions allowed alongside). SALT: counterions only."""
    if components.metal is not None or components.isotope_labels:
        return FormType.LABELLED
    return FormType.SALT if components.counterions else FormType.BASE


class RdkitChemistryEngine:
    version = f"rdkit-{rdkit.__version__}"

    def analyse(self, smiles: str) -> ChemistryAnalysis:
        standardised = standardise(smiles)
        if not standardised.valid:
            return ChemistryAnalysis(submitted_smiles=smiles, valid=False, errors=list(standardised.errors))
        return self._assemble(smiles, standardised)

    @staticmethod
    def _assemble(smiles: str, standardised: StandardisedStructure) -> ChemistryAnalysis:
        assert standardised.parent_smiles is not None
        parent = parse_parent(standardised.parent_smiles)
        stereo = analyse_stereo(parent)
        properties = calculate_properties(parent)

        metal = None
        if standardised.metals:  # at most one: more are rejected during standardisation
            fragment = standardised.metals[0]
            metal = Metal(element=MetalElement(fragment.element), mass_number=fragment.mass_number)
        components = FormComponents(
            metal=metal,
            counterions=dict(standardised.counterions),
            isotope_labels=list(standardised.isotopes),
        )
        return ChemistryAnalysis(
            submitted_smiles=smiles,
            valid=True,
            parent=ParentStructure(
                canonical_smiles=standardised.parent_smiles,
                stereochemistry=stereo.stereochemistry,
                molecular_formula=properties.molecular_formula,
                molecular_weight=properties.molecular_weight,
                heavy_atom_count=properties.heavy_atom_count,
            ),
            form_components=components,
            form_type=_form_type(components),
            stereo_key=stereo.stereo_key,
            warnings=[*standardised.warnings, *stereo.warnings],
        )
