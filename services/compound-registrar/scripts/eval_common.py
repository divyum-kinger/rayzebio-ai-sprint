"""Shared helpers for the Stage 3 evaluation scripts (Team A).

Three layers are evaluated separately, each by its own script:
    evaluate_engine.py        chemistry engine only, no registry
    evaluate_registration.py  backend decisions, free-running and teacher-forced
    evaluate_similarity.py    similarity ranking and the 10,000-compound latency

This module holds what they share: loading the PR #8 data straight from its git branch (nothing is
merged), the independent parent oracle, per-case engine checks, Wilson intervals, and the freeze
record that stops anyone looking at eval-split results before the system under test is frozen.
"""

import hashlib
import json
import math
import platform
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SERVICE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SERVICE_ROOT.parents[1]
DATA_PATH = "data/compound-registrar"
DEFAULT_DATA_DIR = REPO_ROOT / "data" / "compound-registrar"  # PR #8 data, merged into main
DATA_REF = "origin/team-a/registrar-data"  # historical: where the Stage 3 data was read from before the merge; pass ref= to read a git ref

# Fixed in advance, before any eval-split result is looked at.
SPLITS = ("dev", "eval", "all")
INVARIANCE_REDRAWS = 5  # random atom-order redraws per valid case
REDRAW_SEED = 20261128
LATENCY_SEED = 7
LATENCY_QUERIES = 200
LATENCY_WARMUP = 10
TOP_K = 10
CHALLENGE_SEED = 20261201

# Internal targets (ours, not the brief's), fixed in advance.
INTERNAL_TARGETS = {
    "reason_code_accuracy": 1.0,
    "component_accuracy": 1.0,
    "atom_order_invariance": 1.0,
    "isotope_parent_equals_unlabelled": 1.0,
    "exact_parent_rank1": 0.99,
}


# ----- data ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Dataset:
    cases: list[dict]
    seed: list[str]
    parents: list[dict]
    source: dict[str, Any]


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True, encoding="utf-8").stdout


def _display(path: Path) -> str:
    """Repository-relative path when possible, so records do not contain a local absolute path."""
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def read_data_file(name: str, data_dir: Path | None, ref: str | None) -> str:
    if data_dir is not None:
        return (data_dir / name).read_text(encoding="utf-8")
    return _git("show", f"{ref}:{DATA_PATH}/{name}")


def load_dataset(data_dir: Path | None = None, ref: str | None = None) -> Dataset:
    """PR #8 data. Default: the repository's data/compound-registrar/. `data_dir` overrides it; `ref` reads a git ref instead."""
    if data_dir is None and ref is None:
        data_dir = DEFAULT_DATA_DIR
    labelled = read_data_file("labelled.jsonl", data_dir, ref)
    reference = read_data_file("reference.smi", data_dir, ref)
    parents_csv = read_data_file("reference_parents.csv", data_dir, ref)
    cases = [json.loads(line) for line in labelled.splitlines() if line.strip()]
    seed = [s.strip() for s in reference.splitlines() if s.strip() and not s.startswith("#")]
    import csv
    import io

    parents = list(csv.DictReader(io.StringIO(parents_csv)))
    source = {
        "ref": None if data_dir else ref,
        "commit": None if data_dir else _git("rev-parse", ref).strip(),
        "dir": _display(data_dir) if data_dir else None,
        "sha256": {
            "labelled.jsonl": sha256_text(labelled),
            "reference.smi": sha256_text(reference),
            "reference_parents.csv": sha256_text(parents_csv),
        },
    }
    return Dataset(cases, seed, parents, source)


def select(cases: list[dict], split: str) -> list[dict]:
    if split not in SPLITS:
        raise SystemExit(f"split must be one of {SPLITS}")
    return cases if split == "all" else [c for c in cases if c.get("split") == split]


# ----- statistics -----------------------------------------------------------------------------


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson 95% interval for k successes out of n."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def rate(k: int, n: int) -> str:
    if n == 0:
        return "n/a (0 cases)"
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {k / n:.3f} [{lo:.3f}, {hi:.3f}]"


def percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(pct / 100 * (len(ordered) - 1)))]


# ----- independent oracle -----------------------------------------------------------------------


def oracle_parent(smiles: str) -> str | None:
    """Parent derived the way PR #8's generate.py checks its labels (its `parent_key`).

    Largest fragment by heavy atoms, isotopes removed, neutralised, canonical isomeric SMILES.
    Independent of the engine's code, but written by the same team with the same library and the
    same rules, so agreement is evidence of consistency, not of chemical truth.
    """
    from rdkit import Chem, rdBase
    from rdkit.Chem.MolStandardize import rdMolStandardize

    with rdBase.BlockLogs():
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return None
        fragments = sorted(Chem.GetMolFrags(mol, asMols=True), key=lambda m: m.GetNumHeavyAtoms(), reverse=True)
        main = Chem.RWMol(fragments[0])
        for atom in main.GetAtoms():
            atom.SetIsotope(0)
        main = Chem.RemoveHs(main.GetMol())
        return Chem.MolToSmiles(rdMolStandardize.Uncharger().uncharge(main))


