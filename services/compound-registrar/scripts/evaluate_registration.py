"""Layer 2: registration decisions through the real backend, cumulative and in order.

Three runs, kept separate so a failure can be placed:

  free-running   the engine under test decides every case and the registry grows from what it actually did, so
                 one early mistake can ripple into later cases (the real end-to-end behaviour).
  teacher-forced the registry is advanced by the LABELS (a label-derived analysis registers each case), and the
                 engine under test decides each case on that correct state. Each case is judged on its own, with
                 no ripple from earlier mistakes. Implemented with a database snapshot per case.
  backend-only   the label-derived analyses decide every case, so the engine is not involved at all. This checks
                 the backend decision table, persistence and the labels themselves.

Rohan's evaluate.py is reused for its metric arithmetic (Outcome, Report); it is not modified. Its own `evaluate()`
cannot select an engine, so the loop is repeated here with the engine passed to create_app.

    python -m scripts.evaluate_registration --engine rdkit --split dev
    python -m scripts.evaluate_registration --engine rdkit --split eval --freeze ../../docs/compound-registrar/evaluation-freeze.json
"""

import argparse
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from scripts.evaluate import MERGE_DECISIONS, Outcome, Report  # noqa: I001  (sets the throwaway env vars first)

from app.auth.rbac import Principal, Role
from app.chemistry.interface import ChemistryAnalysis
from app.chemistry.mock_similarity import MockSimilarityIndex
from app.config import get_settings
from app.main import create_app
from app.schemas.common import CounterionCode, FormType, MetalElement, RejectionReasonCode
from app.schemas.compound import FormComponents, IsotopeLabel, Metal
from app.schemas.results import ValidationIssue
from scripts.eval_common import (
    Dataset,
    components_labelled,
    expected_components,
    expected_form_type,
    expected_rejection_code,
    engine_check,
    gate,
    load_dataset,
    markdown_table,
    oracle_parent,
    rate,
    select,
    wilson,
    write_outputs,
)
from scripts.evaluate_engine import flat, make_engine, stereo_kind

ACTOR = Principal(subject="evaluation-script", role=Role.CHEMIST)


class LabelOracleEngine:
    """Builds each analysis from the labels (and the oracle parent), never from engine logic.

    Parent structure comes from analysing the ORACLE parent with the real engine, only to fill ParentStructure's
    fields. Components come from the labels; where a case carries no component labels (duplicate, near-miss, new and
    stereo cases) they come from `fallback` and are counted in `fallback_used`.
    """

    version = "label-oracle"

    def __init__(self, dataset: Dataset, fallback: Any) -> None:
        self._labels = {s: {"id": f"seed-{i}", "expected_decision": "NEW_PARENT"} for i, s in enumerate(dataset.seed)}
        for case in dataset.cases:
            self._labels.setdefault(case["smiles"], case)
        self._fallback = fallback
        self.fallback_smiles: set[str] = set()

    def analyse(self, smiles: str) -> ChemistryAnalysis:
        case = self._labels[smiles]
        if case["expected_decision"] == "REJECTED":
            issue = ValidationIssue(
                code=RejectionReasonCode(expected_rejection_code(case)),
                message="rejected by the label oracle",
                offending_fragments=[smiles] if expected_rejection_code(case) in ("UNKNOWN_FRAGMENT", "UNSUPPORTED_METAL") else [],
            )
            return ChemistryAnalysis(submitted_smiles=smiles, valid=False, errors=[issue])
        parent = oracle_parent(smiles)
        base = self._fallback.analyse(parent)
        if components_labelled(case):
            counterions, metal, isotopes = expected_components(case)
            components = FormComponents(
                metal=Metal(element=MetalElement(metal[0]), mass_number=metal[1]) if metal else None,
                counterions={CounterionCode(k): v for k, v in counterions.items()},
                isotope_labels=[IsotopeLabel(element=e, mass_number=m, count=n) for (e, m), n in sorted(isotopes.items())],
            )
            form_type = FormType(expected_form_type(case))
        else:
            self.fallback_smiles.add(smiles)
            fb = self._fallback.analyse(smiles)
            components, form_type = fb.form_components, fb.form_type
        return ChemistryAnalysis(
            submitted_smiles=smiles, valid=True, parent=base.parent, form_components=components, form_type=form_type, stereo_key=base.stereo_key
        )


def make_app(db: Path, engine: Any, index: Any) -> Any:
    settings = get_settings().model_copy(update={"database_url": f"sqlite:///{db}"})
    return create_app(settings=settings, engine=engine, index=index)


def close(app: Any) -> None:
    app.state.db_engine.dispose()  # release the file so it can be copied or removed on Windows


