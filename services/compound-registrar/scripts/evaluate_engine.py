"""Layer 1: chemistry-engine correctness, with no registry and no backend.

Every case is analysed by the engine alone and compared with the PR #8 labels and an independent oracle:
rejection and reason code, parent identity, counterions, metal, isotope labels, form type, stereo relatives,
atom-order invariance and parent fixed point. Pair precision and recall of "same parent" are scored against
the oracle classes and, as a second opinion, InChIKey classes. No registration decision is involved.

    python -m scripts.evaluate_engine --engine rdkit --split dev
    python -m scripts.evaluate_engine --engine rdkit --split eval --freeze ../../docs/compound-registrar/evaluation-freeze.json
    python -m scripts.evaluate_engine --engine baseline --split dev

Dev results are always available. Anything including the eval split needs a valid freeze record.
"""

import argparse
import zlib
from collections import Counter, defaultdict
from itertools import groupby
from pathlib import Path
from typing import Any

from rdkit import Chem, rdBase

from scripts.eval_common import (
    INTERNAL_TARGETS,
    INVARIANCE_REDRAWS,
    REDRAW_SEED,
    Dataset,
    components_labelled,
    engine_check,
    gate,
    inchikey,
    load_dataset,
    markdown_table,
    oracle_parent,
    rate,
    redraws,
    select,
    write_outputs,
)


def make_engine(name: str) -> Any:
    if name == "rdkit":
        from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine

        return RdkitChemistryEngine()
    if name == "baseline":
        from scripts.baseline_engine import NaiveCanonicalEngine

        return NaiveCanonicalEngine()
    raise SystemExit("--engine must be rdkit or baseline")


def stereo_kind(a: str, b: str) -> str:
    """How two parents of the same constitution differ: R/S, E/Z, both, or none (reporting only)."""
    ma, mb = Chem.MolFromSmiles(a), Chem.MolFromSmiles(b)
    if ma is None or mb is None:
        return "unknown"
    match = mb.GetSubstructMatch(ma)  # constitution only: chirality is not used for matching
    if not match or len(match) != ma.GetNumAtoms():
        return "unknown"
    for mol in (ma, mb):
        Chem.AssignStereochemistry(mol, cleanIt=True, force=True)
    rs = any(
        ma.GetAtomWithIdx(i).GetPropsAsDict().get("_CIPCode") != mb.GetAtomWithIdx(match[i]).GetPropsAsDict().get("_CIPCode")
        for i in range(ma.GetNumAtoms())
    )
    ez = False
    for bond in ma.GetBonds():
        if bond.GetBondType() != Chem.BondType.DOUBLE:
            continue
        other = mb.GetBondBetweenAtoms(match[bond.GetBeginAtomIdx()], match[bond.GetEndAtomIdx()])
        if other is not None and bond.GetStereo() != other.GetStereo():
            ez = True
    return {(True, False): "R/S", (False, True): "E/Z", (True, True): "R/S+E/Z", (False, False): "none"}[(rs, ez)]


def flat(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles)
    Chem.RemoveStereochemistry(mol)
    return Chem.MolToSmiles(mol, isomericSmiles=False)


def pairs(n: int) -> int:
    return n * (n - 1) // 2


def pair_scores(items: list[tuple[str, str]]) -> dict[str, Any]:
    """Pair precision/recall of the engine's grouping (first of each tuple) against reference classes (second)."""
    engine_groups = Counter(e for e, _ in items)
    ref_groups = Counter(r for _, r in items)
    both = Counter(items)
    engine_pairs = sum(pairs(n) for n in engine_groups.values())
    ref_pairs = sum(pairs(n) for n in ref_groups.values())
    agree = sum(pairs(n) for n in both.values())
    return {
        "items": len(items),
        "engine_same_pairs": engine_pairs,
        "reference_same_pairs": ref_pairs,
        "agreeing_pairs": agree,
        "wrongly_merged_pairs": engine_pairs - agree,
        "wrongly_split_pairs": ref_pairs - agree,
        "precision": agree / engine_pairs if engine_pairs else None,
        "recall": agree / ref_pairs if ref_pairs else None,
    }


