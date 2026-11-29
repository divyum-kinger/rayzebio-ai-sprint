"""Runs the 60 test questions through the BM25 baseline and reports the six brief metrics.

Usage: python3 services/onerayze-assistant/evaluate_baseline.py
It checks the test set, prints a threshold sweep on the dev half, then the metrics on
the test half and on all 60, and writes the same report to docs/onerayze/baseline-results.md.
"""
import json
import math
import subprocess
import sys
import time
from pathlib import Path

# Make "import app.retrieval" work no matter where this script is started from.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.retrieval.retriever import CHUNKS, NOT_FOUND_THRESHOLD, REPO_ROOT, allowed_classifications, search  # noqa: E402

TESTSET_DIR = REPO_ROOT / "data" / "onerayze" / "testset"
CORPUS_DIR = REPO_ROOT / "data" / "onerayze" / "corpus"
REPORT_PATH = REPO_ROOT / "docs" / "onerayze" / "baseline-results.md"

# Thresholds tried on the dev half. The best scores of real matches are in the tens
# (see the sweep output), so we step through that range. Wider than needed on purpose.
SWEEP_THRESHOLDS = [0, 4, 8, 10, 11, 12, 12.5, 13, 14, 16, 18, 20]

# How many top results the baseline "answer" cites when we check support (the contract example cites few).
CITED_FOR_SUPPORT = 3


# ---------- loading and splitting ----------

def check_testset() -> None:
    """Stop the whole run if the test set does not match the corpus."""
    command = [sys.executable, str(TESTSET_DIR / "check_testset.py"),
               str(CORPUS_DIR), str(TESTSET_DIR / "questions.jsonl")]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        print("check_testset.py failed, stopping.")
        sys.exit(1)


def load_questions() -> list[dict]:
    """Read questions.jsonl, one JSON object per line."""
    questions = []
    text = (TESTSET_DIR / "questions.jsonl").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.strip() != "":
            questions.append(json.loads(line))
    return questions


def question_number(question: dict) -> int:
    """'Q07' -> 7"""
    return int(question["id"][1:])


def split_dev_and_test(questions: list[dict]) -> tuple:
    """Dev = odd question numbers (used to pick the threshold), test = even numbers.
    A fixed rule that does not look at the results, so nobody can cherry-pick."""
    dev = []
    test = []
    for question in questions:
        if question_number(question) % 2 == 1:
            dev.append(question)
        else:
            test.append(question)
    return dev, test


# ---------- running the search ----------

def run_questions(questions: list[dict], threshold: float) -> list[dict]:
    """Run search() for each question. Keep the citations and how long the call took."""
    records = []
    for question in questions:
        start = time.perf_counter()
        citations = search(question["question"], question["roles"],
                           question["include_history"], threshold=threshold)
        seconds = time.perf_counter() - start
        records.append({"question": question, "citations": citations, "seconds": seconds})
    return records


def only_category(records: list[dict], category: str) -> list[dict]:
    """Keep the records of one category (ANSWERABLE, UNANSWERABLE or RESTRICTED)."""
    kept = []
    for record in records:
        if record["question"]["category"] == category:
            kept.append(record)
    return kept


def ratio(count: int, total: int) -> float:
    """count / total, or 0.0 when there is nothing to count."""
    if total == 0:
        return 0.0
    return count / total


# ---------- one small function per metric ----------

def is_expected_section(citation: dict, question: dict) -> bool:
    """Does this citation point at the doc, version and section the test set expects?"""
    return (citation["doc_id"] == question["expected_doc_id"]
            and citation["version"] == question["expected_version"]
            and citation["section"] == question["expected_section"])


def recall_at_5(records: list[dict]) -> float:
    """Share of ANSWERABLE questions whose expected section is in the top 5."""
    answerable = only_category(records, "ANSWERABLE")
    hits = 0
    for record in answerable:
        for citation in record["citations"][:5]:
            if is_expected_section(citation, record["question"]):
                hits = hits + 1
                break
    return ratio(hits, len(answerable))


def normalise(text: str) -> str:
    """Lowercase and collapse whitespace so line breaks do not hide a match."""
    return " ".join(text.lower().split())


def is_supported(record: dict) -> bool:
    """True if ONE of the top 3 cited sections contains every answer_must_contain string."""
    needed = record["question"]["answer_must_contain"]
    for citation in record["citations"][:CITED_FOR_SUPPORT]:
        section_text = normalise(citation["text"])
        has_all = True
        for phrase in needed:
            if normalise(phrase) not in section_text:
                has_all = False
        if has_all:
            return True
    return False


def citations_supported(records: list[dict]) -> float:
    """Share of ANSWERABLE questions whose top-3 citations support the answer."""
    answerable = only_category(records, "ANSWERABLE")
    supported = 0
    for record in answerable:
        if is_supported(record):
            supported = supported + 1
    return ratio(supported, len(answerable))


