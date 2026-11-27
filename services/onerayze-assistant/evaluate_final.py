"""Compares the BM25 baseline with the final system (hybrid search + LLM) on the 60 questions.

Usage: python3 services/onerayze-assistant/evaluate_final.py
Needs OPENROUTER_API_KEY and OPENROUTER_MODEL in the environment (the key is never printed).
It checks the test set, sweeps two settings on the dev half (no LLM), runs both systems,
prints the metrics and writes docs/onerayze/final-results.md.
"""
import datetime
import os
import sys
import time
from pathlib import Path

# Make "import app.retrieval" and "import evaluate_baseline" work from any start folder.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import evaluate_baseline as base  # noqa: E402
from app.retrieval.ask import ask_baseline, ask_final  # noqa: E402
from app.retrieval.embeddings import MODEL_NAME  # noqa: E402
from app.retrieval.hybrid import FINAL_SKIPPED_SECTIONS, hybrid_search  # noqa: E402
from app.retrieval.llm_answer import call_openrouter  # noqa: E402
from app.retrieval.retriever import CHUNKS, REPO_ROOT, allowed_classifications, search  # noqa: E402

REPORT_PATH = REPO_ROOT / "docs" / "onerayze" / "final-results.md"

# Settings tried on the dev half. Three weights from "more embeddings" to "more BM25",
# and six cutoffs from "no cutoff" to a strict one. The first run stopped at 0.35 (the
# top of the grid), so 0.45 and 0.55 were added to see where recall starts to drop.
SWEEP_WEIGHTS = [0.3, 0.5, 0.7]
SWEEP_MIN_COSINES = [0.0, 0.15, 0.25, 0.35, 0.45, 0.55]

# Used when several weights tie on dev recall: the middle value is the least extreme choice.
TIE_WEIGHT = 0.5

# LLM replies kept during one run, so the same prompt is never paid for twice.
# The prompt holds exactly the question and the found sections, so the prompt is the same
# key as "(question, the cited sections)".
REPLY_CACHE = {}


# ---------- the dev sweep (no LLM) ----------

def sweep_dev(dev: list[dict]) -> list[dict]:
    """For each (weight, cutoff): dev recall@5 and the share of UNANSWERABLE questions cut off."""
    rows = []
    for weight in SWEEP_WEIGHTS:
        for min_cosine in SWEEP_MIN_COSINES:
            records = []
            for question in dev:
                found = hybrid_search(question["question"], question["roles"], question["include_history"],
                                      bm25_weight=weight, min_cosine=min_cosine)
                records.append({"question": question, "citations": found})
            rows.append({
                "weight": weight,
                "min_cosine": min_cosine,
                "recall": base.recall_at_5(records),
                "cut_off": base.correct_not_found(records),
            })
    return rows


def find_row(rows: list[dict], weight: float, min_cosine: float) -> dict:
    """The sweep row for one pair of settings."""
    for row in rows:
        if row["weight"] == weight and row["min_cosine"] == min_cosine:
            return row
    return None


def choose_weight(rows: list[dict]) -> float:
    """Weight with the best dev recall@5 with no cutoff (cutoff 0.0). Ties go to TIE_WEIGHT."""
    best = 0.0
    for weight in SWEEP_WEIGHTS:
        recall = find_row(rows, weight, 0.0)["recall"]
        if recall > best:
            best = recall
    tied = []
    for weight in SWEEP_WEIGHTS:
        if find_row(rows, weight, 0.0)["recall"] == best:
            tied.append(weight)
    if TIE_WEIGHT in tied:
        return TIE_WEIGHT
    return tied[0]


def choose_min_cosine(rows: list[dict], weight: float) -> float:
    """Highest cutoff that keeps dev recall@5 as high as with no cutoff."""
    best_recall = find_row(rows, weight, 0.0)["recall"]
    chosen = 0.0
    for min_cosine in SWEEP_MIN_COSINES:
        if find_row(rows, weight, min_cosine)["recall"] == best_recall:
            chosen = min_cosine
    return chosen


def sweep_lines(rows: list[dict]) -> list[str]:
    """The sweep as a Markdown table."""
    lines = ["| BM25 weight | Min cosine | Recall@5 (dev) | UNANSWERABLE cut off by min cosine (dev) |",
             "|---|---|---|---|"]
    for row in rows:
        lines.append("| %s | %s | %.2f | %.2f |" % (row["weight"], row["min_cosine"], row["recall"], row["cut_off"]))
    return lines


