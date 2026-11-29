"""Request and response models.

They mirror the definitions in contracts/onerayze.schema.json ($defs), field for field.
Extra fields are rejected (the contract says unevaluatedProperties: false), and
`tests/test_contract.py` checks every response against the contract schema itself.
"""

from datetime import date
from enum import StrEnum
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints, field_validator

# --- patterns copied from the contract ---------------------------------------------------
DOC_ID_PATTERN = r"^[A-Z][A-Z0-9]*(-[A-Z0-9]+)+$"  # SOP-MFG-014, POL-HR-001
# Our rule, stricter than the contract: one canonical spelling, at most 6 digits per part.
# "3.0" and "03.0" must not be two different versions, and a 5000-digit "version" must not
# be able to break sorting for everyone. All 48 corpus versions (1.0 to 4.0) fit.
VERSION_PATTERN = r"^(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})$"  # "3.0"
SECTION_PATTERN = r"^[0-9]+(\.[0-9]+)*$"  # "4" or "4.2"
DATE_PATTERN = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"  # 2026-07-01
CONTENT_PATTERN = r"(^|\n)#{2,3} [0-9]+(\.[0-9]+)*\.? "  # at least one numbered heading
# Our rule, stricter than the contract. A title or owner is written into the front matter of
# the indexed file, so it must never be able to add a line there. Python's splitlines() (used
# by the search code) splits on more than CR and LF: also \v \f \x1c-\x1e \x85 and U+2028/9.
# So: no control character (\p{Cc}), no line separator (\p{Zl}) or paragraph separator (\p{Zp}),
# and at least one visible character.
_PLAIN = r"[^\p{Cc}\p{Zl}\p{Zp}]"
ONE_LINE_PATTERN = rf"^{_PLAIN}*[^\p{{Cc}}\p{{Zl}}\p{{Zp}}\s]{_PLAIN}*$"
MAX_DOC_ID_LENGTH = 64

# The contract requires exactly this text for NOT_FOUND.
NOT_FOUND_ANSWER = "Not found in documents you can access."

DocId = Annotated[str, StringConstraints(pattern=DOC_ID_PATTERN, max_length=MAX_DOC_ID_LENGTH)]
DocVersion = Annotated[str, StringConstraints(pattern=VERSION_PATTERN)]
SectionNumber = Annotated[str, StringConstraints(pattern=SECTION_PATTERN)]
IsoDate = Annotated[str, StringConstraints(pattern=DATE_PATTERN)]
OneLine = Annotated[str, StringConstraints(min_length=1, pattern=ONE_LINE_PATTERN)]


class Status(StrEnum):
    EFFECTIVE = "EFFECTIVE"
    SUPERSEDED = "SUPERSEDED"
    DRAFT = "DRAFT"


class IngestStatus(StrEnum):
    """What QA may set on ingest. SUPERSEDED is only ever set by the service."""

    EFFECTIVE = "EFFECTIVE"
    DRAFT = "DRAFT"


class Classification(StrEnum):
    GENERAL = "GENERAL"
    GMP_RESTRICTED = "GMP_RESTRICTED"
    CLINICAL_CONFIDENTIAL = "CLINICAL_CONFIDENTIAL"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _check_real_date(value: str) -> str:
    """The pattern allows 2026-13-45; this rejects it."""
    date.fromisoformat(value)
    return value


# --- documents ---------------------------------------------------------------------------
class Document(_Strict):
    """Metadata of one document version. Never the text (the text only appears in citations)."""

    doc_id: DocId
    title: Annotated[str, StringConstraints(min_length=1)]
    version: DocVersion
    status: Status
    effective_date: IsoDate
    classification: Classification
    owner_department: Annotated[str, StringConstraints(min_length=1)]

    _date_ok = field_validator("effective_date")(_check_real_date)


class DocumentsPage(_Strict):
    items: list[Document] = Field(max_length=100)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class DocumentVersions(_Strict):
    doc_id: DocId
    versions: list[Document] = Field(min_length=1)


class IngestRequest(_Strict):
    """Body of POST /documents (QA only)."""

    doc_id: DocId
    title: OneLine
    version: DocVersion
    status: IngestStatus
    effective_date: IsoDate
    classification: Classification
    owner_department: OneLine
    content: str = Field(min_length=1, pattern=CONTENT_PATTERN)
    reason: str = Field(min_length=1, max_length=500, pattern=r"\S")

    _date_ok = field_validator("effective_date")(_check_real_date)


class IngestResult(_Strict):
    document: Document
    superseded: Document | None
    audit_id: str = Field(min_length=1)


# --- /ask --------------------------------------------------------------------------------
class AskRequest(_Strict):
    question: str = Field(min_length=1, max_length=1000, pattern=r"\S")
    # StrictBool: the contract says boolean, so the text "yes" or the number 1 is a 422.
    include_history: StrictBool = False


class Citation(_Strict):
    doc_id: DocId
    version: DocVersion
    section: SectionNumber
    display: str = Field(pattern=r"^\S+ v\S+ §\S+$")  # "SOP-MFG-014 v3.0 §4.2"
    section_title: str = Field(min_length=1)
    status: Status
    text: str = Field(min_length=1)
    score: float = Field(ge=0)


class AskResult(_Strict):
    status: Literal["ANSWERED", "NOT_FOUND"]
    answer: str = Field(min_length=1)
    citations: list[Citation]
    conflict: bool
    mode: Literal["BASELINE", "LLM"]


# --- envelope models, used only to document responses in Swagger UI ---------------------
T = TypeVar("T")


class Meta(_Strict):
    request_id: str
    model_version: str
    latency_ms: float


class ErrorDetail(_Strict):
    code: str
    message: str


class Envelope(BaseModel, Generic[T]):
    """The shared envelope: {success, data, error, meta}."""

    success: bool
    data: T | None
    error: ErrorDetail | None
    meta: Meta


ErrorEnvelope = Envelope[None]
