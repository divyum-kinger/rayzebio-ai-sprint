import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.logging_setup import JsonFormatter, request_id_var, setup_logging


def test_formatter_outputs_one_json_object_with_request_id() -> None:
    setup_logging()
    token = request_id_var.set("req-log-1")
    try:
        record = logging.getLogger("test").makeRecord(
            "test", logging.INFO, __file__, 1, "hello", None, None, extra={"fields": {"status_code": 200}}
        )
    finally:
        request_id_var.reset(token)

    entry = json.loads(JsonFormatter().format(record))

    assert entry["message"] == "hello"
    assert entry["level"] == "INFO"
    assert entry["request_id"] == "req-log-1"
    assert entry["status_code"] == 200
    assert "timestamp" in entry


def test_access_log_has_request_id_and_no_submitted_structure(
    test_routes_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    test_routes_client.post(
        "/_test/echo",
        json={"smiles": "SECRET-STRUCTURE"},
        headers={"X-Request-ID": "req-log-2", "Authorization": "Bearer SECRET-TOKEN"},
    )

    access = [r for r in caplog.records if r.name == "compound_registrar.access"]
    assert len(access) == 1
    entry = json.loads(JsonFormatter().format(access[0]))
    assert entry["request_id"] == "req-log-2"
    assert entry["status_code"] == 200
    assert entry["method"] == "POST"

    everything_logged = "\n".join(JsonFormatter().format(r) for r in caplog.records)
    assert "SECRET-STRUCTURE" not in everything_logged
    assert "SECRET-TOKEN" not in everything_logged


def test_unhandled_error_is_logged_with_stack_trace(
    test_routes_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    test_routes_client.get("/_test/boom", headers={"X-Request-ID": "req-log-3"})

    errors = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(errors) == 1
    entry = json.loads(JsonFormatter().format(errors[0]))
    assert entry["request_id"] == "req-log-3"
    assert "RuntimeError" in entry["exception"]  # stack trace kept in the server log only
