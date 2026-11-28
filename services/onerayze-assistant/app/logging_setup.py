"""Structured JSON logging.

Every log line is one JSON object. The current request ID is attached to every
record automatically, so any log written while handling a request can be
traced back to it.

Rule: never log request bodies, questions, document text, tokens or headers.
"""

import contextvars
import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

# Holds the request ID of the request currently being handled (None outside a request).
# A ContextVar is like a global variable, but each request gets its own value.
request_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar("request_id", default=None)

_original_record_factory = logging.getLogRecordFactory()


def _record_factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
    """Create log records with the current request ID attached."""
    record = _original_record_factory(*args, **kwargs)
    record.request_id = request_id_var.get()
    return record


class JsonFormatter(logging.Formatter):
    """Format a log record as a single JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", None),
        }
        # Extra structured fields: logger.info("...", extra={"fields": {...}})
        fields = getattr(record, "fields", None)
        if isinstance(fields, dict):
            for key, value in fields.items():
                entry.setdefault(key, value)  # never overwrite the core keys above
        if record.exc_info:
            # Stack traces go to the server log only, never to API responses.
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def setup_logging(level: str = "INFO") -> None:
    """Send all logs (ours and uvicorn's) to stdout as JSON. Safe to call more than once."""
    logging.setLogRecordFactory(_record_factory)

    root = logging.getLogger()
    # Remove only the handler we installed before, so test tools (pytest caplog) keep theirs.
    root.handlers = [h for h in root.handlers if not getattr(h, "_onerayze_handler", False)]
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    handler._onerayze_handler = True  # type: ignore[attr-defined]
    root.addHandler(handler)
    root.setLevel(level.upper())

    # Route uvicorn's own logs through our JSON handler.
    for name in ("uvicorn", "uvicorn.error"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers = []
        uvicorn_logger.propagate = True
    # Our middleware writes its own access log with the request ID, so turn off uvicorn's plain-text one.
    logging.getLogger("uvicorn.access").disabled = True
