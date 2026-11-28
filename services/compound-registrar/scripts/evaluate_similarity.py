"""Layer 3: similarity ranking quality and performance against a 10,000-compound registry.

Ranking uses the labelled cases against the registry as it stood at each case (seed plus the parents of earlier
cases, advanced by the labels, so earlier mistakes cannot leak in). Ground truth is derived, because the data has no
ranking labels:
  - exact:   a case whose parent is already registered must find that parent at rank 1 with Tanimoto 1.0
  - stereo:  a stereoisomer of a registered parent finds its relative in the top 10 and is NOT scored 1.0 against it
  - near:    a near-miss finds its source parent (resolved by name through reference_parents.csv) in the top 10
  - new:     a held-out compound has no hit at 1.0
Ordering rules (descending, <= 1.0, 4 dp, ties by registration_id) are checked on every result, and every ranking is
compared with a direct pair-by-pair RDKit computation.

Performance: index build time, then p50/p95/p99/max per query on the 10,000-structure padded file (regenerated from
PR #8's own generator and seed, in a temporary directory), index-only and end to end through POST /search/similarity.

    python -m scripts.evaluate_similarity --index rdkit --split dev
    python -m scripts.evaluate_similarity --index rdkit --split eval --perf --freeze ../../docs/compound-registrar/evaluation-freeze.json
    python -m scripts.evaluate_similarity --index mock --split dev        # the baseline: trigram index
"""

import argparse
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from scripts.evaluate import Outcome  # noqa: F401,I001  (importing it sets the throwaway env vars first)

import jwt
from fastapi.testclient import TestClient
from rdkit import Chem, DataStructs, rdBase
from rdkit.Chem import rdFingerprintGenerator

from app.chemistry.mock_similarity import MockSimilarityIndex
from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine
from app.chemistry.rdkit_engine.similarity import FP_SIZE, INCLUDE_CHIRALITY, RADIUS, RdkitSimilarityIndex
from app.config import get_settings
from app.main import create_app
from scripts.eval_common import (
    DATA_PATH,
    DEFAULT_DATA_DIR,
    LATENCY_QUERIES,
    LATENCY_SEED,
    LATENCY_WARMUP,
    TOP_K,
    Dataset,
    _git,
    gate,
    load_dataset,
    markdown_table,
    oracle_parent,
    percentile,
    rate,
    select,
    sha256_file,
    write_outputs,
)
from scripts.evaluate_engine import flat

EXACT_GROUPS = ("duplicate", "salt", "salt-duplicate", "labelled", "labelled-duplicate", "isotope")


def make_index(name: str) -> Any:
    return RdkitSimilarityIndex() if name == "rdkit" else MockSimilarityIndex()


def reg_id(n: int) -> str:
    return f"RZ-{n:06d}"


def ordering_problems(hits: list[Any]) -> list[str]:
    problems = []
    scores = [h.tanimoto for h in hits]
    if scores != sorted(scores, reverse=True):
        problems.append("not sorted by descending score")
    if any(s > 1.0 or s < 0.0 or s != round(s, 4) for s in scores):
        problems.append("score outside 0..1 or not rounded to 4 places")
    for a, b in zip(hits, hits[1:]):
        if a.tanimoto == b.tanimoto and a.registration_id > b.registration_id:
            problems.append("tie not ordered by registration_id")
            break
    return problems


class DirectScorer:
    """Pair-by-pair RDKit scoring, a different code path from the index's bulk call (same library, so wiring only)."""

    def __init__(self) -> None:
        self.gen = rdFingerprintGenerator.GetMorganGenerator(radius=RADIUS, fpSize=FP_SIZE, includeChirality=INCLUDE_CHIRALITY)

    def ranking(self, query: str, registry: dict[str, str], k: int) -> list[tuple[str, float]]:
        qfp = self.gen.GetFingerprint(Chem.MolFromSmiles(query))
        scored = [(min(1.0, round(DataStructs.TanimotoSimilarity(qfp, self.gen.GetFingerprint(Chem.MolFromSmiles(s))), 4)), rid) for rid, s in registry.items()]
        scored.sort(key=lambda t: (-t[0], t[1]))
        return [(rid, score) for score, rid in scored[:k]]