def inchikey(smiles: str) -> str | None:
    """Second oracle: InChIKey of a (parent) SMILES. Standard InChI merges some tautomers."""
    from rdkit import Chem, rdBase

    with rdBase.BlockLogs():
        mol = Chem.MolFromSmiles(smiles)
        return Chem.MolToInchiKey(mol) if mol is not None else None


def redraws(smiles: str, count: int, seed: int) -> list[str]:
    """Same molecule written with random atom orders (fixed seed)."""
    import random

    from rdkit import Chem, rdBase

    rng = random.Random(seed)
    mol = Chem.MolFromSmiles(smiles)
    out = []
    for _ in range(count):
        order = list(range(mol.GetNumAtoms()))
        rng.shuffle(order)
        with rdBase.BlockLogs():
            out.append(Chem.MolToSmiles(Chem.RenumberAtoms(mol, order), canonical=False))
    return out


# ----- expectations from the labels --------------------------------------------------------------

_ISOTOPE = re.compile(r"^(\d+)([A-Z][a-z]?)$")


def expected_rejection_code(case: dict) -> str:
    return case.get("reason_code") or "INVALID_STRUCTURE"  # PR #8 gives a code only for fragment and metal cases


def expected_components(case: dict) -> tuple[dict[str, int], tuple[str, int | None] | None, dict[tuple[str, int], int]]:
    counterions = dict(case.get("counterions") or {})
    metal = case.get("metal")
    isotope = case.get("isotope")
    isotopes: dict[tuple[str, int], int] = {}
    if isotope:
        match = _ISOTOPE.match(isotope)
        if not match:
            raise ValueError(f"unreadable isotope label {isotope!r} in case {case['id']}")
        isotopes[(match.group(2), int(match.group(1)))] = 1  # PR #8 labels one atom
    return counterions, ((metal["element"], metal["mass_number"]) if metal else None), isotopes


def components_labelled(case: dict) -> bool:
    """Do the labels say what the form components should be?

    PR #8 gives counterions, metal or isotope only for form cases and salt/labelled duplicates. Duplicate, near-miss,
    new and stereo cases carry none, and some stereo cases are submitted as HCl salts (e.g. c017), so for those the
    absence of a field means "not labelled", not "no components". Components are checked only where labelled.
    """
    return bool({"counterions", "metal", "isotope"} & case.keys()) or case["expected_decision"] in ("NEW_SALT_FORM", "NEW_LABELLED_FORM")


def expected_form_type(case: dict) -> str:
    counterions, metal, isotopes = expected_components(case)
    if metal or isotopes:
        return "LABELLED"
    return "SALT" if counterions else "BASE"


def analysis_components(analysis: Any) -> tuple[dict[str, int], tuple[str, int | None] | None, dict[tuple[str, int], int]]:
    fc = analysis.form_components
    counterions = {code.value: n for code, n in fc.counterions.items()}
    metal = (fc.metal.element.value, fc.metal.mass_number) if fc.metal else None
    isotopes: Counter[tuple[str, int]] = Counter()
    for label in fc.isotope_labels:
        isotopes[(label.element, label.mass_number)] += label.count
    return counterions, metal, dict(isotopes)


def engine_check(case: dict, analysis: Any, oracle: str | None) -> dict[str, str]:
    """Problems found comparing one engine analysis with the case's labels and the oracle: {aspect: message}.

    Aspects: rejection, parent, counterions, metal, isotopes, form_type. Empty dict = fine.
    """
    if case["expected_decision"] == "REJECTED":
        want = expected_rejection_code(case)
        if analysis.valid:
            return {"rejection": f"expected a rejection ({want}) but the structure was accepted"}
        got = analysis.errors[0].code.value
        if got != want:
            return {"rejection": f"rejected with {got}, expected {want}"}
        return {} if analysis.errors[0].message else {"rejection": "rejected without a reason"}
    if not analysis.valid:
        return {"rejection": f"wrongly rejected: {analysis.errors[0].code.value}: {analysis.errors[0].message[:100]}"}
    problems: dict[str, str] = {}
    if oracle is not None and analysis.parent.canonical_smiles != oracle:
        problems["parent"] = f"parent {analysis.parent.canonical_smiles[:80]} != oracle parent {oracle[:80]}"
    if not components_labelled(case):
        return problems
    got_c, got_m, got_i = analysis_components(analysis)
    want_c, want_m, want_i = expected_components(case)
    if got_c != want_c:
        problems["counterions"] = f"counterions {got_c} != expected {want_c}"
    if got_m != want_m:
        problems["metal"] = f"metal {got_m} != expected {want_m}"
    if got_i != want_i:
        problems["isotopes"] = f"isotopes {got_i} != expected {want_i}"
    if analysis.form_type.value != expected_form_type(case):
        problems["form_type"] = f"form type {analysis.form_type.value} != expected {expected_form_type(case)}"
    return problems


