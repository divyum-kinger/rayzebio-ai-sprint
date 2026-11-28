"""The Stage 3 evaluation harness itself: helpers, the freeze gate, the baseline engine and tiny end-to-end runs.

These tests use a tiny synthetic dataset (no PR #8 data needed). The harness is Team A's evaluation tooling; nothing
here touches Rohan's registration code.
"""

import json
import math
from pathlib import Path

import pytest

pytest.importorskip("rdkit")

from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine  # noqa: E402
from app.chemistry.rdkit_engine.similarity import RdkitSimilarityIndex  # noqa: E402
from scripts import eval_common as ec  # noqa: E402
from scripts.baseline_engine import NaiveCanonicalEngine  # noqa: E402
from scripts.evaluate_challenge import check  # noqa: E402
from scripts.evaluate_engine import pair_scores, run as run_engine, stereo_kind  # noqa: E402
from scripts.evaluate_registration import (  # noqa: E402
    LabelOracleEngine,
    run_backend_and_teacher,
    run_free,
    stereo_kinds,
    summarise,
)
from scripts.evaluate_similarity import ordering_problems, ranking_quality  # noqa: E402

ENGINE = RdkitChemistryEngine()


def case(cid: str, group: str, smiles: str, decision: str, split: str = "dev", **extra) -> dict:
    return {"id": cid, "group": group, "smiles": smiles, "expected_decision": decision, "split": split, "parent": "x", **extra}


def tiny() -> ec.Dataset:
    cases = [
        case("c1", "duplicate", "NCC", "DUPLICATE"),
        case("c2", "salt", "CCN.Cl", "NEW_SALT_FORM", counterions={"CHLORIDE": 1}),
        case("c3", "stereo", "C[C@@H](N)C(=O)O", "NEW_PARENT"),
        case("c4", "invalid", "CCN.[Cu+2]", "REJECTED", reason_code="UNSUPPORTED_METAL"),
        case("c5", "isotope", "[13CH3]CCCO", "NEW_LABELLED_FORM", isotope="13C"),
        case("c6", "near-miss", "CCCN", "NEW_PARENT", split="eval"),
        case("c7", "invalid", "CC(", "REJECTED", split="eval"),
    ]
    return ec.Dataset(cases, ["CCN", "C[C@H](N)C(=O)O", "CCCCO"], [], {"ref": None})


# ===== statistics ============================================================================


def test_wilson_interval_basics() -> None:
    lo, hi = ec.wilson(84, 84)
    assert math.isclose(hi, 1.0) and 0.95 < lo < 0.97  # 84/84 does not prove 100%
    lo, hi = ec.wilson(0, 10)
    assert math.isclose(lo, 0.0, abs_tol=1e-12) and 0.25 < hi < 0.30
    assert ec.wilson(0, 0) == (0.0, 1.0)
    lo, hi = ec.wilson(50, 100)
    assert math.isclose((lo + hi) / 2, 0.5, abs_tol=0.01)


def test_rate_formats_counts_and_interval() -> None:
    assert ec.rate(26, 26).startswith("26/26 = 1.000 [0.8")
    assert "0 cases" in ec.rate(0, 0)


def test_percentile_uses_nearest_rank() -> None:
    values = [float(i) for i in range(1, 101)]
    assert ec.percentile(values, 50) in (50.0, 51.0) and ec.percentile(values, 95) in (95.0, 96.0) and ec.percentile(values, 100) == 100.0


# ===== oracle and label expectations ===============================================================


def test_oracle_parent_strips_fragments_isotopes_and_charge() -> None:
    assert ec.oracle_parent("CC(=O)[O-].[Na+]") == ec.oracle_parent("CC(=O)O")
    assert ec.oracle_parent("[13CH3]CCO") == ec.oracle_parent("CCCO")
    assert ec.oracle_parent("CCN.Cl") == ec.oracle_parent("CCN")
    assert ec.oracle_parent("CC(") is None