def source_lookup(dataset: Dataset) -> dict[str, str]:
    """Parent name -> oracle parent SMILES, from reference_parents.csv (for near-miss ground truth)."""
    return {row["name"]: p for row in dataset.parents if (p := oracle_parent(row["smiles"]))}


def ranking_quality(index_name: str, dataset: Dataset, split: str, engine: Any) -> dict[str, Any]:
    chosen = {c["id"] for c in select(dataset.cases, split)}
    sources = source_lookup(dataset)
    scorer = DirectScorer() if index_name == "rdkit" else None
    index = make_index(index_name)
    registry: dict[str, str] = {}  # registration id -> parent SMILES (label-advanced)
    by_parent: dict[str, str] = {}
    flats: dict[str, list[str]] = defaultdict(list)

    def register(parent: str) -> None:
        if parent in by_parent:
            return
        rid = reg_id(len(registry) + 1)
        registry[rid], by_parent[parent] = parent, rid
        flats[flat(parent)].append(rid)
        index.add(rid, parent)

    for smiles in dataset.seed:
        register(oracle_parent(smiles))

    rows: list[dict[str, Any]] = []
    ordering_bad: list[dict[str, Any]] = []
    mismatches: list[dict[str, Any]] = []
    for case in dataset.cases:
        parent = oracle_parent(case["smiles"]) if case["expected_decision"] != "REJECTED" else None
        if parent is None:
            continue
        if case["id"] in chosen:
            analysis = engine.analyse(case["smiles"])
            query = analysis.parent.canonical_smiles if analysis.valid else parent
            hits = index.search(query, TOP_K)
            problems = ordering_problems(hits)
            if problems:
                ordering_bad.append({"id": case["id"], "problems": problems})
            if scorer is not None:
                direct = scorer.ranking(query, registry, TOP_K)
                if [(h.registration_id, h.tanimoto) for h in hits] != direct:
                    mismatches.append({"id": case["id"], "index": [(h.registration_id, h.tanimoto) for h in hits[:3]], "direct": direct[:3]})
            ids = [h.registration_id for h in hits]
            row: dict[str, Any] = {"id": case["id"], "group": case["group"], "smiles": case["smiles"], "top": [(h.registration_id, h.tanimoto) for h in hits[:3]]}
            if case["group"] in EXACT_GROUPS and parent in by_parent:
                exact_id = by_parent[parent]
                top_score = hits[0].tanimoto if hits else None
                row.update(
                    kind="exact",
                    ok=bool(hits) and hits[0].registration_id == exact_id and hits[0].tanimoto == 1.0,
                    ties_at_one=sum(1 for h in hits if h.tanimoto == 1.0) - 1,
                    exact_rank=ids.index(exact_id) + 1 if exact_id in ids else None,
                    in_top_tie_group=bool(hits) and exact_id in ids and hits[ids.index(exact_id)].tanimoto == top_score,
                    tie_group_size=sum(1 for h in hits if h.tanimoto == top_score) if hits else 0,
                )
            elif case["group"] == "stereo":
                relatives = [r for r in flats.get(flat(parent), []) if registry[r] != parent]
                if relatives:
                    best = min((ids.index(r) + 1 for r in relatives if r in ids), default=None)
                    row.update(kind="stereo", ok=best is not None and not any(h.registration_id in relatives and h.tanimoto == 1.0 for h in hits), relative_rank=best, top1=best == 1)
            elif case["group"] == "near-miss":
                source = sources.get(case["parent"])
                rid = by_parent.get(source) if source else None
                if rid:
                    rank = ids.index(rid) + 1 if rid in ids else None
                    row.update(kind="near", ok=rank is not None, source_rank=rank)
                else:
                    row.update(kind="near_unresolved")
            elif case["group"] == "new":
                row.update(kind="new", ok=not any(h.tanimoto == 1.0 for h in hits))
            rows.append(row)
        register(parent)  # the label-advanced registry grows whether or not this case is in the split

    exact = [r for r in rows if r["kind"] == "exact"] if rows else []
    stereo = [r for r in rows if r.get("kind") == "stereo"]
    near = [r for r in rows if r.get("kind") == "near"]
    new = [r for r in rows if r.get("kind") == "new"]
    return {
        "index": index.version,
        "split": split,
        "queries": len(rows),
        "exact": {
            "cases": len(exact),
            "rank1_score_1": sum(r["ok"] for r in exact),
            "queries_with_other_hit_at_1": sum(1 for r in exact if r["ties_at_one"] > 0),
            "in_top_tie_group": sum(1 for r in exact if r["in_top_tie_group"]),
            "tie_group_larger_than_one": sum(1 for r in exact if r["tie_group_size"] > 1),
            "rank_counts": dict(sorted(Counter("not in top 10" if r["exact_rank"] is None else str(r["exact_rank"]) for r in exact).items())),
            "mrr": statistics.fmean([1 / r["exact_rank"] if r["exact_rank"] else 0.0 for r in exact]) if exact else None,
            "not_rank1_examples": [{"id": r["id"], "group": r["group"], "smiles": r["smiles"], "exact_rank": r["exact_rank"], "top": r["top"]} for r in exact if r["exact_rank"] != 1][:10],
        },
        "stereo": {"cases": len(stereo), "relative_in_top10_and_not_1": sum(r["ok"] for r in stereo), "relative_rank1": sum(1 for r in stereo if r["top1"])},
        "near": {"cases": len(near), "source_in_top10": sum(r["ok"] for r in near), "source_rank1": sum(1 for r in near if r["source_rank"] == 1), "mrr": statistics.fmean([1 / r["source_rank"] if r["source_rank"] else 0.0 for r in near]) if near else None, "unresolved_source": sum(1 for r in rows if r.get("kind") == "near_unresolved")},
        "new": {"cases": len(new), "no_hit_at_1": sum(r["ok"] for r in new)},
        "other_hit_at_1_examples": [{"id": r["id"], "group": r["group"], "smiles": r["smiles"], "top": r["top"]} for r in exact if r["ties_at_one"] > 0],
        "ordering_violations": ordering_bad,
        "direct_computation_mismatches": mismatches,
        "failures": [r for r in rows if r.get("ok") is False],
    }


