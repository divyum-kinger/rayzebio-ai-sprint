"""Evaluate the engine on the challenge set (engine-level; no registry, no backend).

Results are split by basis so the numbers cannot be misread:
  independent   expectations true by construction or from the brief (a miss is an unexpected failure)
  consistency   expectations that follow OUR decisions (a miss means the engine breaks what we decided)
  limitation    documented limits (a miss is a known limitation; the expectation is what chemistry would ideally say)

    python -m scripts.generate_challenge
    python -m scripts.evaluate_challenge --engine rdkit --split dev
    python -m scripts.evaluate_challenge --engine rdkit --split eval --freeze ../../docs/compound-registrar/evaluation-freeze.json
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from rdkit import rdBase

from scripts.eval_common import REPO_ROOT, analysis_components, gate, markdown_table, rate, select, write_outputs
from scripts.evaluate_engine import make_engine

DEFAULT_ITEMS = REPO_ROOT / "data" / "compound-registrar" / "challenge.jsonl"
_ISOTOPE_KEY = re.compile(r"^([A-Z][a-z]?)(\d+)$")


def check(item: dict[str, Any], engine: Any) -> str | None:
    """None if the item passes, otherwise what went wrong."""
    exp = item["expected"]
    a = engine.analyse(item["smiles"])
    if exp["kind"] == "reject":
        if a.valid:
            return f"accepted, expected a rejection ({exp['code']})"
        return None if a.errors[0].code.value == exp["code"] else f"rejected with {a.errors[0].code.value}, expected {exp['code']}"
    if not a.valid:
        return f"rejected ({a.errors[0].code.value}): {a.errors[0].message[:110]}"
    ref = engine.analyse(exp["ref"])
    if not ref.valid:
        return "the reference structure was rejected"
    same_parent = a.parent.canonical_smiles == ref.parent.canonical_smiles
    same_components = a.form_components.comparison_key() == ref.form_components.comparison_key()
    kind = exp["kind"]
    if kind == "same_parent":
        return None if same_parent else f"parents differ: {a.parent.canonical_smiles[:70]} vs {ref.parent.canonical_smiles[:70]}"
    if kind == "different_parent_same_stereo_key":
        if same_parent:
            return "parents are identical (merged)"
        return None if a.stereo_key == ref.stereo_key else "parents differ but stereo_key differs too"
    if kind == "same_form":
        if not same_parent:
            return "parents differ"
        return None if same_components else f"form components differ: {a.form_components.model_dump(mode='json')} vs {ref.form_components.model_dump(mode='json')}"
    if kind == "different_form_same_parent":
        if not same_parent:
            return "parents differ"
        return None if not same_components else "form components are identical (merged)"
    if kind == "components":
        problems = []
        if not same_parent:
            problems.append("parent differs from the reference")
        counterions, metal, isotopes = analysis_components(a)
        if counterions != exp.get("counterions", {}):
            problems.append(f"counterions {counterions} != {exp.get('counterions', {})}")
        want_metal = tuple(exp["metal"]) if exp.get("metal") else None
        if metal != want_metal:
            problems.append(f"metal {metal} != {want_metal}")
        want_iso = {(m.group(1), int(m.group(2))): n for k, n in exp.get("isotopes", {}).items() for m in [_ISOTOPE_KEY.match(k)]}
        if isotopes != want_iso:
            problems.append(f"isotopes {isotopes} != {want_iso}")
        if a.form_type.value != exp["form_type"]:
            problems.append(f"form type {a.form_type.value} != {exp['form_type']}")
        return "; ".join(problems) or None
    raise ValueError(f"unknown relation {kind}")


def run(engine: Any, items: list[dict[str, Any]], split: str) -> dict[str, Any]:
    chosen = select(items, split)
    rows = []
    with rdBase.BlockLogs():
        for item in chosen:
            rows.append({**item, "problem": check(item, engine)})
    by_basis: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    by_family: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        for table, key in ((by_basis, r["basis"]), (by_family, (r["basis"], r["family"]))):
            table[key][0] += 1
            table[key][1] += r["problem"] is None
    return {
        "engine": engine.version,
        "split": split,
        "items": len(rows),
        "by_basis": {k: {"items": n, "passed": p} for k, (n, p) in sorted(by_basis.items())},
        "by_family": [{"basis": b, "family": f, "items": n, "passed": p} for (b, f), (n, p) in sorted(by_family.items())],
        "failures": [r for r in rows if r["problem"] is not None],
    }


def to_markdown(result: dict[str, Any], max_examples: int = 6) -> str:
    lines = [
        f"# Challenge set: engine-level (`{result['engine']}`, split: {result['split']})",
        "",
        f"{result['items']} items. Basis matters: independent = true by construction or from the brief; consistency = follows our own decisions (not independent); limitation = documented limit (expectation is the chemistry ideal).",
        "",
        *markdown_table(["Basis", "Items", "Passed"], [[b, v["items"], rate(v["passed"], v["items"])] for b, v in result["by_basis"].items()]),
        "",
        *markdown_table(["Basis", "Family", "Items", "Passed"], [[f["basis"], f["family"], f["items"], f["passed"]] for f in result["by_family"]]),
        "",
    ]
    shown: Counter[tuple[str, str]] = Counter()
    heading = {"independent": "Unexpected failures (independent expectations)", "consistency": "Consistency failures (our own decisions)", "limitation": "Known limitations observed (documented, not counted as failures)"}
    for basis in ("independent", "consistency", "limitation"):
        group = [f for f in result["failures"] if f["basis"] == basis]
        lines += [f"## {heading[basis]}: {len(group)}", ""]
        for f in group:
            if shown[(basis, f["family"])] >= max_examples:
                continue
            shown[(basis, f["family"])] += 1
            lines.append(f"- `{f['id']}` ({f['family']}): {f['problem']}  \n  {f['rationale']}  \n  submitted: `{f['smiles'][:200]}`" + (f"  \n  reference: `{f['expected']['ref'][:120]}`" if "ref" in f["expected"] else ""))
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--engine", choices=["rdkit", "baseline"], default="rdkit")
    parser.add_argument("--split", choices=["dev", "eval", "all"], default="dev")
    parser.add_argument("--items", type=Path, default=DEFAULT_ITEMS)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    gate(args.split, args.freeze)
    items = [json.loads(line) for line in args.items.read_text(encoding="utf-8").splitlines() if line.strip()]
    write_outputs(to_markdown(run_challenge := run(make_engine(args.engine), items, args.split)), run_challenge, args.out)


if __name__ == "__main__":
    main()