def run(engine: Any, dataset: Dataset, split: str) -> dict[str, Any]:
    chosen_ids = {c["id"] for c in select(dataset.cases, split)}
    seeds = [{"id": f"seed-{i:03d}", "group": "seed", "smiles": s, "expected_decision": "NEW_PARENT", "split": "seed"} for i, s in enumerate(dataset.seed)]
    ordered = seeds + dataset.cases  # the oracle registry always follows the whole label sequence
    results: dict[str, dict[str, Any]] = {}
    registry: dict[str, str] = {}  # oracle parent -> id of the first item that introduced it
    flats: dict[str, list[str]] = defaultdict(list)  # flat key -> oracle parents seen so far
    failures: list[dict[str, Any]] = []
    stereo_rows: list[dict[str, Any]] = []

    for case in ordered:
        in_scope = case["split"] == "seed" or case["id"] in chosen_ids
        analysis = engine.analyse(case["smiles"])
        oracle = oracle_parent(case["smiles"]) if case["expected_decision"] != "REJECTED" else None
        problems = engine_check(case, analysis, oracle)
        results[case["id"]] = {"case": case, "analysis": analysis, "oracle": oracle, "problems": problems}

        # stereo: relatives are looked up in the oracle registry as it stood before this case
        if case["group"] == "stereo" and in_scope and oracle is not None:
            relatives = [p for p in flats.get(flat(oracle), []) if p != oracle]
            row = {"id": case["id"], "relatives": len(relatives), "kind": stereo_kind(oracle, relatives[0]) if relatives else "no relative", "merged": None, "key_ok": None}
            if relatives and analysis.valid:
                rel_analyses = [results[registry[p]]["analysis"] for p in relatives]
                row["merged"] = any(a.valid and a.parent.canonical_smiles == analysis.parent.canonical_smiles for a in rel_analyses)
                row["key_ok"] = all(a.valid and a.stereo_key == analysis.stereo_key for a in rel_analyses)
            stereo_rows.append(row)
        if oracle is not None:
            registry.setdefault(oracle, case["id"])
            if oracle not in flats[flat(oracle)]:
                flats[flat(oracle)].append(oracle)

    scoped = [r for r in results.values() if r["case"]["split"] == "seed" or r["case"]["id"] in chosen_ids]
    labelled = [r for r in scoped if r["case"]["split"] != "seed"]

    # invariance and fixed point (valid items only)
    invariance_checked = invariance_failed = fixed_checked = fixed_failed = 0
    for r in scoped:
        a = r["analysis"]
        if not a.valid:
            continue
        base = a.model_dump(mode="json", exclude={"submitted_smiles"})
        for i, redrawn in enumerate(redraws(r["case"]["smiles"], INVARIANCE_REDRAWS, REDRAW_SEED + zlib.crc32(r["case"]["id"].encode()))):
            invariance_checked += 1
            again = engine.analyse(redrawn).model_dump(mode="json", exclude={"submitted_smiles"})
            if again != base:
                invariance_failed += 1
                failures.append({"aspect": "invariance", "id": r["case"]["id"], "group": r["case"]["group"], "smiles": redrawn, "message": "analysis changed when only the atom order changed"})
        fixed_checked += 1
        again = engine.analyse(a.parent.canonical_smiles)
        if not (again.valid and again.parent == a.parent and again.form_type.value == "BASE"):
            fixed_failed += 1
            failures.append({"aspect": "fixed_point", "id": r["case"]["id"], "group": r["case"]["group"], "smiles": a.parent.canonical_smiles, "message": "re-analysing the parent did not return the same parent as a BASE form"})

    for r in scoped:
        for aspect, message in r["problems"].items():
            failures.append({"aspect": aspect, "id": r["case"]["id"], "group": r["case"]["group"], "smiles": r["case"]["smiles"], "message": message})

    # aggregates
    rejected = [r for r in labelled if r["case"]["expected_decision"] == "REJECTED"]
    accepted = [r for r in labelled if r["case"]["expected_decision"] != "REJECTED"]
    code_ok = sum(1 for r in rejected if "rejection" not in r["problems"])
    false_reject = sum(1 for r in accepted if "rejection" in r["problems"])
    aspect_ok = {a: sum(1 for r in accepted if a not in r["problems"]) for a in ("parent", "counterions", "metal", "isotopes", "form_type")}
    comp_cases = [r for r in accepted if components_labelled(r["case"])]
    component_ok = sum(1 for r in comp_cases if not (set(r["problems"]) & {"counterions", "metal", "isotopes", "form_type", "rejection"}))
    iso = [r for r in accepted if r["case"]["group"] == "isotope"]
    iso_ok = sum(1 for r in iso if "parent" not in r["problems"] and "rejection" not in r["problems"])

    population = [(r["analysis"].parent.canonical_smiles, r["oracle"]) for r in scoped if r["analysis"].valid and r["oracle"]]
    inchi_population = [(r["analysis"].parent.canonical_smiles, inchikey(r["oracle"]) or "?") for r in scoped if r["analysis"].valid and r["oracle"]]
    by_group: dict[str, list[int]] = {}
    for r in labelled:
        g = by_group.setdefault(r["case"]["group"], [0, 0])
        g[0] += 1
        g[1] += not r["problems"]

    inchi_review: list[dict[str, Any]] = []
    classes: dict[str, set[str]] = defaultdict(set)
    for engine_parent, key in inchi_population:
        classes[key].add(engine_parent)
    for key, parents in classes.items():
        if len(parents) > 1:
            inchi_review.append({"inchikey": key, "engine_parents": sorted(parents), "note": "engine keeps these apart but InChI treats them as one structure (review: tautomer or flat/specified stereo?)"})

    return {
        "engine": engine.version,
        "split": split,
        "counts": {"labelled_cases": len(labelled), "seed_parents": len(scoped) - len(labelled)},
        "rejection": {"cases": len(rejected), "correct_code_and_reason": code_ok, "false_rejections": false_reject, "accepted_cases": len(accepted)},
        "aspect_ok": aspect_ok,
        "component_ok": component_ok,
        "component_cases": len(comp_cases),
        "isotope": {"cases": len(iso), "parent_equals_unlabelled": iso_ok},
        "pairs_vs_oracle": pair_scores(population),
        "pairs_vs_inchikey": pair_scores(inchi_population),
        "inchikey_review": inchi_review,
        "stereo": stereo_rows,
        "invariance": {"checked": invariance_checked, "failed": invariance_failed},
        "fixed_point": {"checked": fixed_checked, "failed": fixed_failed},
        "by_group": {g: {"cases": n, "fully_correct": k} for g, (n, k) in sorted(by_group.items())},
        "failures": failures,
    }


