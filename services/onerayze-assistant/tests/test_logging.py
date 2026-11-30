import json
import logging
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.logging_setup import JsonFormatter, request_id_var, setup_logging
from tests.helpers import BASE, auth, make_token

APP_DIR = Path(__file__).resolve().parents[1] / "app"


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


def test_access_log_has_request_id_and_no_question_or_token(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    token = make_token(["MANUFACTURING"])

    client.post(
        f"{BASE}/ask",
        json={"question": "SECRET-QUESTION-TEXT about gowning"},
        headers={"X-Request-ID": "req-log-2", "Authorization": f"Bearer {token}"},
    )

    access = [r for r in caplog.records if r.name == "onerayze.access"]
    assert len(access) == 1
    entry = json.loads(JsonFormatter().format(access[0]))
    assert entry["request_id"] == "req-log-2"
    assert entry["status_code"] == 200
    assert entry["method"] == "POST"

    everything_logged = "\n".join(JsonFormatter().format(r) for r in caplog.records if r.name.startswith("onerayze"))
    assert "SECRET-QUESTION-TEXT" not in everything_logged
    assert token not in everything_logged


def test_logs_hold_no_document_text_and_no_caller_identity(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    client.post(f"{BASE}/ask", json={"question": "What is the gowning order?"}, headers=auth("MANUFACTURING", sub="jane.doe@example.com"))
    client.get(f"{BASE}/documents", headers=auth("QA", sub="jane.doe@example.com"))

    everything_logged = "\n".join(JsonFormatter().format(r) for r in caplog.records if r.name.startswith("onerayze"))
    assert "jane.doe@example.com" not in everything_logged  # no personal identifiers in logs
    assert "Gown in this fixed order" not in everything_logged  # no document contents in logs


def test_the_access_log_never_holds_the_query_string(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    client.get(f"{BASE}/documents?owner_department=SECRET-DEPARTMENT-NAME", headers=auth("QA"))

    access = [r for r in caplog.records if r.name == "onerayze.access"]
    assert len(access) == 1
    logged = JsonFormatter().format(access[0])
    assert "SECRET-DEPARTMENT-NAME" not in logged
    assert json.loads(logged)["path"] == f"{BASE}/documents"  # the path only


def test_every_application_log_line_carries_the_request_id(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    client.get(f"{BASE}/health", headers={"X-Request-ID": "req-log-4"})
    client.get(f"{BASE}/documents", headers={"X-Request-ID": "req-log-5"})  # a 401

    ours = [r for r in caplog.records if r.name.startswith("onerayze")]
    assert len(ours) == 2
    assert [json.loads(JsonFormatter().format(r))["request_id"] for r in ours] == ["req-log-4", "req-log-5"]


def test_unhandled_error_is_logged_with_stack_trace(
    test_routes_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    test_routes_client.get("/_test/boom", headers={"X-Request-ID": "req-log-3"})

    errors = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(errors) == 1
    entry = json.loads(JsonFormatter().format(errors[0]))
    assert entry["request_id"] == "req-log-3"
    assert "RuntimeError" in entry["exception"]  # stack trace kept in the server log only


def test_the_service_code_never_calls_print() -> None:
    # Brief: "Structured JSON logs. No print()." The helper scripts count too.
    service_dir = APP_DIR.parent
    offenders = []
    for path in sorted([*APP_DIR.rglob("*.py"), *(service_dir / "scripts").rglob("*.py")]):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if re.search(r"(^|[^\w.])print\(", line.split("#")[0]):
                offenders.append(f"{path.relative_to(service_dir)}:{number}")
    assert offenders == []