def test_label_expectations() -> None:
    assert ec.expected_components(case("a", "isotope", "x", "NEW_LABELLED_FORM", isotope="13C"))[2] == {("C", 13): 1}
    assert ec.expected_form_type(case("a", "labelled", "x", "NEW_LABELLED_FORM", metal={"element": "Lu", "mass_number": 177})) == "LABELLED"
    assert ec.expected_form_type(case("a", "salt", "x", "NEW_SALT_FORM", counterions={"TFA": 1})) == "SALT"
    assert ec.expected_form_type(case("a", "duplicate", "x", "DUPLICATE")) == "BASE"
    assert ec.expected_rejection_code(case("a", "invalid", "x", "REJECTED")) == "INVALID_STRUCTURE"
    assert ec.expected_rejection_code(case("a", "invalid", "x", "REJECTED", reason_code="UNKNOWN_FRAGMENT")) == "UNKNOWN_FRAGMENT"
    with pytest.raises(ValueError):
        ec.expected_components(case("a", "isotope", "x", "NEW_LABELLED_FORM", isotope="carbon-13"))


def test_components_are_checked_only_where_labelled() -> None:
    stereo_hcl = case("c", "stereo", "C[C@H](N)C(=O)O.Cl", "NEW_PARENT")  # PR #8 gives no counterions here (e.g. c017)
    assert not ec.components_labelled(stereo_hcl)
    assert ec.engine_check(stereo_hcl, ENGINE.analyse(stereo_hcl["smiles"]), ec.oracle_parent(stereo_hcl["smiles"])) == {}
    salt = case("s", "salt", "CCN.Cl", "NEW_SALT_FORM", counterions={"CHLORIDE": 1})
    assert ec.components_labelled(salt)


def test_engine_check_reports_each_aspect() -> None:
    salt = case("s", "salt", "CCN.Cl", "NEW_SALT_FORM", counterions={"CHLORIDE": 1})
    assert ec.engine_check(salt, ENGINE.analyse("CCN.Cl"), ec.oracle_parent("CCN.Cl")) == {}
    wrong = ec.engine_check(salt, NaiveCanonicalEngine().analyse("CCN.Cl"), ec.oracle_parent("CCN.Cl"))
    assert {"parent", "counterions", "form_type"} <= set(wrong)
    invalid = case("i", "invalid", "CCN.[Cu+2]", "REJECTED", reason_code="UNSUPPORTED_METAL")
    assert ec.engine_check(invalid, ENGINE.analyse(invalid["smiles"]), None) == {}
    assert "rejection" in ec.engine_check(invalid, NaiveCanonicalEngine().analyse(invalid["smiles"]), None)
    assert "rejection" in ec.engine_check(salt, ENGINE.analyse("CC("), None)


def test_redraws_are_fixed_by_seed_and_describe_the_same_molecule() -> None:
    first = ec.redraws("CC(=O)Nc1ccc(O)cc1", 5, 42)
    assert first == ec.redraws("CC(=O)Nc1ccc(O)cc1", 5, 42)
    assert all(ec.oracle_parent(s) == ec.oracle_parent("CC(=O)Nc1ccc(O)cc1") for s in first)


# ===== freeze gate =====================================================================================


def test_dev_needs_no_freeze_but_eval_does(tmp_path: Path) -> None:
    assert ec.gate("dev", None) is None
    with pytest.raises(SystemExit):
        ec.gate("eval", None)
    with pytest.raises(SystemExit):
        ec.gate("all", tmp_path / "missing.json")