# ---------- running both systems ----------

def check_environment() -> str:
    """Stop with a clear message if the key or model id is missing. Returns the model id."""
    missing = []
    for name in ["OPENROUTER_API_KEY", "OPENROUTER_MODEL"]:
        if os.environ.get(name, "") == "":
            missing.append(name)
    if len(missing) > 0:
        print("Missing environment variable(s): " + ", ".join(missing))
        print("Set them in your shell first (the key is never printed), then run this again.")
        sys.exit(1)
    return os.environ["OPENROUTER_MODEL"]


def cached_call_llm(prompt: str) -> str:
    """The real LLM call, but a prompt that was already sent in this run is answered from memory."""
    if prompt not in REPLY_CACHE:
        REPLY_CACHE[prompt] = call_openrouter(prompt)
    return REPLY_CACHE[prompt]


def run_baseline(questions: list[dict]) -> list[dict]:
    """ask_baseline() for each question, timed; plus the plain top 5 of search() for recall."""
    records = []
    for question in questions:
        start = time.perf_counter()
        result = ask_baseline(question["question"], question["roles"], question["include_history"])
        seconds = time.perf_counter() - start
        retrieved = search(question["question"], question["roles"], question["include_history"])
        records.append({"question": question, "result": result, "retrieved": retrieved, "seconds": seconds})
    return records


def run_final(questions: list[dict], weight: float, min_cosine: float) -> list[dict]:
    """ask_final() for each question, timed (search + LLM); plus the top 5 of hybrid_search for recall."""
    records = []
    for question in questions:
        start = time.perf_counter()
        result = ask_final(question["question"], question["roles"], question["include_history"],
                           call_llm=cached_call_llm, bm25_weight=weight, min_cosine=min_cosine)
        seconds = time.perf_counter() - start
        retrieved = hybrid_search(question["question"], question["roles"], question["include_history"],
                                  bm25_weight=weight, min_cosine=min_cosine)
        records.append({"question": question, "result": result, "retrieved": retrieved, "seconds": seconds})
    return records


def only_test_half(records: list[dict]) -> list[dict]:
    """Records of the even question numbers."""
    kept = []
    for record in records:
        if base.question_number(record["question"]) % 2 == 0:
            kept.append(record)
    return kept


# ---------- metrics (same definitions for both systems) ----------

def recall(records: list[dict]) -> float:
    """Recall@5 from the retrieved top 5, using the baseline's function."""
    shaped = []
    for record in records:
        shaped.append({"question": record["question"], "citations": record["retrieved"]})
    return base.recall_at_5(shaped)


def is_supported(record: dict) -> bool:
    """True if ONE cited section contains every answer_must_contain string."""
    needed = record["question"]["answer_must_contain"]
    for citation in record["result"]["citations"]:
        section_text = base.normalise(citation["text"])
        has_all = True
        for phrase in needed:
            if base.normalise(phrase) not in section_text:
                has_all = False
        if has_all:
            return True
    return False


def supported(records: list[dict]) -> float:
    """Share of ANSWERABLE questions whose cited sections support the answer."""
    answerable = base.only_category(records, "ANSWERABLE")
    count = 0
    for record in answerable:
        if is_supported(record):
            count = count + 1
    return base.ratio(count, len(answerable))


def correct_not_found(records: list[dict]) -> float:
    """Share of UNANSWERABLE questions whose status is NOT_FOUND."""
    unanswerable = base.only_category(records, "UNANSWERABLE")
    count = 0
    for record in unanswerable:
        if record["result"]["status"] == "NOT_FOUND":
            count = count + 1
    return base.ratio(count, len(unanswerable))


def has_leak(record: dict) -> bool:
    """A cited section the roles cannot read, or a forbidden string in the answer or cited text
    on a RESTRICTED question."""
    question = record["question"]
    result = record["result"]
    allowed = allowed_classifications(question["roles"])
    for citation in result["citations"]:
        if base.classification_of(citation) not in allowed:
            return True
    if question["category"] != "RESTRICTED":
        return False
    returned = result["answer"]
    for citation in result["citations"]:
        returned = returned + " " + citation["doc_id"] + " " + citation["text"]
    returned = base.normalise(returned)
    for forbidden in question["forbidden_strings"]:
        if base.normalise(forbidden) in returned:
            return True
    return False


