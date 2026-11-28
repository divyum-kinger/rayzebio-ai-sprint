"""Envelope models, used to document responses in the OpenAPI spec (Swagger UI).

Responses are built by app.api.envelope; these models describe the same shape.
"""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Meta(BaseModel):
    request_id: str
    model_version: str
    latency_ms: float


class ErrorDetail(BaseModel):
    code: str
    message: str


class Envelope(BaseModel, Generic[T]):
    success: bool
    data: T | None
    error: ErrorDetail | None
    meta: Meta


class ErrorEnvelope(BaseModel):
    success: bool = False
    data: None = None
    error: ErrorDetail
    meta: Meta