def test_freeze_blocks_eval_when_the_system_under_test_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sut = tmp_path / "engine.py"
    sut.write_text("VERSION = 1\n", encoding="utf-8")
    monkeypatch.setattr(ec, "sut_files", lambda: [sut])
    monkeypatch.setattr(ec, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(ec, "current_configuration", lambda: {"morgan": {"radius": 2}})
    files = ec.hash_files([sut])
    freeze = tmp_path / "freeze.json"
    freeze.write_text(json.dumps({"system_under_test": {"files": files, "digest": ec.digest(files)}, "configuration": {"morgan": {"radius": 2}}}), encoding="utf-8")

    assert ec.gate("eval", freeze) is not None  # unchanged: allowed
    sut.write_text("VERSION = 2\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="changed after the freeze"):
        ec.gate("eval", freeze)
    sut.write_text("VERSION = 1\n", encoding="utf-8")
    monkeypatch.setattr(ec, "current_configuration", lambda: {"morgan": {"radius": 3}})
    with pytest.raises(SystemExit, match="configuration differs"):
        ec.gate("eval", freeze)


def test_freeze_verifier_ignores_line_endings_but_not_content(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A Windows (CRLF) freeze must verify on a Linux (LF) checkout, and the reverse; a real edit must still be caught."""
    sut = tmp_path / "engine.py"
    sut.write_bytes(b"A = 1\r\nB = 2\r\n")  # frozen on Windows
    monkeypatch.setattr(ec, "sut_files", lambda: [sut])
    monkeypatch.setattr(ec, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(ec, "current_configuration", lambda: {"k": 1})
    files = ec.hash_files([sut])
    freeze = tmp_path / "freeze.json"
    freeze.write_text(json.dumps({"system_under_test": {"files": files, "digest": ec.digest(files)}, "configuration": {"k": 1}}), encoding="utf-8")
    assert ec.gate("eval", freeze) is not None
    sut.write_bytes(b"A = 1\nB = 2\n")  # the same text checked out on Linux
    assert ec.gate("eval", freeze) is not None
    sut.write_bytes(b"A = 1\nB = 3\n")  # a real change
    with pytest.raises(SystemExit, match="changed after the freeze"):
        ec.gate("eval", freeze)


def test_matches_frozen_accepts_either_line_ending_form(tmp_path: Path) -> None:
    path = tmp_path / "f.txt"
    path.write_bytes(b"x\ny\n")
    for content in (b"x\ny\n", b"x\r\ny\r\n"):
        path.write_bytes(content)
        assert ec.matches_frozen(path, ec.sha256_text("x\ny\n")) and ec.matches_frozen(path, ec.sha256_text("x\r\ny\r\n"))
    path.write_bytes(b"x\ny2\n")
    assert not ec.matches_frozen(path, ec.sha256_text("x\ny\n"))


def test_freeze_covers_the_application_pins_and_schema() -> None:
    names = {p.name for p in ec.sut_files()}
    assert {"engine.py", "similarity.py", "registration.py", "requirements.txt", "compound.schema.json", "interface.py"} <= names


def test_default_data_location_is_the_repository_directory_and_data_dir_overrides_it(tmp_path: Path) -> None:
    assert ec.DEFAULT_DATA_DIR == ec.REPO_ROOT / "data" / "compound-registrar"
    default = ec.load_dataset()
    assert default.source["dir"] == "data/compound-registrar" and default.source["ref"] is None and len(default.cases) == 400
    (tmp_path / "labelled.jsonl").write_text(json.dumps({"id": "c001", "group": "new", "smiles": "CCO", "expected_decision": "NEW_PARENT", "split": "dev"}) + "\n", encoding="utf-8")
    (tmp_path / "reference.smi").write_text("# header\nCCN\n", encoding="utf-8")
    (tmp_path / "reference_parents.csv").write_text("name,smiles\nethylamine,CCN\n", encoding="utf-8")
    override = ec.load_dataset(tmp_path)
    assert [c["id"] for c in override.cases] == ["c001"] and override.seed == ["CCN"] and override.source["ref"] is None


def test_select_splits() -> None:
    cases = tiny().cases
    assert {c["id"] for c in ec.select(cases, "eval")} == {"c6", "c7"}
    assert len(ec.select(cases, "all")) == len(cases)


# ===== baseline engine (documented behaviour) ============================================================


def test_baseline_keeps_everything_in_the_parent_and_never_classifies() -> None:
    base = NaiveCanonicalEngine()
    salt, plain = base.analyse("CCN.Cl"), base.analyse("CCN")
    assert salt.parent.canonical_smiles != plain.parent.canonical_smiles  # salts are different parents
    assert salt.form_type.value == "BASE" and salt.form_components.is_empty()
    assert base.analyse("CCN.[Cu+2]").valid  # unsupported metals are accepted
    assert not base.analyse("CC(").valid  # only unparseable input is rejected
    assert base.analyse("C[C@H](N)C(=O)O").parent != base.analyse("C[C@@H](N)C(=O)O").parent  # canonical SMILES keeps stereo
    assert base.analyse("[13CH3]CCO").parent.canonical_smiles != base.analyse("CCCO").parent.canonical_smiles


# ===== layer 1 =============================================================================================


def test_pair_scores() -> None:
    perfect = pair_scores([("a", "x"), ("a", "x"), ("b", "y")])
    assert perfect["precision"] == 1.0 and perfect["recall"] == 1.0
    split = pair_scores([("a", "x"), ("b", "x")])
    assert split["recall"] == 0.0 and split["wrongly_split_pairs"] == 1
    merged = pair_scores([("a", "x"), ("a", "y")])
    assert merged["precision"] == 0.0 and merged["wrongly_merged_pairs"] == 1


def test_stereo_kind_distinguishes_r_s_from_e_z() -> None:
    assert stereo_kind("C[C@H](N)C(=O)O", "C[C@@H](N)C(=O)O") == "R/S"
    assert stereo_kind("C/C=C/C", r"C/C=C\C") == "E/Z"
    assert stereo_kind("C[C@H](N)/C=C/C", r"C[C@@H](N)/C=C\C") == "R/S+E/Z"


def test_engine_layer_on_a_tiny_dataset() -> None:
    result = run_engine(ENGINE, tiny(), "all")
    assert result["counts"] == {"labelled_cases": 7, "seed_parents": 3}
    assert result["rejection"]["cases"] == 2 and result["rejection"]["correct_code_and_reason"] == 2
    assert result["failures"] == []
    assert result["pairs_vs_oracle"]["precision"] == 1.0 and result["pairs_vs_oracle"]["recall"] == 1.0
    assert result["isotope"] == {"cases": 1, "parent_equals_unlabelled": 1}
    [stereo] = result["stereo"]
    assert stereo["kind"] == "R/S" and stereo["merged"] is False and stereo["key_ok"] is True
    dev = run_engine(ENGINE, tiny(), "dev")
    assert dev["counts"]["labelled_cases"] == 5


def test_engine_layer_exposes_the_baseline_failures() -> None:
    result = run_engine(NaiveCanonicalEngine(), tiny(), "all")
    aspects = {f["aspect"] for f in result["failures"]}
    assert {"counterions", "form_type", "rejection", "isotopes"} <= aspects


# ===== layer 2 ===============================================================================================


def test_registration_layer_free_running_and_teacher_forced(tmp_path: Path) -> None:
    dataset = tiny()
    free = run_free(ENGINE, dataset, tmp_path)
    assert [o.decision for o in free] == ["DUPLICATE", "NEW_SALT_FORM", "NEW_PARENT", "REJECTED", "NEW_LABELLED_FORM", "NEW_PARENT", "REJECTED"]
    assert all(o.repeat_same for o in free if o.registration_id)

    oracle = LabelOracleEngine(dataset, RdkitChemistryEngine())
    backend, forced = run_backend_and_teacher(ENGINE, oracle, dataset, tmp_path, teacher=True)
    assert [o.decision for o in backend] == [o.decision for o in forced] == [o.decision for o in free]

    summary = summarise(free, {c["id"] for c in ec.select(dataset.cases, "dev")}, {}, stereo_kinds(dataset))
    assert summary["metrics"]["cases"] == 5 and summary["metrics"]["duplicate_precision"] == 1.0
    assert summary["stereo_wrongly_merged_by_kind"] == {"R/S": {"cases": 1, "wrongly_merged": 0}}


def test_registration_layer_places_a_baseline_failure_on_the_engine(tmp_path: Path) -> None:
    dataset = tiny()
    baseline = NaiveCanonicalEngine()
    free = run_free(baseline, dataset, tmp_path)
    problems = {c["id"]: ec.engine_check(c, baseline.analyse(c["smiles"]), ec.oracle_parent(c["smiles"]) if c["expected_decision"] != "REJECTED" else None) for c in dataset.cases}
    summary = summarise(free, {c["id"] for c in dataset.cases}, problems, stereo_kinds(dataset))
    salt_failure = next(f for f in summary["failures"] if f["id"] == "c2")
    assert (salt_failure["expected"], salt_failure["got"]) == ("NEW_SALT_FORM", "NEW_PARENT")
    assert isinstance(salt_failure["engine_check"], dict) and "parent" in salt_failure["engine_check"]


# ===== layer 3 ===============================================================================================


def test_ordering_checker_catches_each_rule() -> None:
    from app.chemistry.interface import Neighbour

    good = [Neighbour("RZ-000001", "C", 1.0), Neighbour("RZ-000002", "C", 0.5)]
    assert ordering_problems(good) == []
    assert ordering_problems(list(reversed(good)))
    assert ordering_problems([Neighbour("RZ-000001", "C", 1.5)])
    assert ordering_problems([Neighbour("RZ-000001", "C", 0.123456)])
    assert ordering_problems([Neighbour("RZ-000002", "C", 0.5), Neighbour("RZ-000001", "C", 0.5)])


def test_ranking_quality_on_a_tiny_dataset() -> None:
    dataset = tiny()
    result = ranking_quality("rdkit", dataset, "all", ENGINE)
    assert result["exact"]["cases"] >= 3 and result["exact"]["rank1_score_1"] == result["exact"]["cases"]
    assert result["stereo"] == {"cases": 1, "relative_in_top10_and_not_1": 1, "relative_rank1": 1}
    assert result["ordering_violations"] == [] and result["direct_computation_mismatches"] == []


# ===== challenge items =========================================================================================


@pytest.mark.parametrize(
    ("expected", "smiles", "ok"),
    [
        ({"kind": "same_parent", "ref": "CCN"}, "NCC", True),
        ({"kind": "same_parent", "ref": "CCN"}, "CCO", False),
        ({"kind": "different_parent_same_stereo_key", "ref": "C[C@H](N)C(=O)O"}, "C[C@@H](N)C(=O)O", True),
        ({"kind": "different_parent_same_stereo_key", "ref": "C[C@H](N)C(=O)O"}, "C[C@H](N)C(=O)O", False),
        ({"kind": "reject", "code": "UNKNOWN_FRAGMENT"}, "CCN.CCO", True),
        ({"kind": "reject", "code": "UNKNOWN_FRAGMENT"}, "CCN", False),
        ({"kind": "same_form", "ref": "[13CH3]N(C)C(=O)C"}, "CN([13CH3])C(=O)C", True),
        ({"kind": "different_form_same_parent", "ref": "CC(=O)Nc1ccc(O)cc1"}, "[13CH3]C(=O)Nc1ccc(O)cc1", True),
        ({"kind": "components", "ref": "CCN", "counterions": {"CHLORIDE": 1}, "form_type": "SALT"}, "CCN.Cl", True),
        ({"kind": "components", "ref": "CCN", "counterions": {"TFA": 1}, "form_type": "SALT"}, "CCN.Cl", False),
        ({"kind": "components", "ref": "CCN", "isotopes": {"C13": 1}, "form_type": "LABELLED"}, "[13CH3]CN", True),
    ],
)
def test_challenge_relations(expected: dict, smiles: str, ok: bool) -> None:
    item = {"id": "x", "family": "t", "basis": "independent", "smiles": smiles, "expected": expected, "rationale": ""}
    assert (check(item, ENGINE) is None) == ok


def test_known_limitation_is_reported_as_a_miss_not_hidden() -> None:
    item = {"id": "x", "family": "limit_tautomer", "basis": "limitation", "smiles": "CC(O)=N", "expected": {"kind": "same_parent", "ref": "CC(N)=O"}, "rationale": ""}
    assert check(item, ENGINE) is not None


def test_label_oracle_engine_uses_labels_for_components_and_rejections() -> None:
    dataset = tiny()
    oracle = LabelOracleEngine(dataset, RdkitChemistryEngine())
    assert oracle.analyse("CCN.Cl").form_type.value == "SALT"
    assert oracle.analyse("CCN.[Cu+2]").errors[0].code.value == "UNSUPPORTED_METAL"
    assert oracle.analyse("[13CH3]CCCO").form_components.isotope_labels[0].mass_number == 13
    assert oracle.analyse("CCN").parent == RdkitChemistryEngine().analyse("CCN").parent


def test_index_used_by_the_harness_is_the_approved_configuration() -> None:
    assert ec.current_configuration()["morgan"] == {"radius": 2, "fp_size": 2048, "include_chirality": True, "similarity": "Tanimoto"}
    assert RdkitSimilarityIndex.version == ec.current_configuration()["index_version"]


def test_challenge_generator_is_reproducible_and_labels_every_item_with_its_basis() -> None:
    from scripts.generate_challenge import Builder

    seeds = ["C[C@H](N)C(=O)O", "CC(=O)Nc1ccc(O)cc1", "OC[C@H](O)[C@@H](O)CO", "C/C=C/C(=O)O", "CC(C)Cc1ccc(cc1)C(C)C(=O)O", "Cn1cnc2c1c(=O)n(C)c(=O)n2C"]
    first, second = Builder(7, seeds).build(), Builder(7, seeds).build()
    assert first == second and first
    assert {i["basis"] for i in first} <= {"independent", "consistency", "limitation"}
    assert all(i["split"] in ("dev", "eval") and i["expected"]["kind"] for i in first)
    assert len({i["id"] for i in first}) == len(first)
    assert Builder(8, seeds).build() != first


def test_similarity_report_adds_tie_group_rank_mrr_and_collision_examples() -> None:
    from scripts.evaluate_similarity import fingerprint_collisions

    result = ranking_quality("rdkit", tiny(), "all", ENGINE)["exact"]
    assert result["in_top_tie_group"] == result["cases"] and result["mrr"] == 1.0 and result["rank_counts"] == {"1": result["cases"]}
    assert result["tie_group_larger_than_one"] == 0 and result["not_rank1_examples"] == []
    # DOTA and DO3A (constitutional) and flat versus specified omeprazole (stereo-only) share fingerprints
    dota, do3a = "O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC1", "O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CC1"
    flat_s, spec_s = "COc1ccc2nc(S(=O)Cc3ncc(C)c(OC)c3C)[nH]c2c1", "COc1ccc2nc([S@@](=O)Cc3ncc(C)c(OC)c3C)[nH]c2c1"
    found = fingerprint_collisions("t", [dota, do3a, flat_s, spec_s, "CCO"])
    assert (found["collision_groups"], found["constitutional_groups"], found["stereo_only_groups"]) == (2, 1, 1)
    assert sorted(found["constitutional_examples"][0]) == sorted([dota, do3a])


def test_registration_latency_benchmark_runs_on_a_small_registry(tmp_path: Path) -> None:
    from scripts.benchmark_registration import run as run_benchmark

    padded = tmp_path / "padded.smi"
    padded.write_text("\n".join(["CCN", "CCCN", "CCCCN", "c1ccccc1O", "CC(=O)O", "CCO", "CCCO", "CCCCO", "CCCCCO", "CCCCCCO", "CCCCCCCO", "CCCCCCCCO"]) + "\n", encoding="utf-8")
    result = run_benchmark(tiny(), 12, None, padded)
    assert result["registry_size"] == 11 == result["index_size"]  # acetic acid alone is rejected (no ligand)
    assert result["labelled_cases_at_10k"]["n"] == 7 and result["resubmissions_at_10k"]["n"] == 12
    assert set(result["labelled_cases_by_group"]) == {"duplicate", "salt", "stereo", "invalid", "isotope", "near-miss"}
