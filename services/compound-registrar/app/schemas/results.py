"""The `data` payloads returned by each endpoint."""

import math
from typing import Annotated, ClassVar, Self

from pydantic import Field, model_validator

from app.schemas.common import (
    ContractModel,
    Decision,
    FormId,
    NonEmptyStr,
    RegistrationId,
    RejectionReasonCode,
    Smiles,
)
from app.schemas.compound import Compound, FormComponents, ParentStructure
from app.schemas.requests import OverrideRequest

_NEEDS_FRAGMENTS = {RejectionReasonCode.UNKNOWN_FRAGMENT, RejectionReasonCode.UNSUPPORTED_METAL}


# ----- POST /validate --------------------------------------------------------------


class ValidationIssue(ContractModel):
    code: RejectionReasonCode
    message: NonEmptyStr
    offending_fragments: list[Smiles]

    @model_validator(mode="after")
    def _fragments_named(self) -> Self:
        if self.code in _NEEDS_FRAGMENTS and not self.offending_fragments:
            raise ValueError(f"{self.code} must name at least one offending fragment")
        return self


class ValidationResult(ContractModel):
    """valid:false is still a successful response (HTTP 200), not an API error."""

    valid: bool
    submitted_smiles: Smiles
    parent: ParentStructure | None
    form_components: FormComponents | None
    warnings: list[NonEmptyStr]
    errors: list[ValidationIssue]

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.valid and (self.parent is None or self.form_components is None or self.errors):
            raise ValueError("valid:true needs parent and form_components and no errors")
        if not self.valid and (self.parent is not None or self.form_components is not None or not self.errors):
            raise ValueError("valid:false needs null parent/form_components and at least one error")
        return self


# ----- POST /register ----------------------------------------------------------------


class RegistrationResult(ContractModel):
    OMIT_IF_NONE: ClassVar[frozenset[str]] = frozenset({"override"})

    decision: Decision
    submitted_smiles: Smiles
    registration_id: RegistrationId | None
    form_id: FormId | None
    reason: NonEmptyStr
    reason_code: RejectionReasonCode | None
    offending_fragments: list[Smiles]
    warnings: list[NonEmptyStr]
    compound: Compound | None
    override: OverrideRequest | None = None  # echoed only when an override was applied

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.decision == Decision.REJECTED:
            if self.registration_id or self.form_id or self.compound is not None:
                raise ValueError("REJECTED issues no registration_id, form_id or compound")
            if self.reason_code is None:
                raise ValueError("REJECTED needs a reason_code")
            if self.reason_code in _NEEDS_FRAGMENTS and not self.offending_fragments:
                raise ValueError(f"{self.reason_code} must name at least one offending fragment")
            return self

        if self.registration_id is None or self.form_id is None or self.compound is None:
            raise ValueError(f"{self.decision} needs registration_id, form_id and compound")
        if self.reason_code is not None or self.offending_fragments:
            raise ValueError(f"{self.decision} has no reason_code or offending_fragments")
        # Service rule from the contract: the IDs point at a form inside the returned compound.
        if self.compound.registration_id != self.registration_id:
            raise ValueError("registration_id does not match compound.registration_id")
        if self.compound.find_form(self.form_id) is None:
            raise ValueError("form_id is not one of the compound's forms")
        return self


# ----- POST /search/similarity -------------------------------------------------------


class SimilarityHit(ContractModel):
    rank: Annotated[int, Field(ge=1)]
    registration_id: RegistrationId
    canonical_smiles: Smiles
    tanimoto: Annotated[float, Field(ge=0, le=1)]


class SimilarityResult(ContractModel):
    hits: Annotated[list[SimilarityHit], Field(max_length=100)]


# ----- GET /compounds ----------------------------------------------------------------


class CompoundPage(ContractModel):
    items: Annotated[list[Compound], Field(max_length=100)]
    page: Annotated[int, Field(ge=1)]
    page_size: Annotated[int, Field(ge=1, le=100)]
    total_items: Annotated[int, Field(ge=0)]
    total_pages: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if len(self.items) > self.page_size:
            raise ValueError("more items than page_size")
        if self.total_pages != math.ceil(self.total_items / self.page_size):
            raise ValueError("total_pages must equal ceil(total_items / page_size)")
        return self
