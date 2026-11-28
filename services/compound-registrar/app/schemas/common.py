"""Shared building blocks: base model, constrained string types and enums."""

from enum import StrEnum
from typing import Annotated, Any, ClassVar

from pydantic import BaseModel, ConfigDict, SerializerFunctionWrapHandler, StringConstraints, model_serializer


class ContractModel(BaseModel):
    """Base for every contract model.

    extra="forbid" mirrors the schema's "unevaluatedProperties": false:
    an unknown field is an error, not silently ignored.

    Some fields are optional in the contract, meaning "leave the key out",
    not "send null" (e.g. RegistrationResult.override). List those in
    OMIT_IF_NONE and they are dropped from the output when they are None.
    """

    model_config = ConfigDict(extra="forbid")

    OMIT_IF_NONE: ClassVar[frozenset[str]] = frozenset()

    @model_serializer(mode="wrap")
    def _omit_optional_nones(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        data = handler(self)
        for name in self.OMIT_IF_NONE:
            if data.get(name, "present") is None:
                del data[name]
        return data


# ----- Constrained strings ---------------------------------------------------

RegistrationId = Annotated[str, StringConstraints(pattern=r"^RZ-[0-9]{6}$")]
FormId = Annotated[str, StringConstraints(min_length=1, max_length=64)]
Smiles = Annotated[str, StringConstraints(min_length=1)]
NonEmptyStr = Annotated[str, StringConstraints(min_length=1)]


# ----- Enums -------------------------------------------------------------------


class Decision(StrEnum):
    NEW_PARENT = "NEW_PARENT"
    DUPLICATE = "DUPLICATE"
    NEW_SALT_FORM = "NEW_SALT_FORM"
    NEW_LABELLED_FORM = "NEW_LABELLED_FORM"
    REJECTED = "REJECTED"


class FormType(StrEnum):
    BASE = "BASE"
    SALT = "SALT"
    LABELLED = "LABELLED"


class CounterionCode(StrEnum):
    TFA = "TFA"
    ACETATE = "ACETATE"
    FORMATE = "FORMATE"
    CHLORIDE = "CHLORIDE"
    SODIUM = "SODIUM"


class MetalElement(StrEnum):
    Lu = "Lu"
    Ac = "Ac"


class RejectionReasonCode(StrEnum):
    INVALID_STRUCTURE = "INVALID_STRUCTURE"
    UNKNOWN_FRAGMENT = "UNKNOWN_FRAGMENT"
    UNSUPPORTED_METAL = "UNSUPPORTED_METAL"
    UNSUPPORTED_REPRESENTATION = "UNSUPPORTED_REPRESENTATION"


class StereocentreLabel(StrEnum):
    R = "R"
    S = "S"
    UNDEFINED = "UNDEFINED"


class DoubleBondLabel(StrEnum):
    E = "E"
    Z = "Z"
    UNDEFINED = "UNDEFINED"


class CompoundSort(StrEnum):
    REGISTRATION_ID = "registration_id"
    REGISTRATION_ID_DESC = "-registration_id"
    MOLECULAR_WEIGHT = "molecular_weight"
    MOLECULAR_WEIGHT_DESC = "-molecular_weight"
