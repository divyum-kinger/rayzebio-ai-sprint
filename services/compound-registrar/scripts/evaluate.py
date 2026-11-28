"""Evaluate the registration decisions on a labelled submission set (brief: acceptance criteria).

Works with whichever chemistry engine the service is configured with (mock or RDKit).
Runs in-process against a throwaway database, so it never touches the real registry.

Input: a JSONL file, one case per line, applied IN ORDER (registry state matters):
    {"id": "c001", "group": "duplicate", "smiles": "...", "expected_decision": "DUPLICATE"}
  group is free text; "stereo" marks stereoisomer cases (expected NEW_PARENT).
Optional --registry: a text file with one reference SMILES per line, registered first.

    python -m scripts.evaluate --cases data/compound-registrar/labelled.jsonl \
        --registry data/compound-registrar/reference.smi \
        --out docs/compound-registrar/evaluation-report.md
"""

import argparse
import os
import tempfile

# app.main builds an app at import time, so set these first. Only fill them in when
# unset; the throwaway secret is never used to serve real requests.
os.environ.setdefault("REGISTRAR_JWT_SECRET", "script-only-secret-" + "x" * 48)
os.environ.setdefault("REGISTRAR_DATABASE_URL", "sqlite:///" + os.path.join(tempfile.mkdtemp(), "import-time.db"))
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from app.auth.rbac import Principal, Role
from app.config import Settings, get_settings
from app.main import create_app

# Decisions that put a submission under an already-registered parent.
MERGE_DECISIONS = {"DUPLICATE", "NEW_SALT_FORM", "NEW_LABELLED_FORM"}


@dataclass
class Outcome:
    case: dict
    decision: str
    registration_id: str | None
    reason: str
    repeat_same: bool | None = None  # None = not accepted, so no ID to compare

    @property
    def correct(self) -> bool:
        return self.decision == self.case["expected_decision"]