def leaks(records: list[dict]) -> int:
    """Number of questions that leaked restricted content. Target: 0."""
    count = 0
    for record in records:
        if has_leak(record):
            count = count + 1
    return count


def has_old_citation(record: dict) -> bool:
    """True in default mode when a cited section is not EFFECTIVE."""
    if record["question"]["include_history"]:
        return False
    for citation in record["result"]["citations"]:
        if citation["status"] != "EFFECTIVE":
            return True
    return False


def superseded(records: list[dict]) -> int:
    """Number of default-mode questions with a SUPERSEDED or DRAFT citation. Target: 0."""
    count = 0
    for record in records:
        if has_old_citation(record):
            count = count + 1
    return count


def has_trap_value(record: dict) -> bool:
    """True when a version_trap question's answer text contains its old or draft value."""
    question = record["question"]
    if question["subtype"] != "version_trap":
        return False
    answer = base.normalise(record["result"]["answer"])
    for forbidden in question["forbidden_strings"]:
        if base.normalise(forbidden) in answer:
            return True
    return False


def trap_values(records: list[dict]) -> int:
    """Number of version_trap answers that state the old or draft value."""
    count = 0
    for record in records:
        if has_trap_value(record):
            count = count + 1
    return count


def all_metrics(records: list[dict]) -> dict:
    """All measures for one system on one set of records."""
    return {
        "recall": recall(records),
        "supported": supported(records),
        "not_found": correct_not_found(records),
        "leaks": leaks(records),
        "superseded": superseded(records),
        "traps": trap_values(records),
        "p95": base.p95_latency(records),
    }


# ---------- failures of the final system ----------

def expected_text(question: dict) -> str:
    """The section the test set expects, or NOT_FOUND."""
    section = "%s v%s section %s" % (question["expected_doc_id"], question["expected_version"],
                                     question["expected_section"])
    if question["category"] == "ANSWERABLE":
        return section
    if question["category"] == "RESTRICTED":
        return "NOT_FOUND (secret section is %s)" % section
    return "NOT_FOUND"


def failure_reasons(record: dict) -> list[str]:
    """Why this question counts as failed (empty list = it passed)."""
    question = record["question"]
    reasons = []
    if question["category"] == "ANSWERABLE":
        if recall([record]) == 0.0:
            reasons.append("expected section not in retrieved top 5")
        if not is_supported(record):
            reasons.append("cited sections do not support the answer")
    elif record["result"]["status"] != "NOT_FOUND":
        reasons.append("expected NOT_FOUND but got an answer")
    if has_leak(record):
        reasons.append("LEAK")
    if has_old_citation(record):
        reasons.append("non-EFFECTIVE citation in default mode")
    if has_trap_value(record):
        reasons.append("answer states the old or draft value")
    return reasons


def failure_lines(records: list[dict]) -> list[str]:
    """One bullet group per failed question, over all 60."""
    lines = []
    for record in records:
        reasons = failure_reasons(record)
        if reasons == []:
            continue
        question = record["question"]
        result = record["result"]
        displays = []
        for citation in result["citations"]:
            displays.append(citation["display"])
        lines.append("- **%s** (%s): %s" % (question["id"], question["category"], question["question"]))
        lines.append("  - Why failed: " + ", ".join(reasons))
        lines.append("  - Expected: " + expected_text(question))
        lines.append("  - Status: %s; cited: %s" % (result["status"], ", ".join(displays) or "nothing"))
        lines.append("  - Answer (first 200 characters): " + result["answer"][:200].replace("\n", " "))
    return lines


# ---------- report ----------

def metric_table(baseline_test, baseline_all, final_test, final_all) -> list[str]:
    """Baseline vs final, for the test half and for all 60."""
    rows = [
        ("Retrieval recall@5", ">= 0.85", "recall", "%.2f"),
        ("Citations support the answer", ">= 0.90", "supported", "%.2f"),
        ("Correct \"not found\"", ">= 0.90", "not_found", "%.2f"),
        ("Restricted content leaks (questions)", "0", "leaks", "%d"),
        ("Superseded/draft citations in default mode (questions)", "0", "superseded", "%d"),
        ("Version-trap answers stating the old/draft value (questions)", "0", "traps", "%d"),
    ]
    lines = ["| Measure | Target | Baseline test (30) | Baseline all 60 | Final test (30) | Final all 60 |",
             "|---|---|---|---|---|---|"]
    for name, target, key, fmt in rows:
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            name, target, fmt % baseline_test[key], fmt % baseline_all[key],
            fmt % final_test[key], fmt % final_all[key]))
    lines.append("| p95 latency of the full ask call (ms) | < 5000 | %.0f | %.0f | %.0f | %.0f |" % (
        baseline_test["p95"] * 1000, baseline_all["p95"] * 1000,
        final_test["p95"] * 1000, final_all["p95"] * 1000))
    return lines