def fingerprint_collisions(label: str, parents: list[str], max_examples: int = 6) -> dict[str, Any]:
    """Distinct parents whose Morgan bit fingerprints (the index's configuration) are identical, so they score 1.0 to each other."""
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=RADIUS, fpSize=FP_SIZE, includeChirality=INCLUDE_CHIRALITY)
    groups: dict[tuple[int, ...], list[str]] = defaultdict(list)
    for smiles in dict.fromkeys(parents):
        groups[tuple(gen.GetFingerprint(Chem.MolFromSmiles(smiles)).GetOnBits())].append(smiles)
    collisions = [g for g in groups.values() if len(g) > 1]
    stereo_only = [g for g in collisions if len({flat(x) for x in g}) == 1]
    constitutional = [g for g in collisions if len({flat(x) for x in g}) > 1]

    def example(g: list[str]) -> list[str]:
        return [x if len(x) <= 110 else x[:107] + "..." for x in g]

    return {
        "set": label,
        "structures": len(set(parents)),
        "collision_groups": len(collisions),
        "structures_in_collisions": sum(len(g) for g in collisions),
        "stereo_only_groups": len(stereo_only),
        "constitutional_groups": len(constitutional),
        "stereo_only_examples": [example(g) for g in stereo_only[:max_examples]],
        "constitutional_examples": [example(g) for g in constitutional[:max_examples]],
    }


