"""Parent structure, form components, forms and compounds.

Cross-field rules that JSON Schema expresses with if/then/allOf (or cannot
express at all) are implemented as model validators, so an invalid record can
never be built by the service.
"""

import json
from typing import Annotated, ClassVar, Self

from pydantic import Field, PositiveInt, model_validator

from app.schemas.common import (
    ContractModel,
    CounterionCode,
    DoubleBondLabel,
    FormId,
    FormType,
    MetalElement,
    NonEmptyStr,
    RegistrationId,
    Smiles,
    StereocentreLabel,
)

NonNegativeInt = Annotated[int, Field(ge=0)]

# ----- Stereochemistry -------------------------------------------------------


class Stereocentre(ContractModel):
    atom_index: NonNegativeInt
    label: StereocentreLabel


class DoubleBondStereo(ContractModel):
    atom_indices: Annotated[list[NonNegativeInt], Field(min_length=2, max_length=2)]
    label: DoubleBondLabel


class Stereochemistry(ContractModel):
    stereocentres: list[Stereocentre]
    double_bonds: list[DoubleBondStereo]


# ----- Parent --------------------------------------------------------------------


class ParentStructure(ContractModel):
    """Neutral parent. canonical_smiles is the parent identity key."""

    canonical_smiles: Smiles
    stereochemistry: Stereochemistry
    molecular_formula: NonEmptyStr
    molecular_weight: Annotated[float, Field(gt=0)]
    heavy_atom_count: PositiveInt


# ----- Form components -----------------------------------------------------------


class Metal(ContractModel):
    """Radiometal or cold metal. mass_number None = natural abundance (required, nullable)."""

    element: MetalElement
    mass_number: PositiveInt | None


class IsotopeLabel(ContractModel):
    OMIT_IF_NONE: ClassVar[frozenset[str]] = frozenset({"atom_index"})

    element: Annotated[str, Field(pattern=r"^[A-Z][a-z]?$")]
    mass_number: PositiveInt
    count: PositiveInt
    atom_index: NonNegativeInt | None = None  # provisional in the contract


class FormComponents(ContractModel):
    """Normalised components of a form (no parent ID). Returned by /validate."""

    metal: Metal | None
    counterions: dict[CounterionCode, PositiveInt]
    isotope_labels: list[IsotopeLabel]

    @model_validator(mode="after")
    def _isotope_labels_unique(self) -> Self:
        dumped = [label.model_dump_json() for label in self.isotope_labels]
        if len(dumped) != len(set(dumped)):
            raise ValueError("isotope_labels must not contain duplicates")
        return self

    def is_empty(self) -> bool:
        return self.metal is None and not self.counterions and not self.isotope_labels

    def comparison_key(self) -> str:
        """Order-independent text key, so {TFA:1, ACETATE:1} equals {ACETATE:1, TFA:1}.

        Used only to compare identities inside the service. It is NOT the form_id
        algorithm (that must match Ansh's fixtures and is still to be agreed).
        """
        data = self.model_dump(mode="json")
        data["isotope_labels"] = sorted(data["isotope_labels"], key=lambda d: json.dumps(d, sort_keys=True))
        return json.dumps(data, sort_keys=True)


class FormIdentity(FormComponents):
    """The form identity key: parent registration ID + normalised components."""

    registration_id: RegistrationId


# ----- Forms and compounds -------------------------------------------------------


class CompoundForm(ContractModel):
    form_id: FormId
    form_type: FormType
    identity: FormIdentity
    submitted_smiles: Smiles | None
    derived_from_form_id: FormId | None

    @model_validator(mode="after")
    def _check_form_rules(self) -> Self:
        # Either the form was submitted, or it is a BASE derived from another form.
        submitted = self.submitted_smiles is not None and self.derived_from_form_id is None
        derived = (
            self.form_type == FormType.BASE
            and self.submitted_smiles is None
            and self.derived_from_form_id is not None
        )
        if not (submitted or derived):
            raise ValueError(
                "a form needs submitted_smiles and no derived_from_form_id, "
                "or (BASE only) derived_from_form_id and no submitted_smiles"
            )

        ident = self.identity
        if self.form_type == FormType.BASE and not ident.is_empty():
            raise ValueError("a BASE form has no metal, counterions or isotope labels")
        if self.form_type == FormType.SALT and (
            ident.metal is not None or ident.isotope_labels or not ident.counterions
        ):
            raise ValueError("a SALT form has counterions only")
        if self.form_type == FormType.LABELLED and ident.metal is None and not ident.isotope_labels:
            raise ValueError("a LABELLED form has a metal or isotope labels")
        return self


class Compound(ParentStructure):
    """A registered parent with all its forms."""

    registration_id: RegistrationId
    stereo_relative_of: list[RegistrationId]
    forms: Annotated[list[CompoundForm], Field(min_length=1)]

    @model_validator(mode="after")
    def _check_compound_rules(self) -> Self:
        if len(set(self.stereo_relative_of)) != len(self.stereo_relative_of):
            raise ValueError("stereo_relative_of must not contain duplicates")

        base_count = sum(1 for f in self.forms if f.form_type == FormType.BASE)
        if base_count != 1:
            raise ValueError(f"a compound has exactly one BASE form (found {base_count})")

        form_ids = {f.form_id for f in self.forms}
        if len(form_ids) != len(self.forms):
            raise ValueError("form_id values must be unique within a compound")

        identities = set()
        for form in self.forms:
            if form.identity.registration_id != self.registration_id:
                raise ValueError(
                    f"form {form.form_id} belongs to {form.identity.registration_id}, not {self.registration_id}"
                )
            key = form.identity.comparison_key()
            if key in identities:
                raise ValueError("two forms of a compound have the same identity")
            identities.add(key)
            if form.derived_from_form_id is not None and form.derived_from_form_id not in form_ids - {form.form_id}:
                raise ValueError(f"form {form.form_id} is derived from a form not in this compound")
        return self

    def find_form(self, form_id: str) -> CompoundForm | None:
        return next((f for f in self.forms if f.form_id == form_id), None)