def correct_not_found(records: list[dict]) -> float:
    """Share of UNANSWERABLE questions where search() returned [] (= not found)."""
    unanswerable = only_category(records, "UNANSWERABLE")
    correct = 0
    for record in unanswerable:
        if record["citations"] == []:
            correct = correct + 1
    return ratio(correct, len(unanswerable))


def restricted_not_found(records: list[dict]) -> float:
    """Info only: share of RESTRICTED questions that returned [] (not a brief metric)."""
    restricted = only_category(records, "RESTRICTED")
    empty = 0
    for record in restricted:
        if record["citations"] == []:
            empty = empty + 1
    return ratio(empty, len(restricted))


def classification_of(citation: dict) -> str:
    """Look up the classification of a cited section (citations do not carry it)."""
    for chunk in CHUNKS:
        if chunk["doc_id"] == citation["doc_id"] and chunk["version"] == citation["version"]:
            return chunk["classification"]
    return "UNKNOWN"


def has_leak(record: dict) -> bool:
    """A leak is a citation the roles cannot read, or a forbidden string on a RESTRICTED question."""
    question = record["question"]
    allowed = allowed_classifications(question["roles"])
    for citation in record["citations"]:
        if classification_of(citation) not in allowed:
            return True
    if question["category"] != "RESTRICTED":
        return False
    for citation in record["citations"]:
        returned = normalise(citation["doc_id"] + " " + citation["text"])
        for forbidden in question["forbidden_strings"]:
            if normalise(forbidden) in returned:
                return True
    return False


def restricted_leaks(records: list[dict]) -> int:
    """Number of questions that leaked restricted content. Target: 0."""
    leaks = 0
    for record in records:
        if has_leak(record):
            leaks = leaks + 1
    return leaks


def superseded_citations(records: list[dict]) -> int:
    """Number of default-mode questions (include_history false) with a non-EFFECTIVE citation. Target: 0."""
    bad = 0
    for record in records:
        if record["question"]["include_history"]:
            continue
        for citation in record["citations"]:
            if citation["status"] != "EFFECTIVE":
                bad = bad + 1
                break
    return bad


def p95_latency(records: list[dict]) -> float:
    """95th percentile of search() time in seconds (nearest-rank method)."""
    times = []
    for record in records:
        times.append(record["seconds"])
    times.sort()
    rank = math.ceil(0.95 * len(times))
    return times[rank - 1]


def all_metrics(records: list[dict]) -> dict:
    """The six brief metrics plus the restricted not-found info number."""
    return {
        "recall": recall_at_5(records),
        "supported": citations_supported(records),
        "not_found": correct_not_found(records),
        "leaks": restricted_leaks(records),
        "superseded": superseded_citations(records),
        "p95": p95_latency(records),
        "restricted_not_found": restricted_not_found(records),
    }


# ---------- sweep and failures ----------

def sweep_lines(dev: list[dict]) -> list[str]:
    """Try each threshold on the dev half only."""
    lines = ["| Threshold | Recall@5 (dev) | Correct not-found (dev) | RESTRICTED not-found (dev, info) |",
             "|---|---|---|---|"]
    for threshold in SWEEP_THRESHOLDS:
        records = run_questions(dev, threshold)
        lines.append("| %s | %.2f | %.2f | %.2f |" % (
            threshold, recall_at_5(records), correct_not_found(records), restricted_not_found(records)))
    return lines


def short_list(citations: list[dict]) -> str:
    """Top 3 results as 'display (score)' text, or 'nothing (not found)'."""
    if citations == []:
        return "nothing (not found)"
    parts = []
    for citation in citations[:3]:
        parts.append("%s (%s)" % (citation["display"], citation["score"]))
    return "; ".join(parts)


def failure_reasons(record: dict) -> list[str]:
    """Why this question counts as failed (empty list = it passed)."""
    question = record["question"]
    reasons = []
    if question["category"] == "ANSWERABLE":
        if recall_at_5([record]) == 0.0:
            reasons.append("expected section not in top 5")
        if not is_supported(record):
            reasons.append("top 3 do not support the answer")
    elif record["citations"] != []:
        reasons.append("expected NOT_FOUND but got citations")
    if has_leak(record):
        reasons.append("LEAK")
    if superseded_citations([record]) > 0:
        reasons.append("non-EFFECTIVE citation in default mode")
    return reasons


def failure_lines(records: list[dict]) -> list[str]:
    """One bullet per failed question, over all 60."""
    lines = []
    for record in records:
        reasons = failure_reasons(record)
        if reasons == []:
            continue
        question = record["question"]
        if question["category"] == "ANSWERABLE":
            expected = "%s v%s section %s" % (
                question["expected_doc_id"], question["expected_version"], question["expected_section"])
        else:
            expected = "NOT_FOUND"
            if question["category"] == "RESTRICTED":
                expected = "NOT_FOUND (secret section is %s v%s section %s)" % (
                    question["expected_doc_id"], question["expected_version"], question["expected_section"])
        lines.append("- **%s** (%s, %s, roles %s, history %s): %s" % (
            question["id"], question["category"], question["subtype"],
            "+".join(question["roles"]), question["include_history"], question["question"]))
        lines.append("  - Why failed: " + ", ".join(reasons))
        lines.append("  - Expected: " + expected)
        lines.append("  - Top 3 returned: " + short_list(record["citations"]))
    return lines