# ----- performance -----------------------------------------------------------------------------------


def padded_structures(count: int, ref: str | None, data_dir: Path | None, padded_file: Path | None = None) -> tuple[list[str], str]:
    """The padded registry from PR #8's generator (run in a temp dir, seed 20261127) and its SHA-256.

    `padded_file` reuses an already generated file (for repeat runs); its hash is recorded all the same.
    """
    if padded_file is not None:
        return [s.strip() for s in padded_file.read_text(encoding="utf-8").splitlines() if s.strip()][:count], sha256_file(padded_file)
    if data_dir is None and ref is None:
        data_dir = DEFAULT_DATA_DIR
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for name in ("generate.py", "reference_parents.csv"):
            text = (data_dir / name).read_text(encoding="utf-8") if data_dir else _git("show", f"{ref}:{DATA_PATH}/{name}")
            (tmp_path / name).write_text(text, encoding="utf-8", newline="\n")
        subprocess.run([sys.executable, "-I", "generate.py", "--seed", "20261127", "--pad", str(count)], cwd=tmp_path, check=True, capture_output=True)
        padded = tmp_path / f"padded_{count}.smi"
        return [s.strip() for s in padded.read_text(encoding="utf-8").splitlines() if s.strip()], sha256_file(padded)


def latency(values: list[float]) -> dict[str, float]:
    return {"n": len(values), "p50_ms": statistics.median(values), "p95_ms": percentile(values, 95), "p99_ms": percentile(values, 99), "max_ms": max(values)}


def timed(call: Any, queries: list[str]) -> list[float]:
    for q in queries[:LATENCY_WARMUP]:
        call(q)
    out = []
    for q in queries:
        t = time.perf_counter()
        call(q)
        out.append((time.perf_counter() - t) * 1000)
    return out


