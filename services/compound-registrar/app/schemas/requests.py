"""Request bodies and query parameters."""

from typing import Annotated

from pydantic import Field

from app.schemas.common import CompoundSort, ContractModel, CounterionCode, FormType, MetalElement, NonEmptyStr, Smiles


class ValidateRequest(ContractModel):
    smiles: Smiles


class OverrideRequest(ContractModel):
    """Admin override of a duplicate decision (REGISTRAR_ADMIN only; reason mandatory)."""

    reason: NonEmptyStr


class RegisterRequest(ContractModel):
    smiles: Smiles
    override: OverrideRequest | None = None


class SimilaritySearchRequest(ContractModel):
    smiles: Smiles
    # strict=True: "5" or 5.0 is a mistyped field (422), not silently turned into 5.
    top_k: Annotated[int, Field(strict=True, ge=1, le=100)] = 10


class ListCompoundsQuery(ContractModel):
    """Query parameters of GET /compounds. Not strict: query values always arrive as text."""

    page: Annotated[int, Field(ge=1)] = 1
    page_size: Annotated[int, Field(ge=1, le=100)] = 20
    sort: CompoundSort = CompoundSort.REGISTRATION_ID
    form_type: FormType | None = None
    metal_element: MetalElement | None = None
    counterion: CounterionCode | None = None
