"""Exception classes and handlers that turn every error into an envelope."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.envelope import ErrorCode, error_response


class ApiError(Exception):
    """Raise this from any layer to return a specific API error.

    Example: raise ApiError(404, ErrorCode.NOT_FOUND, "Document not found.")
    """

    def __init__(
        self, status_code: int, code: ErrorCode, message: str, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.headers = headers


_STATUS_TO_CODE = {
    401: ErrorCode.UNAUTHORIZED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
}


def _describe_validation_errors(exc: RequestValidationError) -> str:
    """Readable summary such as "question: Field required".

    Deliberately leaves out the submitted values, so a question or a document never
    ends up in an error message or a log line.
    """
    parts = []
    for err in exc.errors()[:5]:
        location = ".".join(str(p) for p in err.get("loc", ()) if p not in ("body", "query", "path"))
        parts.append(f"{location or 'request'}: {err.get('msg', 'invalid value')}")
    return "Request is invalid: " + "; ".join(parts)


async def _handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
    return error_response(request, exc.status_code, exc.code, exc.message, headers=exc.headers)


async def _handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    return error_response(request, 422, ErrorCode.VALIDATION_ERROR, _describe_validation_errors(exc))


async def _handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Errors raised by FastAPI itself, e.g. unknown route (404) or wrong method (405)."""
    code = _STATUS_TO_CODE.get(exc.status_code)
    if code is None:
        # The contract has no code for e.g. 405, so it is reported as a validation error.
        code = ErrorCode.VALIDATION_ERROR if exc.status_code < 500 else ErrorCode.INTERNAL_ERROR
    message = exc.detail if isinstance(exc.detail, str) else "Request failed."
    return error_response(request, exc.status_code, code, message, headers=getattr(exc, "headers", None))


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _handle_api_error)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _handle_validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)  # type: ignore[arg-type]
    # Unexpected exceptions (500) are caught in the request middleware, so the
    # response still gets the request ID header and an access log line.