# ----- freeze record ------------------------------------------------------------------------------


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matches_frozen(path: Path, want: str) -> bool:
    """Does the file still match its frozen hash? Raw bytes, or the same text with LF or CRLF line endings.

    The freeze hashed a Windows checkout (CRLF); a Linux checkout of the same commit has LF. Only line endings may differ.
    """
    raw = path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    return want in {hashlib.sha256(variant).hexdigest() for variant in (raw, lf, lf.replace(b"\n", b"\r\n"))}


def sut_files() -> list[Path]:
    """The system under test: all application code, the pins and the contract schema."""
    files = [p for p in (SERVICE_ROOT / "app").rglob("*.py") if "__pycache__" not in p.parts]
    files += [SERVICE_ROOT / "requirements.txt", SERVICE_ROOT / "requirements-dev.txt", REPO_ROOT / "contracts" / "compound.schema.json"]
    return sorted(files)


def harness_files() -> list[Path]:
    return sorted(p for p in (SERVICE_ROOT / "scripts").glob("*.py"))


def hash_files(paths: list[Path]) -> dict[str, str]:
    return {p.relative_to(REPO_ROOT).as_posix(): sha256_file(p) for p in paths}


def digest(hashes: dict[str, str]) -> str:
    return sha256_text(json.dumps(hashes, sort_keys=True))


def environment() -> dict[str, str]:
    import rdkit

    return {"python": platform.python_version(), "rdkit": rdkit.__version__, "platform": platform.platform()}


def current_configuration() -> dict[str, Any]:
    from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine
    from app.chemistry.rdkit_engine.similarity import (
        FP_SIZE,
        INCLUDE_CHIRALITY,
        RADIUS,
        RdkitSimilarityIndex,
    )

    return {
        "engine_version": RdkitChemistryEngine.version,
        "index_version": RdkitSimilarityIndex.version,
        "morgan": {"radius": RADIUS, "fp_size": FP_SIZE, "include_chirality": INCLUDE_CHIRALITY, "similarity": "Tanimoto"},
        "parameters": {
            "invariance_redraws": INVARIANCE_REDRAWS,
            "redraw_seed": REDRAW_SEED,
            "latency_seed": LATENCY_SEED,
            "latency_queries": LATENCY_QUERIES,
            "latency_warmup": LATENCY_WARMUP,
            "top_k": TOP_K,
            "challenge_seed": CHALLENGE_SEED,
        },
        "internal_targets": INTERNAL_TARGETS,
    }


def build_freeze(dataset: Dataset) -> dict[str, Any]:
    """Everything needed to say exactly what was evaluated (no commit exists yet, so the tree state is recorded)."""
    sut = hash_files(sut_files())
    return {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git": {
            "head": _git("rev-parse", "HEAD").strip(),
            "branch": _git("branch", "--show-current").strip(),
            "status": _git("status", "--porcelain").splitlines(),
            "tracked_diff_sha256": sha256_text(_git("diff", "HEAD")),
        },
        "system_under_test": {"files": sut, "digest": digest(sut)},
        "harness_files_informational": hash_files(harness_files()),
        "environment": environment(),
        "configuration": current_configuration(),
        "data": dataset.source,
    }


def verify_freeze(path: Path | None) -> dict[str, Any]:
    """Stop unless the system under test is byte-identical to the frozen one."""
    if path is None or not path.exists():
        raise SystemExit(
            "eval-split results need a freeze record: run `python -m scripts.freeze_evaluation` first, then pass --freeze."
        )
    frozen = json.loads(path.read_text(encoding="utf-8"))
    frozen_files = frozen["system_under_test"]["files"]
    current = {p.relative_to(REPO_ROOT).as_posix(): p for p in sut_files()}
    changed = sorted(
        f for f in set(current) | set(frozen_files) if f not in current or f not in frozen_files or not matches_frozen(current[f], frozen_files[f])
    )
    if changed:
        raise SystemExit("the system under test changed after the freeze; refusing eval-split output. Changed: " + ", ".join(changed))
    if frozen["configuration"] != current_configuration():
        raise SystemExit("the evaluation configuration differs from the freeze record; refusing eval-split output")
    return frozen


def gate(split: str, freeze: Path | None) -> dict[str, Any] | None:
    """Dev results are always allowed; anything that includes the eval split needs a valid freeze."""
    return verify_freeze(freeze) if split in ("eval", "all") else None


def markdown_table(header: list[str], rows: list[list[Any]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(str(c).replace("|", "/") for c in row) + " |" for row in rows]
    return lines


def write_outputs(text: str, data: dict[str, Any], out: Path | None) -> None:
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        out.with_suffix(".json").write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    sys.stdout.write(text)