def decide(app: Any, case_id: str, smiles: str, tag: str, repeat: bool) -> Outcome:
    service = app.state.registration_service
    first = service.register(smiles, ACTOR, f"{tag}-{case_id}")
    outcome = Outcome({"id": case_id}, first.decision.value, first.registration_id, first.reason)
    if repeat and first.registration_id is not None:
        again = service.register(smiles, ACTOR, f"{tag}-{case_id}-again")
        outcome.repeat_same = (again.registration_id, again.form_id) == (first.registration_id, first.form_id)
    return outcome


def seed_registry(app: Any, seed: list[str], tag: str) -> None:
    for i, smiles in enumerate(seed):
        app.state.registration_service.register(smiles, ACTOR, f"{tag}-seed-{i}")


def run_free(engine: Any, dataset: Dataset, tmp: Path) -> list[Outcome]:
    from app.chemistry.rdkit_engine.similarity import RdkitSimilarityIndex

    app = make_app(tmp / "free.db", engine, RdkitSimilarityIndex())
    seed_registry(app, dataset.seed, "free")
    outcomes = []
    for case in dataset.cases:
        o = decide(app, case["id"], case["smiles"], "free", repeat=True)
        o.case = case
        outcomes.append(o)
    close(app)
    return outcomes


def run_backend_and_teacher(engine: Any, oracle: LabelOracleEngine, dataset: Dataset, tmp: Path, teacher: bool) -> tuple[list[Outcome], list[Outcome]]:
    """Backend-only outcomes (label oracle decides) and teacher-forced outcomes (engine decides on the oracle's state)."""
    app = make_app(tmp / "oracle.db", oracle, MockSimilarityIndex())  # decisions never read the index
    seed_registry(app, dataset.seed, "oracle")
    backend, forced = [], []
    for case in dataset.cases:
        if teacher:
            close(app)
            snapshot = tmp / "snapshot.db"
            shutil.copyfile(tmp / "oracle.db", snapshot)
            side = make_app(snapshot, engine, MockSimilarityIndex())
            o = decide(side, case["id"], case["smiles"], "teacher", repeat=False)
            o.case = case
            forced.append(o)
            close(side)
            snapshot.unlink()
        o = decide(app, case["id"], case["smiles"], "oracle", repeat=False)
        o.case = case
        backend.append(o)
    close(app)
    return backend, forced


def summarise(outcomes: list[Outcome], chosen: set[str], engine_problems: dict[str, dict[str, str]], kinds: dict[str, str]) -> dict[str, Any]:
    scoped = [o for o in outcomes if o.case["id"] in chosen]
    metrics = Report(scoped).metrics()
    tp, fp, fn = metrics["duplicate_tp"], metrics["duplicate_fp"], metrics["duplicate_fn"]
    by_group: dict[str, list[int]] = {}
    for o in scoped:
        g = by_group.setdefault(o.case["group"], [0, 0])
        g[0] += 1
        g[1] += o.correct
    stereo = defaultdict(lambda: [0, 0])
    for o in scoped:
        if o.case["group"] == "stereo":
            row = stereo[kinds.get(o.case["id"], "unknown")]
            row[0] += 1
            row[1] += o.decision in MERGE_DECISIONS
    failures = []
    for o in scoped:
        if not o.correct:
            own = engine_problems.get(o.case["id"], {})
            failures.append(
                {
                    "id": o.case["id"],
                    "group": o.case["group"],
                    "smiles": o.case["smiles"],
                    "expected": o.case["expected_decision"],
                    "got": o.decision,
                    "reason": o.reason,
                    "engine_check": own or "engine analysis matches labels and oracle",
                }
            )
    return {
        "metrics": metrics,
        "duplicate_precision_ci": wilson(tp, tp + fp),
        "duplicate_recall_ci": wilson(tp, tp + fn),
        "by_group": {g: {"cases": n, "correct": k} for g, (n, k) in sorted(by_group.items())},
        "duplicates_predicted_by_expected_group": dict(Counter(o.case["group"] for o in scoped if o.decision == "DUPLICATE" and o.case["expected_decision"] != "DUPLICATE")),
        "stereo_wrongly_merged_by_kind": {k: {"cases": n, "wrongly_merged": m} for k, (n, m) in sorted(stereo.items())},
        "confusion": dict(Counter(f"{f['expected']} -> {f['got']}" for f in failures)),
        "failures": failures,
    }