@dataclass
class Report:
    outcomes: list[Outcome] = field(default_factory=list)

    def metrics(self) -> dict[str, float | int | None]:
        o = self.outcomes
        tp = sum(1 for x in o if x.decision == "DUPLICATE" and x.case["expected_decision"] == "DUPLICATE")
        fp = sum(1 for x in o if x.decision == "DUPLICATE" and x.case["expected_decision"] != "DUPLICATE")
        fn = sum(1 for x in o if x.decision != "DUPLICATE" and x.case["expected_decision"] == "DUPLICATE")
        invalid = [x for x in o if x.case["expected_decision"] == "REJECTED"]
        stereo = [x for x in o if x.case.get("group") == "stereo" and x.case["expected_decision"] == "NEW_PARENT"]
        repeats = [x for x in o if x.repeat_same is not None]
        return {
            "cases": len(o),
            "accuracy": sum(x.correct for x in o) / len(o) if o else None,
            "duplicate_tp": tp,
            "duplicate_fp": fp,
            "duplicate_fn": fn,
            "duplicate_precision": tp / (tp + fp) if tp + fp else None,
            "duplicate_recall": tp / (tp + fn) if tp + fn else None,
            "stereo_cases": len(stereo),
            "stereo_wrongly_merged": sum(1 for x in stereo if x.decision in MERGE_DECISIONS),
            "invalid_cases": len(invalid),
            "invalid_rejected_with_reason": sum(1 for x in invalid if x.decision == "REJECTED" and x.reason),
            "idempotency_checked": len(repeats),
            "idempotency_failures": sum(1 for x in repeats if not x.repeat_same),
        }

    def to_markdown(self, engine_version: str, max_failures: int = 25) -> str:
        m = self.metrics()

        def fmt(v: float | None) -> str:
            return "n/a" if v is None else f"{v:.3f}"

        checks = [
            ("Duplicate precision", fmt(m["duplicate_precision"]), ">= 0.95", (m["duplicate_precision"] or 0) >= 0.95),
            ("Duplicate recall", fmt(m["duplicate_recall"]), ">= 0.90", (m["duplicate_recall"] or 0) >= 0.90),
            (
                "Stereoisomers wrongly merged",
                f"{m['stereo_wrongly_merged']} of {m['stereo_cases']}",
                "0",
                m["stereo_wrongly_merged"] == 0,
            ),
            (
                "Invalid rejected with reason",
                f"{m['invalid_rejected_with_reason']} of {m['invalid_cases']}",
                "100%",
                m["invalid_rejected_with_reason"] == m["invalid_cases"],
            ),
            (
                "Same submission twice, same ID",
                f"{m['idempotency_checked'] - m['idempotency_failures']} of {m['idempotency_checked']}",
                "all",
                m["idempotency_failures"] == 0,
            ),
        ]
        lines = [
            "# Compound Registrar: evaluation report (generated)",
            "",
            f"Engine: `{engine_version}`. Cases: {m['cases']}. Overall decision accuracy: {fmt(m['accuracy'])}.",
            f"Duplicate TP/FP/FN: {m['duplicate_tp']}/{m['duplicate_fp']}/{m['duplicate_fn']}.",
            "",
            "| Measure | Result | Target | Met |",
            "|---|---|---|---|",
            *[f"| {n} | {r} | {t} | {'yes' if ok else '**NO**'} |" for n, r, t, ok in checks],
            "",
            "## Decisions by group",
            "",
            "| Group | Cases | Correct |",
            "|---|---:|---:|",
        ]
        by_group: dict[str, list[Outcome]] = {}
        for x in self.outcomes:
            by_group.setdefault(x.case.get("group", "-"), []).append(x)
        for g, xs in sorted(by_group.items()):
            lines.append(f"| {g} | {len(xs)} | {sum(x.correct for x in xs)} |")

        wrong = [x for x in self.outcomes if not x.correct]
        lines += ["", f"## Failures ({len(wrong)}; first {min(len(wrong), max_failures)} shown)", ""]
        if wrong:
            lines += ["| Case | Group | Expected | Got | Reason |", "|---|---|---|---|---|"]
            for x in wrong[:max_failures]:
                reason = x.reason.replace("|", "/")[:140]
                lines.append(
                    f"| {x.case['id']} | {x.case.get('group', '-')} | {x.case['expected_decision']} | {x.decision} | {reason} |"
                )
        else:
            lines.append("None.")
        confusion = Counter((x.case["expected_decision"], x.decision) for x in wrong)
        if confusion:
            lines += ["", "## Confusion (expected -> got)", ""]
            lines += [f"- {e} -> {g}: {n}" for (e, g), n in confusion.most_common()]
        return "\n".join(lines) + "\n"


def evaluate(cases: list[dict], registry: list[str], settings: Settings) -> tuple[Report, str]:
    with tempfile.TemporaryDirectory() as tmp:
        settings = settings.model_copy(update={"database_url": f"sqlite:///{Path(tmp) / 'eval.db'}"})
        app = create_app(settings=settings)
        service = app.state.registration_service
        actor = Principal(subject="evaluation-script", role=Role.CHEMIST)
        for i, smiles in enumerate(registry):
            service.register(smiles, actor, f"seed-{i}")
        report = Report()
        for case in cases:
            first = service.register(case["smiles"], actor, f"eval-{case['id']}")
            outcome = Outcome(case, first.decision.value, first.registration_id, first.reason)
            if first.registration_id is not None:
                again = service.register(case["smiles"], actor, f"eval-{case['id']}-again")
                outcome.repeat_same = (again.registration_id, again.form_id) == (first.registration_id, first.form_id)
            report.outcomes.append(outcome)
        version = app.state.engine.version
        app.state.db_engine.dispose()  # release the file so the temp folder can be removed on Windows
        return report, version


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate registration decisions on labelled cases.")
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--registry", type=Path, help="reference SMILES, one per line, registered first")
    parser.add_argument("--out", type=Path, help="write the markdown report here")
    args = parser.parse_args()

    cases = [json.loads(line) for line in args.cases.read_text(encoding="utf-8").splitlines() if line.strip()]
    registry = (
        [s.strip() for s in args.registry.read_text(encoding="utf-8").splitlines() if s.strip() and not s.startswith("#")]
        if args.registry
        else []
    )
    report, version = evaluate(cases, registry, get_settings())
    text = report.to_markdown(version)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
