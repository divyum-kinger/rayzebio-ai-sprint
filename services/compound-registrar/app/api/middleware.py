"""Request middleware: request ID, timing, access log and last-resort error handling.

Middleware wraps every request: code before `call_next` runs first, then the
endpoint runs, then code after `call_next` runs on the way out.
"""

import logging
import re
import time
import uuid

from fastapi import FastAPI, Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.api.envelope import ErrorCode, error_response
from app.logging_setup import request_id_var

REQUEST_ID_HEADER = "X-Request-ID"
# Accept caller-supplied IDs only if they are short and contain safe characters,
# so nobody can inject fake lines or huge strings into our logs.
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._:-]{1,128}")

logger = logging.getLogger("compound_registrar")
access_logger = logging.getLogger("compound_registrar.access")


def resolve_request_id(raw: str | None) -> str:
    """Use the caller's X-Request-ID if it is safe, otherwise generate a UUID."""
    if raw and _SAFE_REQUEST_ID.fullmatch(raw):
        return raw
    return str(uuid.uuid4())


def register_request_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_context(request: Request, call_next: RequestResponseEndpoint) -> Response:
        request.state.start_time = time.perf_counter()
        request_id = resolve_request_id(request.headers.get(REQUEST_ID_HEADER))
        request.state.request_id = request_id
        token = request_id_var.set(request_id)
        try:
            try:
                response = await call_next(request)
            except Exception:
                # Full stack trace goes to the server log; the client gets a plain message.
                logger.exception("Unhandled error while processing request")
                response = error_response(request, 500, ErrorCode.INTERNAL_ERROR, "An unexpected error occurred.")

            response.headers[REQUEST_ID_HEADER] = request_id
            latency_ms = (time.perf_counter() - request.state.start_time) * 1000
            principal = getattr(request.state, "principal", None)  # set by get_principal
            # Only metadata: no body, no query string, no headers (Authorization!), no token.
            access_logger.info(
                "request completed",
                extra={
                    "fields": {
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": response.status_code,
                        "latency_ms": round(latency_ms, 2),
                        "role": principal.role.value if principal and principal.role else None,
                    }
                },
            )
            return response
        finally:
            request_id_var.reset(token)