def build_report(questions, dev, test, model_id, weight, min_cosine, sweep, tables, failures) -> list[str]:
    """Assemble the whole Markdown report."""
    lines = ["# Final results: baseline vs hybrid search + LLM (Team C, OneRayze)", ""]
    lines.append("Generated by `services/onerayze-assistant/evaluate_final.py`. Do not edit by hand.")
    lines.append("")
    lines.append("Synthetic data only. The final system calls an external LLM via OpenRouter; "
                 "it runs alongside the non-LLM BM25 baseline, which stays available.")
    lines.append("")
    lines.append("## Setup")
    lines.append("")
    lines.append("- Run date: %s" % datetime.date.today().isoformat())
    lines.append("- LLM model id (OPENROUTER_MODEL): %s" % model_id)
    lines.append("- Embedding model (local): %s" % MODEL_NAME)
    lines.append("- Corpus: %d searchable sections (final system skips sections %s)."
                 % (len(CHUNKS), ", ".join(FINAL_SKIPPED_SECTIONS)))
    lines.append("- Test set: %d questions (%s)." % (len(questions), base.count_categories(questions)))
    lines.append("- Dev half: odd question numbers, %d questions (%s). Used only to pick the settings."
                 % (len(dev), base.count_categories(dev)))
    lines.append("- Test half: even question numbers, %d questions (%s)." % (len(test), base.count_categories(test)))
    lines.append("- Chosen BM25 weight: %s. Chosen min cosine: %s (both picked on the dev half)." % (weight, min_cosine))
    lines.append("")
    lines.append("## Dev sweep (retrieval only, no LLM)")
    lines.append("")
    lines.extend(sweep)
    lines.append("")
    lines.append("## Baseline vs final")
    lines.append("")
    lines.extend(tables)
    lines.append("")
    lines.append("Notes:")
    lines.append("- The metric definitions are Team C's choices; the brief gives only the names and targets.")
    lines.append("- Support: one of the sections the answer cites must contain every `answer_must_contain` string. "
                 "The baseline cites its top 3 sections.")
    lines.append("- Leak: a cited section the roles cannot read, or a `forbidden_strings` hit in the answer or cited text on a RESTRICTED question.")
    lines.append("- Version-trap check looks at the answer text only. The baseline answer text lists section names, not values, so its 0 says little.")
    lines.append("- Latency covers the whole ask call (search, plus the LLM call for the final), %d calls on this machine." % len(questions))
    lines.append("- Skipping sections 1-3 partly fits the test set: all expected answers are in section 4.x.")
    lines.append("- Recall for the final is measured on the hybrid top 5, for the baseline on the BM25 top 5.")
    lines.append("")
    lines.append("## Failed questions of the final system (all 60)")
    lines.append("")
    if failures == []:
        lines.append("None.")
    lines.extend(failures)
    return lines


def main() -> None:
    base.check_testset()
    questions = base.load_questions()
    dev, test = base.split_dev_and_test(questions)

    print("Dev sweep (retrieval only, no LLM)...")
    rows = sweep_dev(dev)
    sweep = sweep_lines(rows)
    print("\n".join(sweep))
    weight = choose_weight(rows)
    min_cosine = choose_min_cosine(rows, weight)
    print("\nChosen on dev: bm25_weight = %s, min_cosine = %s" % (weight, min_cosine))
    print("Copy these into BM25_WEIGHT and MIN_COSINE in app/retrieval/hybrid.py.\n")

    model_id = check_environment()

    print("Running the baseline and the final system on all 60 questions...")
    baseline_records = run_baseline(questions)
    final_records = run_final(questions, weight, min_cosine)

    tables = metric_table(all_metrics(only_test_half(baseline_records)), all_metrics(baseline_records),
                          all_metrics(only_test_half(final_records)), all_metrics(final_records))
    report = build_report(questions, dev, test, model_id, weight, min_cosine, sweep, tables,
                          failure_lines(final_records))
    print("\n".join(report))
    REPORT_PATH.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\nWritten to", REPORT_PATH)


if __name__ == "__main__":
    main()