def to_markdown(result: dict[str, Any], max_examples: int = 15) -> str:
    lines = [f"# Layer 2: registration decisions (`{result['engine']}`, split: {result['split']})", "", f"{result['cases_in_split']} labelled cases in the split; the registry is cumulative (seed of {result['seed_size']} parents, cases applied in order).", ""]
    for mode, title in (("free", "Free-running (engine decides, registry follows its own decisions)"), ("teacher", "Teacher-forced (engine decides each case on the label-correct registry)"), ("backend", "Backend-only (label-derived analyses; the engine is not involved)")):
        s = result.get(mode)
        if s is None:
            continue
        m = s["metrics"]
        n_dup = m["duplicate_tp"] + m["duplicate_fp"]
        lines += [f"## {title}", ""]
        rows = [
            ["Duplicate precision", rate(m["duplicate_tp"], n_dup), ">= 0.95"],
            ["Duplicate recall", rate(m["duplicate_tp"], m["duplicate_tp"] + m["duplicate_fn"]), ">= 0.90"],
            ["Stereoisomers wrongly merged", f"{m['stereo_wrongly_merged']} of {m['stereo_cases']}", "0"],
            ["Invalid rejected with a reason", rate(m["invalid_rejected_with_reason"], m["invalid_cases"]), "100%"],
            ["Overall decision accuracy", rate(sum(g["correct"] for g in s["by_group"].values()), m["cases"]), "report"],
        ]
        if m["idempotency_checked"]:
            rows.append(["Same submission twice, same ID", rate(m["idempotency_checked"] - m["idempotency_failures"], m["idempotency_checked"]), "all"])
        lines += markdown_table(["Measure", "Result [95% Wilson]", "Target"], rows)
        lines += ["", *markdown_table(["Group", "Cases", "Correct"], [[g, v["cases"], v["correct"]] for g, v in s["by_group"].items()])]
        if s["stereo_wrongly_merged_by_kind"]:
            lines += ["", "Stereo cases by kind: " + ", ".join(f"{k}: {v['wrongly_merged']} merged of {v['cases']}" for k, v in s["stereo_wrongly_merged_by_kind"].items()) + "."]
        lines += ["", f"Failures: {len(s['failures'])}" + (f" (first {max_examples} shown)" if len(s["failures"]) > max_examples else "") + "."]
        for f in s["failures"][:max_examples]:
            lines.append(f"- `{f['id']}` ({f['group']}): expected {f['expected']}, got {f['got']}. Reason: {f['reason'][:160]}  \n  engine check: {f['engine_check']}  \n  submitted: `{f['smiles']}`")
        lines.append("")
    if result.get("oracle_fallback_used") is not None:
        lines.append(f"Label-derived analyses used the engine's components for {result['oracle_fallback_used']} distinct unlabelled submissions (duplicate, near-miss, new and stereo cases carry no component labels).")
    return "\n".join(lines) + "\n"


def stereo_kinds(dataset: Dataset) -> dict[str, str]:
    """Kind of each stereo case (R/S, E/Z, both), from the oracle registry only; reporting detail, not a check."""
    kinds: dict[str, str] = {}
    flats: dict[str, list[str]] = defaultdict(list)
    for smiles in dataset.seed:
        o = oracle_parent(smiles)
        if o and o not in flats[flat(o)]:
            flats[flat(o)].append(o)
    for case in dataset.cases:
        o = oracle_parent(case["smiles"]) if case["expected_decision"] != "REJECTED" else None
        if o is None:
            continue
        if case["group"] == "stereo":
            relatives = [p for p in flats[flat(o)] if p != o]
            kinds[case["id"]] = stereo_kind(o, relatives[0]) if relatives else "no relative"
        if o not in flats[flat(o)]:
            flats[flat(o)].append(o)
    return kinds


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--engine", choices=["rdkit", "baseline"], default="rdkit")
    parser.add_argument("--split", choices=["dev", "eval", "all"], default="dev")
    parser.add_argument("--modes", default="free,teacher,backend", help="comma list of free, teacher, backend")
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    gate(args.split, args.freeze)
    modes = set(args.modes.split(","))

    dataset = load_dataset(args.data_dir)
    engine = make_engine(args.engine)
    chosen = {c["id"] for c in select(dataset.cases, args.split)}
    kinds = stereo_kinds(dataset)
    problems = {}
    for case in dataset.cases:  # each case's own engine check, to place failures
        problems[case["id"]] = engine_check(case, engine.analyse(case["smiles"]), oracle_parent(case["smiles"]) if case["expected_decision"] != "REJECTED" else None)

    result: dict[str, Any] = {"engine": engine.version, "split": args.split, "cases_in_split": len(chosen), "seed_size": len(dataset.seed)}
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        if "free" in modes:
            result["free"] = summarise(run_free(engine, dataset, tmp_path), chosen, problems, kinds)
        if modes & {"teacher", "backend"}:
            oracle = LabelOracleEngine(dataset, make_engine("rdkit"))
            backend, forced = run_backend_and_teacher(engine, oracle, dataset, tmp_path, teacher="teacher" in modes)
            if "teacher" in modes:
                result["teacher"] = summarise(forced, chosen, problems, kinds)
            if "backend" in modes:
                result["backend"] = summarise(backend, chosen, {}, kinds)
            result["oracle_fallback_used"] = len(oracle.fallback_smiles)
    write_outputs(to_markdown(result), result, args.out)


if __name__ == "__main__":
    main()