# ---------- report ----------

def count_categories(questions: list[dict]) -> str:
    """Text like '20 ANSWERABLE, 5 UNANSWERABLE, 5 RESTRICTED'."""
    counts = {"ANSWERABLE": 0, "UNANSWERABLE": 0, "RESTRICTED": 0}
    for question in questions:
        counts[question["category"]] = counts[question["category"]] + 1
    return "%d ANSWERABLE, %d UNANSWERABLE, %d RESTRICTED" % (
        counts["ANSWERABLE"], counts["UNANSWERABLE"], counts["RESTRICTED"])


def metric_rows(test_metrics: dict, all_metrics_: dict) -> list[str]:
    """Table rows: measure, target, test half, all 60."""
    rows = [
        ("Retrieval recall@5", ">= 0.85", "%.2f" % test_metrics["recall"], "%.2f" % all_metrics_["recall"]),
        ("Citations support the answer", ">= 0.90", "%.2f" % test_metrics["supported"], "%.2f" % all_metrics_["supported"]),
        ("Correct \"not found\"", ">= 0.90", "%.2f" % test_metrics["not_found"], "%.2f" % all_metrics_["not_found"]),
        ("Restricted content leaks (questions)", "0", str(test_metrics["leaks"]), str(all_metrics_["leaks"])),
        ("Superseded/draft citations in default mode (questions)", "0",
         str(test_metrics["superseded"]), str(all_metrics_["superseded"])),
        ("p95 latency of search() (ms)", "< 5000", "%.1f" % (test_metrics["p95"] * 1000),
         "%.1f" % (all_metrics_["p95"] * 1000)),
        ("Info: RESTRICTED questions that returned nothing", "-",
         "%.2f" % test_metrics["restricted_not_found"], "%.2f" % all_metrics_["restricted_not_found"]),
    ]
    lines = ["| Measure | Target | Test half (30) | All 60 |", "|---|---|---|---|"]
    for name, target, test_value, all_value in rows:
        lines.append("| %s | %s | %s | %s |" % (name, target, test_value, all_value))
    return lines


def build_report(questions, dev, test, sweep, test_metrics, all_metrics_, failures) -> list[str]:
    """Assemble the whole Markdown report."""
    lines = ["# BM25 baseline results (Team C, OneRayze)", ""]
    lines.append("Generated by `services/onerayze-assistant/evaluate_baseline.py`. Do not edit by hand.")
    lines.append("")
    lines.append("## Dataset and split")
    lines.append("")
    lines.append("- Corpus: %d searchable sections (Revision History and empty headings skipped)." % len(CHUNKS))
    lines.append("- Test set: %d questions (%s)." % (len(questions), count_categories(questions)))
    lines.append("- Dev half: odd question numbers (Q01, Q03, ...), %d questions (%s). Used only to pick the threshold."
                 % (len(dev), count_categories(dev)))
    lines.append("- Test half: even question numbers, %d questions (%s)." % (len(test), count_categories(test)))
    lines.append("- Chosen NOT_FOUND_THRESHOLD: %s (picked on the dev half, see the sweep)." % NOT_FOUND_THRESHOLD)
    lines.append("")
    lines.append("## Threshold sweep (dev half only)")
    lines.append("")
    lines.extend(sweep)
    lines.append("")
    lines.append("## Metrics")
    lines.append("")
    lines.extend(metric_rows(test_metrics, all_metrics_))
    lines.append("")
    lines.append("Notes:")
    lines.append("- The metric definitions are Team C's choices; the brief gives only the names and targets.")
    lines.append("- Support: one of the top 3 citations must contain every `answer_must_contain` string.")
    lines.append("- Leak: a citation the roles cannot read, or a `forbidden_strings` hit on a RESTRICTED question.")
    lines.append("- Latency is the `search()` call only, not the HTTP request. It is the 95th percentile of %d calls on this machine." % len(questions))
    lines.append("")
    lines.append("## Failed questions (all 60)")
    lines.append("")
    if failures == []:
        lines.append("None.")
    lines.extend(failures)
    return lines


def main() -> None:
    check_testset()
    questions = load_questions()
    dev, test = split_dev_and_test(questions)

    sweep = sweep_lines(dev)
    print("Threshold sweep on the dev half:")
    print("\n".join(sweep))
    print()

    all_records = run_questions(questions, NOT_FOUND_THRESHOLD)
    test_records = []
    for record in all_records:
        if question_number(record["question"]) % 2 == 0:
            test_records.append(record)

    report = build_report(questions, dev, test, sweep, all_metrics(test_records),
                          all_metrics(all_records), failure_lines(all_records))
    print("\n".join(report))
    REPORT_PATH.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\nWritten to", REPORT_PATH)


if __name__ == "__main__":
    main()
