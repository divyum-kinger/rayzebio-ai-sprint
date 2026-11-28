"""Chemistry-engine interface: the agreement between the API and Ansh's engine.

Rules for every engine implementation:

1. Pure functions of the input. The engine never reads or writes the database,
   never issues IDs and never decides anything that needs registry state.
   (Registry-aware decisions and similarity search are added to this interface
   separately; see docs/compound-registrar/chemistry-engine-interface.md.)
2. A chemically invalid structure is a normal result (valid=False with errors),
   never an exception. An exception means a bug and becomes HTTP 500.
3. The engine never logs submitted structures.
4. `version` identifies the engine build, e.g. "rdkit-2025.09.2". It is shown
   in every response as part of meta.model_version.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol, Self

from pydantic import BaseModel, ConfigDict, model_validator

from app.schemas.common import FormType, NonEmptyStr, Smiles
from app.schemas.compound import FormComponents, ParentStructure
from app.schemas.results import ValidationIssue, ValidationResult


class ChemistryAnalysis(BaseModel):
    """Everything the engine can say about one submitted structure, without the registry.

    valid=True  -> parent, form_components, form_type and stereo_key are set, errors is empty.
    valid=False -> those four are None and errors has at least one issue.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    submitted_smiles: Smiles
    valid: bool
    parent: ParentStructure | None = None
    form_components: FormComponents | None = None
    form_type: FormType | None = None
    # Parent key with stereochemistry removed. Two parents with the same stereo_key
    # but different canonical_smiles are stereo relatives (never merged).
    stereo_key: NonEmptyStr | None = None
    warnings: list[NonEmptyStr] = []
    errors: list[ValidationIssue] = []

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        resolved = (self.parent, self.form_components, self.form_type, self.stereo_key)
        if self.valid and (any(v is None for v in resolved) or self.errors):
            raise ValueError("valid analysis needs parent, form_components, form_type, stereo_key and no errors")
        if not self.valid and (any(v is not None for v in resolved) or not self.errors):
            raise ValueError("invalid analysis needs no parent/components/form_type/stereo_key and at least one error")
        return self

    def to_validation_result(self) -> ValidationResult:
        """The data payload of POST /validate."""
        return ValidationResult(
            valid=self.valid,
            submitted_smiles=self.submitted_smiles,
            parent=self.parent,
            form_components=self.form_components,
            warnings=self.warnings,
            errors=self.errors,
        )


class ChemistryEngine(Protocol):
    """What the API needs from a chemistry engine."""

    version: str

    def analyse(self, smiles: str) -> ChemistryAnalysis:
        """Parse, sanitise and standardise one submitted structure."""
        ...


@dataclass(frozen=True)
class Neighbour:
    registration_id: str
    canonical_smiles: str
    tanimoto: float  # 0..1


class SimilarityIndex(Protocol):
    """In-memory fingerprint index of registered parents (brief: fingerprints + Tanimoto).

    The API owns the data: it fills the index from the database at startup and adds
    each new parent after its registration is committed. The index owns the chemistry
    (fingerprint type, Tanimoto). Implementations must be safe to call from several
    request threads at once.
    """

    version: str

    def rebuild(self, entries: Iterable[tuple[str, str]]) -> None:
        """Replace the contents with (registration_id, canonical_smiles) pairs."""
        ...

    def add(self, registration_id: str, canonical_smiles: str) -> None: ...

    def search(self, canonical_smiles: str, top_k: int) -> list[Neighbour]:
        """Up to top_k most similar parents, highest Tanimoto first, ties by registration_id."""
        ...

    def __len__(self) -> int: ...
