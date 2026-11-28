"""The evaluation script: metric arithmetic and an end-to-end run on the fixture structures."""

from app.config import Settings
from scripts.evaluate import Outcome, Report, evaluate
from tests.test_register import ACETATE, ACETATE_REDRAWN, INVALID, LU177_A, TFA


def outcome(group: str, expected: str, got: str, reason: str = "r", repeat: bool | None = True) -> Outcome:
    case = {"id": "x", "group": group, "smiles": "C", "expected_decision": expected}
    return Outcome(case, got, "RZ-000001" if got != "REJECTED" else None, reason, repeat)


def test_duplicate_precision_and_recall() -> None:
    report = Report(
        [
            outcome("duplicate", "DUPLICATE", "DUPLICATE"),  # TP
            outcome("duplicate", "DUPLICATE", "NEW_PARENT"),  # FN
            outcome("near-miss", "NEW_PARENT", "DUPLICATE"),  # FP
            outcome("duplicate", "DUPLICATE", "DUPLICATE"),  # TP
        ]
    )
    m = report.metrics()
    assert (m["duplicate_tp"], m["duplicate_fp"], m["duplicate_fn"]) == (2, 1, 1)
    assert m["duplicate_precision"] == 2 / 3 and m["duplicate_recall"] == 2 / 3


def test_wrongly_merged_stereoisomer_is_counted() -> None:
    report = Report([outcome("stereo", "NEW_PARENT", "DUPLICATE"), outcome("stereo", "NEW_PARENT", "NEW_PARENT")])
    assert report.metrics()["stereo_wrongly_merged"] == 1
    assert "**NO**" in report.to_markdown("test-engine")


def test_invalid_needs_a_reason_and_idempotency_is_checked() -> None:
    report = Report([outcome("invalid", "REJECTED", "REJECTED", reason="", repeat=None), outcome("new", "NEW_PARENT", "NEW_PARENT", repeat=False)])
    m = report.metrics()
    assert m["invalid_rejected_with_reason"] == 0
    assert (m["idempotency_checked"], m["idempotency_failures"]) == (1, 1)


def test_end_to_end_on_fixture_structures(settings: Settings) -> None:
    cases = [
        {"id": "a", "group": "new", "smiles": ACETATE, "expected_decision": "NEW_PARENT"},
        {"id": "b", "group": "duplicate", "smiles": ACETATE_REDRAWN, "expected_decision": "DUPLICATE"},
        {"id": "c", "group": "salt", "smiles": TFA, "expected_decision": "NEW_SALT_FORM"},
        {"id": "d", "group": "isotope", "smiles": LU177_A, "expected_decision": "NEW_LABELLED_FORM"},
        {"id": "e", "group": "invalid", "smiles": INVALID, "expected_decision": "REJECTED"},
    ]
    report, version = evaluate(cases, [], settings)

    assert version
    assert all(o.correct for o in report.outcomes)
    assert report.metrics()["idempotency_failures"] == 0
