"""Benchmark similarity search latency (brief: p95 < 500 ms over 10,000 compounds).

Builds the configured similarity index with N entries and times repeated searches.
Reports hardware, dataset size, build time, p50 and p95, as the build plan requires.

    python -m scripts.benchmark_similarity --entries 10000 --queries 200
    python -m scripts.benchmark_similarity --smiles-file data/compound-registrar/padded_10000.smi

Without --smiles-file it pads with random strings that look like SMILES text. That is
enough for the MOCK index; for the real fingerprint index pass real molecules.
"""

import argparse
import os
import tempfile

# app.main builds an app at import time, so set these first. Only fill them in when
# unset; the throwaway secret is never used to serve real requests.
os.environ.setdefault("REGISTRAR_JWT_SECRET", "script-only-secret-" + "x" * 48)
os.environ.setdefault("REGISTRAR_DATABASE_URL", "sqlite:///" + os.path.join(tempfile.mkdtemp(), "import-time.db"))
import platform
import random
import statistics
import time
from pathlib import Path

from app.config import get_settings
from app.main import build_similarity_index


def percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(pct / 100 * (len(ordered) - 1)))]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--entries", type=int, default=10_000)
    parser.add_argument("--queries", type=int, default=200)
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--smiles-file", type=Path, help="one SMILES per line; first --entries are indexed")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    if args.smiles_file:
        pool = [s.strip() for s in args.smiles_file.read_text(encoding="utf-8").splitlines() if s.strip()]
        smiles = pool[: args.entries]
    else:
        atoms = ["C", "c", "N", "O", "S", "(", ")", "=", "1", "2", "C(=O)", "[C@H]", "[C@@H]", "F", "Cl"]
        smiles = ["".join(rng.choices(atoms, k=rng.randint(20, 70))) for _ in range(args.entries)]
    entries = [(f"RZ-{i + 1:06d}", s) for i, s in enumerate(smiles)]

    index = build_similarity_index(get_settings())
    t0 = time.perf_counter()
    index.rebuild(entries)
    build_s = time.perf_counter() - t0

    queries = rng.sample(smiles, min(args.queries, len(smiles)))
    times_ms = []
    for q in queries:
        t = time.perf_counter()
        index.search(q, args.top_k)
        times_ms.append((time.perf_counter() - t) * 1000)

    p50, p95 = statistics.median(times_ms), percentile(times_ms, 95)
    print(f"index={index.version} entries={len(index)} queries={len(times_ms)} top_k={args.top_k}")
    print(f"hardware={platform.processor() or platform.machine()} python={platform.python_version()} os={platform.platform()}")
    print(f"build={build_s:.2f}s p50={p50:.1f}ms p95={p95:.1f}ms max={max(times_ms):.1f}ms")
    print("PASS" if p95 < 500 else "FAIL", "(target: p95 < 500 ms)")


if __name__ == "__main__":
    main()
