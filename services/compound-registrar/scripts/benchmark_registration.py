"""Registration latency with 10,000 parents already registered (Team A evaluation; not a brief criterion).

Registers the padded 10,000-structure file through the real backend (RDKit engine, RdkitSimilarityIndex, SQLite on a
throwaway database), then times POST /register end to end (JWT, validation, engine, decision, commit, index update) for
  - the 400 labelled submissions applied on top, reported by label GROUP only (decisions are not reported here), and
  - 200 re-submissions of structures that are already registered (duplicate path).
Because the labelled cases are used, the run needs the evaluation freeze like any eval-split output.

    python -m scripts.benchmark_registration --freeze ../../docs/compound-registrar/evaluation-freeze.json --out <report.md>
"""

import argparse
import platform
import random
import statistics
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from scripts.evaluate import Outcome  # noqa: F401,I001  (importing it sets the throwaway env vars first)

import jwt
from fastapi.testclient import TestClient
from rdkit import rdBase

from app.auth.rbac import Principal, Role
from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine
from app.chemistry.rdkit_engine.similarity import RdkitSimilarityIndex
from app.config import get_settings
from app.db import repository as repo
from app.main import create_app
from scripts.eval_common import LATENCY_SEED, Dataset, gate, load_dataset, markdown_table, percentile, write_outputs
from scripts.evaluate_similarity import padded_structures

ACTOR = Principal(subject="benchmark-script", role=Role.CHEMIST)


def stats(values: list[float]) -> dict[str, float]:
    return {"n": len(values), "p50_ms": statistics.median(values), "p95_ms": percentile(values, 95), "p99_ms": percentile(values, 99), "max_ms": max(values)}


def run(dataset: Dataset, count: int, data_dir: Path | None, padded_file: Path | None) -> dict[str, Any]:
    structures, padded_sha = padded_structures(count, None, data_dir, padded_file)
    with tempfile.TemporaryDirectory() as tmp:
        settings = get_settings().model_copy(update={"database_url": f"sqlite:///{Path(tmp) / 'bench.db'}"})
        app = create_app(settings=settings, engine=RdkitChemistryEngine(), index=RdkitSimilarityIndex())
        service = app.state.registration_service

        fill_ms: list[float] = []
        t_fill = time.perf_counter()
        for i, smiles in enumerate(structures):
            t = time.perf_counter()
            service.register(smiles, ACTOR, f"fill-{i}")
            fill_ms.append((time.perf_counter() - t) * 1000)
        fill_s = time.perf_counter() - t_fill
        with app.state.session_factory() as session:
            parents = len(list(repo.all_parent_keys(session)))
        index_size = len(app.state.index)

        secret = settings.jwt_secret.get_secret_value()
        token = jwt.encode({"sub": "bench", "role": "CHEMIST", "exp": datetime.now(timezone.utc) + timedelta(hours=1)}, secret, algorithm=settings.jwt_algorithm)
        client = TestClient(app)
        url = "/api/v1/ai/compound-registrar/register"

        def post(smiles: str, tag: str) -> float:
            t = time.perf_counter()
            r = client.post(url, json={"smiles": smiles}, headers={"Authorization": f"Bearer {token}", "X-Request-ID": tag})
            elapsed = (time.perf_counter() - t) * 1000
            assert r.status_code == 200, r.text
            return elapsed

        for i in range(10):  # warm-up with structures that are already registered
            post(structures[i], f"warm-{i}")
        by_group: dict[str, list[float]] = {}
        for case in dataset.cases:
            by_group.setdefault(case["group"], []).append(post(case["smiles"], f"case-{case['id']}"))
        rng = random.Random(LATENCY_SEED)
        repeats = [post(s, f"repeat-{i}") for i, s in enumerate(rng.sample(structures, min(200, len(structures))))]
        db_bytes = (Path(tmp) / "bench.db").stat().st_size
        app.state.db_engine.dispose()

    import rdkit

    return {
        "registry_size": parents,
        "index_size": index_size,
        "padded_sha256": padded_sha,
        "fill": {"seconds": fill_s, "registrations": len(structures), "per_registration": stats(fill_ms), "first_1000": stats(fill_ms[:1000]), "last_1000": stats(fill_ms[-1000:])},
        "labelled_cases_at_10k": stats([v for vs in by_group.values() for v in vs]),
        "labelled_cases_by_group": {g: stats(v) for g, v in sorted(by_group.items())},
        "resubmissions_at_10k": stats(repeats),
        "database_bytes": db_bytes,
        "hardware": {"processor": platform.processor() or platform.machine(), "python": platform.python_version(), "platform": platform.platform(), "rdkit": rdkit.__version__},
    }


def to_markdown(r: dict[str, Any]) -> str:
    def row(name: str, v: dict[str, float]) -> list[Any]:
        return [name, f"{v['p50_ms']:.1f}", f"{v['p95_ms']:.1f}", f"{v['p99_ms']:.1f}", f"{v['max_ms']:.1f}", v["n"]]

    f = r["fill"]
    rows = [
        row("while filling to 10,000 (all registrations, service call)", f["per_registration"]),
        row("while filling: first 1,000", f["first_1000"]),
        row("while filling: last 1,000", f["last_1000"]),
        row("POST /register of the 400 labelled submissions at 10,000+", r["labelled_cases_at_10k"]),
        row("POST /register of 200 structures already registered (duplicate path)", r["resubmissions_at_10k"]),
    ]
    lines = [
        "# Registration latency with 10,000 registered parents",
        "",
        f"Registry holds {r['registry_size']:,} parents (index {r['index_size']:,}). Filling took {f['seconds']:.0f} s for {f['registrations']:,} registrations. Padded file SHA-256 `{r['padded_sha256'][:16]}...`. Database {r['database_bytes'] / 1e6:.1f} MB.",
        f"Hardware: {r['hardware']['processor']}, Python {r['hardware']['python']}, RDKit {r['hardware']['rdkit']}, {r['hardware']['platform']}. SQLite on a throwaway file; each registration commits (RDKit engine, RdkitSimilarityIndex).",
        "",
        *markdown_table(["Path", "p50 ms", "p95 ms", "p99 ms", "max ms", "Requests"], rows),
        "",
        "By label group (POST /register at 10,000+; decisions are deliberately not shown here):",
        "",
        *markdown_table(["Group", "p50 ms", "p95 ms", "p99 ms", "max ms", "Requests"], [row(g, v) for g, v in r["labelled_cases_by_group"].items()]),
        "",
        "The brief sets no registration-latency target; this is reported for information. The similarity target (p95 < 500 ms) is measured in layer 3.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--entries", type=int, default=10_000)
    parser.add_argument("--padded-file", type=Path)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    gate("all", args.freeze)  # the labelled cases are used, so the freeze applies
    with rdBase.BlockLogs():
        result = run(load_dataset(args.data_dir), args.entries, args.data_dir, args.padded_file)
    write_outputs(to_markdown(result), result, args.out)


if __name__ == "__main__":
    main()