def performance(index_name: str, dataset: Dataset, count: int, data_dir: Path | None, ref: str | None, padded_file: Path | None = None) -> dict[str, Any]:
    structures, padded_sha = padded_structures(count, ref, data_dir, padded_file)
    entries = [(reg_id(i + 1), s) for i, s in enumerate(structures)]
    rng = random.Random(LATENCY_SEED)
    members = rng.sample(structures, min(LATENCY_QUERIES, len(structures)))
    engine = RdkitChemistryEngine()
    novel = []
    for case in dataset.cases:
        if case["expected_decision"] != "REJECTED" and len(novel) < LATENCY_QUERIES:
            a = engine.analyse(case["smiles"])
            if a.valid and a.parent.canonical_smiles not in set(structures):
                novel.append(a.parent.canonical_smiles)
    index = make_index(index_name)
    t0 = time.perf_counter()
    index.rebuild(entries)
    build_s = time.perf_counter() - t0

    result: dict[str, Any] = {
        "collisions": fingerprint_collisions(f"padded registry ({count:,})", structures),
        "index": index.version,
        "registry_size": len(index),
        "padded_sha256": padded_sha,
        "build_s": build_s,
        "member_queries": latency(timed(lambda q: index.search(q, TOP_K), members)),
        "novel_queries": latency(timed(lambda q: index.search(q, TOP_K), novel)),
    }
    # end to end: JWT, validation, engine.analyse, search, envelope (in-process ASGI client)
    app = create_app(settings=get_settings().model_copy(update={"database_url": "sqlite://"}), engine=engine, index=make_index(index_name))
    app.state.index.rebuild(entries)
    settings = get_settings()
    now = datetime.now(timezone.utc)
    token = jwt.encode({"sub": "perf", "role": "VIEWER", "exp": now + timedelta(minutes=30)}, settings.jwt_secret.get_secret_value(), algorithm=settings.jwt_algorithm)
    client = TestClient(app)
    url = "/api/v1/ai/compound-registrar/search/similarity"

    def call(q: str) -> None:
        r = client.post(url, json={"smiles": q, "top_k": TOP_K}, headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200, r.text

    result["end_to_end_member_queries"] = latency(timed(call, members))
    result["end_to_end_novel_queries"] = latency(timed(call, novel))
    result["hardware"] = {"processor": platform.processor() or platform.machine(), "python": platform.python_version(), "platform": platform.platform(), "rdkit": rdBase.rdkitVersion}
    return result


def to_markdown(result: dict[str, Any]) -> str:
    q = result["quality"]
    lines = [
        f"# Layer 3: similarity (`{q['index']}`, split: {q['split']})",
        "",
        f"{q['queries']} queries against the label-advanced registry (seed plus earlier cases).",
        "",
        "**Read this first.** A Tanimoto of 1.0 does NOT guarantee chemical identity: distinct parents can have identical Morgan fingerprints (examples below), and ties are ordered by `registration_id`, so the exact parent can rank second. Similarity only ranks candidates. Registration identity and duplicate decisions come from the canonical parent and form components, never from a similarity score (docs/compound-registrar/decisions.md #16). The ordering contract is unchanged.",
        "",
        *markdown_table(
            ["Measure", "Result [95% Wilson]", "Internal target"],
            [
                ["Exact parent at rank 1 with Tanimoto 1.0 (own redrawn, salt, labelled or isotope drawing)", rate(q["exact"]["rank1_score_1"], q["exact"]["cases"]), ">= 0.99"],
                ["Exact parent inside the top-score tie group", rate(q["exact"]["in_top_tie_group"], q["exact"]["cases"]), "report"],
                ["Exact queries whose top-score tie group has more than one parent", f"{q['exact']['tie_group_larger_than_one']} of {q['exact']['cases']}", "report"],
                ["Exact parent: mean reciprocal rank", "n/a" if q["exact"]["mrr"] is None else f"{q['exact']['mrr']:.4f}", "report"],
                ["Stereo: relative in the top 10 and not scored 1.0", rate(q["stereo"]["relative_in_top10_and_not_1"], q["stereo"]["cases"]), "report"],
                ["Stereo: relative ranked first", rate(q["stereo"]["relative_rank1"], q["stereo"]["cases"]), "report"],
                ["Near-miss: source parent in the top 10", rate(q["near"]["source_in_top10"], q["near"]["cases"]), "report"],
                ["Near-miss: source parent ranked first", rate(q["near"]["source_rank1"], q["near"]["cases"]), "report"],
                ["Near-miss: mean reciprocal rank", "n/a" if q["near"]["mrr"] is None else f"{q['near']['mrr']:.3f}", "report"],
                ["New compounds with no hit at 1.0", rate(q["new"]["no_hit_at_1"], q["new"]["cases"]), "100%"],
                ["Ordering-rule violations (sorted, <= 1.0, 4 dp, tie order)", f"{len(q['ordering_violations'])} of {q['queries']}", "0"],
                ["Differences from a direct pair-by-pair RDKit computation", f"{len(q['direct_computation_mismatches'])} of {q['queries']}" if q["direct_computation_mismatches"] is not None else "n/a (mock index)", "0"],
            ],
        ),
        "",
        f"Exact-parent rank counts: {q['exact']['rank_counts']}.",
        f"Near-miss cases whose source parent could not be resolved by name: {q['near']['unresolved_source']}.",
        "",
        *([f"Exact parent NOT ranked first ({len(q['exact']['not_rank1_examples'])} shown): " + "; ".join(f"`{e['id']}` ({e['group']}) rank {e['exact_rank']} top {e['top']}" for e in q["exact"]["not_rank1_examples"])] if q["exact"]["not_rank1_examples"] else []),
        "",
        "",
        f"## Failures ({len(q['failures'])}; first 12 shown)",
        "",
    ]
    if not q["failures"]:
        lines.append("None.")
    for f in q["failures"][:12]:
        lines.append(f"- `{f['id']}` ({f['group']}, {f['kind']}): top hits {f['top']}  \n  submitted: `{f['smiles'][:200]}`")
    if "collisions" in result:
        lines += ["", "## Distinct parents with identical fingerprints (score 1.0 to each other)", ""]
        for c in result["collisions"]:
            lines += [f"**{c['set']}**: {c['structures']:,} distinct parents; {c['collision_groups']} groups ({c['structures_in_collisions']} structures) share a fingerprint: {c['constitutional_groups']} constitutional (different structures: repeated groups, swapped substituents or longer chains that radius 2 cannot tell apart) and {c['stereo_only_groups']} stereo-only (same skeleton, stereo that Morgan radius 2 cannot see).", ""]
            for title, key in (("Constitutional examples", "constitutional_examples"), ("Flat versus specified stereo examples", "stereo_only_examples")):
                if c[key]:
                    lines += [f"{title}:"] + [f"- {' | '.join(f'`{x}`' for x in g)}" for g in c[key]] + [""]
    if "performance" in result:
        p = result["performance"]
        rows = [[name, f"{v['p50_ms']:.1f}", f"{v['p95_ms']:.1f}", f"{v['p99_ms']:.1f}", f"{v['max_ms']:.1f}", v["n"]] for name, v in (("index only, indexed structures as queries", p["member_queries"]), ("index only, new structures as queries", p["novel_queries"]), ("end to end POST /search/similarity, indexed queries", p["end_to_end_member_queries"]), ("end to end POST /search/similarity, new queries", p["end_to_end_novel_queries"]))]
        worst = max(p["member_queries"]["p95_ms"], p["novel_queries"]["p95_ms"], p["end_to_end_member_queries"]["p95_ms"], p["end_to_end_novel_queries"]["p95_ms"])
        lines += [
            "",
            f"## Performance with {p['registry_size']:,} registered parents (`{p['index']}`)",
            "",
            f"Build time {p['build_s']:.2f} s. Padded file SHA-256 `{p['padded_sha256'][:16]}...`. Hardware: {p['hardware']['processor']}, Python {p['hardware']['python']}, RDKit {p['hardware']['rdkit']}, {p['hardware']['platform']}. Top-{TOP_K} per query, {LATENCY_WARMUP} warm-up queries discarded.",
            "",
            *markdown_table(["Path", "p50 ms", "p95 ms", "p99 ms", "max ms", "Queries"], rows),
            "",
            f"Worst p95 across the four rows: {worst:.1f} ms against the brief's 500 ms target: **{'met' if worst < 500 else 'NOT met'}**.",
        ]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--index", choices=["rdkit", "mock"], default="rdkit")
    parser.add_argument("--split", choices=["dev", "eval", "all"], default="dev")
    parser.add_argument("--perf", action="store_true", help="also run the 10,000-compound latency benchmark")
    parser.add_argument("--entries", type=int, default=10_000)
    parser.add_argument("--padded-file", type=Path, help="reuse a generated padded_<N>.smi instead of regenerating it")
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    gate(args.split, args.freeze)
    dataset = load_dataset(args.data_dir)
    result: dict[str, Any] = {}
    with rdBase.BlockLogs():
        result["quality"] = ranking_quality(args.index, dataset, args.split, RdkitChemistryEngine())
        if args.index == "mock":
            result["quality"]["direct_computation_mismatches"] = None
        else:
            result["collisions"] = [fingerprint_collisions("seed registry", [oracle_parent(x) for x in dataset.seed])]
        if args.perf:
            result["performance"] = performance(args.index, dataset, args.entries, args.data_dir, None, args.padded_file)
            if args.index == "rdkit":
                result["collisions"].append(result["performance"].pop("collisions"))
    write_outputs(to_markdown(result), result, args.out)


if __name__ == "__main__":
    main()
