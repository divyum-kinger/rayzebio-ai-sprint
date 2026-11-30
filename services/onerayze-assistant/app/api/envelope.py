"""The shared response envelope: {success, data, error, meta}.

Every endpoint and every error handler builds its response through these two
functions, so the shape is defined in exactly one place.
"""

import time
from enum import StrEnum
from typing import Any

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


class ErrorCode(StrEnum):
    """Codes for success:false responses (contract: contracts/onerayze.schema.json #/$defs/ErrorCode)."""

    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    CONFLICT = "CONFLICT"
    INTERNAL_ERROR = "INTERNAL_ERROR"


def build_meta(request: Request) -> dict[str, Any]:
    """meta block: request ID, model version and time spent so far."""
    start = getattr(request.state, "start_time", None)
    latency_ms = 0.0 if start is None else (time.perf_counter() - start) * 1000
    settings = request.app.state.settings
    # /ask records the mode its answer really used ("BASELINE" or "LLM"), so a fallback to the
    # baseline, or a "not found" that never called the LLM, is reported as "+baseline".
    # Everything else reports the configured version.
    answer_mode = getattr(request.state, "answer_mode", None)
    model_version = settings.model_version if answer_mode is None else settings.version_for_mode(answer_mode)
    return {
        "request_id": getattr(request.state, "request_id", None) or "unknown",
        "model_version": model_version,
        "latency_ms": round(latency_ms, 2),
    }


def success_response(request: Request, data: Any, status_code: int = 200) -> JSONResponse:
    """success:true, data filled, error null."""
    body = {"success": True, "data": jsonable_encoder(data), "error": None, "meta": build_meta(request)}
    return JSONResponse(body, status_code=status_code)


def error_response(
    request: Request,
    status_code: int,
    code: ErrorCode,
    message: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """success:false, data null, error {code, message}. The message must never be a stack trace."""
    body = {
        "success": False,
        "data": None,
        "error": {"code": code.value, "message": message},
        "meta": build_meta(request),
    }
    return JSONResponse(body, status_code=status_code, headers=headers)