def to_markdown(r: dict[str, Any], max_examples: int = 12) -> str:
    rej, iso, inv, fix = r["rejection"], r["isotope"], r["invariance"], r["fixed_point"]
    n_acc = rej["accepted_cases"]
    st = r["stereo"]
    kinds = Counter(x["kind"] for x in st)
    lines = [
        f"# Layer 1: chemistry engine correctness (`{r['engine']}`, split: {r['split']})",
        "",
        f"{r['counts']['labelled_cases']} labelled cases plus {r['counts']['seed_parents']} seed parents. No registry or backend is involved.",
        "Oracle = PR #8's independent parent derivation (same team and library, so agreement shows consistency, not chemical truth).",
        "",
        "## Results",
        "",
        *markdown_table(
            ["Measure", "Result", "Internal target"],
            [
                ["Invalid cases rejected with the expected reason code", rate(rej["correct_code_and_reason"], rej["cases"]), "100%"],
                ["Valid cases wrongly rejected", f"{rej['false_rejections']} of {n_acc}", "0"],
                ["Components match labels, where labelled (counterions, metal, isotope, form type)", rate(r["component_ok"], r["component_cases"]), "100%"],
                ["Parent equals oracle parent", rate(r["aspect_ok"]["parent"], n_acc), "report"],
                ["Isotope cases: parent equals the unlabelled parent", rate(iso["parent_equals_unlabelled"], iso["cases"]), "100%"],
                ["Atom-order invariance (random redraws)", rate(inv["checked"] - inv["failed"], inv["checked"]), "100%"],
                ["Parent is a fixed point of the engine", rate(fix["checked"] - fix["failed"], fix["checked"]), "100%"],
                ["Stereo relatives kept as separate parents", rate(sum(1 for x in st if x["merged"] is False), sum(1 for x in st if x["merged"] is not None)), "100%"],
                ["Stereo relatives share a stereo_key", rate(sum(1 for x in st if x["key_ok"]), sum(1 for x in st if x["key_ok"] is not None)), "100%"],
            ],
        ),
        "",
        "## Pair precision and recall of \"same parent\"",
        "",
        *markdown_table(
            ["Reference", "Items", "Precision", "Recall", "Wrongly merged pairs", "Wrongly split pairs"],
            [
                [name, p["items"], "n/a" if p["precision"] is None else f"{p['precision']:.4f}", "n/a" if p["recall"] is None else f"{p['recall']:.4f}", p["wrongly_merged_pairs"], p["wrongly_split_pairs"]]
                for name, p in (("oracle", r["pairs_vs_oracle"]), ("InChIKey", r["pairs_vs_inchikey"]))
            ],
        ),
        "",
        f"Stereo cases by kind: {dict(kinds)}.",
        f"InChIKey review items (engine splits what InChI merges): {len(r['inchikey_review'])}.",
        "",
        "## By group (all aspects correct)",
        "",
        *markdown_table(["Group", "Cases", "Fully correct"], [[g, v["cases"], v["fully_correct"]] for g, v in r["by_group"].items()]),
        "",
        f"## Failures ({len(r['failures'])}; up to {max_examples} examples per aspect)",
        "",
    ]
    if not r["failures"]:
        lines.append("None.")
    shown = defaultdict(int)
    for f in sorted(r["failures"], key=lambda x: (x["aspect"], x["id"])):
        if shown[f["aspect"]] >= max_examples:
            continue
        shown[f["aspect"]] += 1
        lines.append(f"- **{f['aspect']}** `{f['id']}` ({f['group']}): {f['message']}  \n  submitted: `{f['smiles']}`")
    counts = Counter(f["aspect"] for f in r["failures"])
    if counts:
        lines += ["", "Failures by aspect: " + ", ".join(f"{a} {n}" for a, n in sorted(counts.items())) + "."]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--engine", choices=["rdkit", "baseline"], default="rdkit")
    parser.add_argument("--split", choices=["dev", "eval", "all"], default="dev")
    parser.add_argument("--freeze", type=Path, help="freeze record; required for eval/all")
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    gate(args.split, args.freeze)
    with rdBase.BlockLogs():
        result = run(make_engine(args.engine), load_dataset(args.data_dir), args.split)
    write_outputs(to_markdown(result), result, args.out)


if __name__ == "__main__":
    main()
