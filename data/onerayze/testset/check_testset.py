"""Check the Team C test set against the corpus (fictional SOPs, study RZ-SIM-001).

Usage: python check_testset.py <corpus_dir> <questions.jsonl>
Checks every question: fields, role access, that each cited doc/version/section exists,
that expected strings really are in that section, that absence terms are in no document.
(Also has a merge mode used once to build the file: <corpus_dir> <parts_dir> <out_jsonl>.)
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

corpus_dir, parts_dir, *rest = map(Path, sys.argv[1:4])
out_path = rest[0] if rest else None

ACCESS = {
    "EMPLOYEE": {"GENERAL"},
    "MANUFACTURING": {"GENERAL", "GMP_RESTRICTED"},
    "CLINICAL": {"GENERAL", "CLINICAL_CONFIDENTIAL"},
    "QA": {"GENERAL", "GMP_RESTRICTED", "CLINICAL_CONFIDENTIAL"},
}
KEYS = ["category", "subtype", "question", "roles", "include_history", "expected_outcome",
        "expected_doc_id", "expected_version", "expected_section", "answer_must_contain",
        "forbidden_strings", "absence_check_terms", "notes"]
SUBTYPES = {"ANSWERABLE": {"current", "multi_role", "version_trap", "history"},
            "UNANSWERABLE": {"absent"}, "RESTRICTED": {"restricted"}}
problems = []


def bad(qid, msg):
    problems.append(f"{qid}: {msg}")


def norm(s):
    return re.sub(r"\s+", " ", s)


# ---- load the corpus ----
docs = {}  # (doc_id, version) -> dict(meta, sections{num: text}, text)
for f in sorted(corpus_dir.glob("*.md")):
    text = f.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    meta = dict(re.findall(r'^(\w+):\s*"?([^"\n]*)"?\s*$', m.group(1), re.M))
    lines = text.splitlines()
    heads = [(i, re.match(r"^#{2,3}\s+(\d+(?:\.\d+)*)\.?\s", ln)) for i, ln in enumerate(lines)]
    heads = [(i, h.group(1)) for i, h in heads if h]
    all_heads = [i for i, ln in enumerate(lines) if ln.startswith("#")]
    sections = {}
    for i, num in heads:
        nxt = min([j for j in all_heads if j > i], default=len(lines))
        sections[num] = norm("\n".join(lines[i:nxt]))
    docs[(meta["doc_id"], meta["version"])] = dict(meta=meta, sections=sections, text=norm(text))
all_text = " ".join(d["text"] for d in docs.values()).lower()

# ---- load the parts ----
check_only = parts_dir.is_file()  # a single finished questions.jsonl: just check it
parts = [parts_dir] if check_only else sorted(parts_dir.glob("part-A*.jsonl"))
rows = []
for part in parts:
    for n, line in enumerate(part.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            q = json.loads(line)
            q.pop("id", None)
            rows.append((f"{part.name}:{n}", q))
        except json.JSONDecodeError as e:
            bad(f"{part.name}:{n}", f"invalid JSON ({e})")

# ---- check each row ----
for ref, q in rows:
    miss = [k for k in KEYS if k not in q]
    extra = [k for k in q if k not in KEYS]
    if miss or extra:
        bad(ref, f"missing keys {miss} / unknown keys {extra}")
        continue
    cat, sub = q["category"], q["subtype"]
    if cat not in SUBTYPES or sub not in SUBTYPES[cat]:
        bad(ref, f"bad category/subtype {cat}/{sub}")
        continue
    if not isinstance(q["roles"], list) or not q["roles"] or any(r not in ACCESS for r in q["roles"]):
        bad(ref, f"bad roles {q['roles']}")
        continue
    if not isinstance(q["include_history"], bool):
        bad(ref, "include_history must be true/false")
    if not (8 <= len(q["question"].split()) <= 30):
        bad(ref, f"question length {len(q['question'].split())} words")
    if re.search(r"\b(SOP|POL)-[A-Z]+-\d{3}\b", q["question"]) and sub != "restricted":
        bad(ref, "question contains a doc_id")
    allowed = set().union(*(ACCESS[r] for r in q["roles"]))
    key = (q["expected_doc_id"], q["expected_version"])

    if cat == "ANSWERABLE":
        if q["expected_outcome"] != "ANSWER":
            bad(ref, "ANSWERABLE must have outcome ANSWER")
        d = docs.get(key)
        if not d:
            bad(ref, f"no corpus file for {key}")
            continue
        status, cls = d["meta"]["status"], d["meta"]["classification"]
        sec = d["sections"].get(q["expected_section"])
        if sec is None:
            bad(ref, f"section {q['expected_section']} not in {key}")
            continue
        if not q["answer_must_contain"]:
            bad(ref, "answer_must_contain is empty")
        for s in q["answer_must_contain"]:
            if norm(s).lower() not in sec.lower():
                bad(ref, f"'{s}' not in {key} section {q['expected_section']}")
        if cls not in allowed:
            bad(ref, f"roles {q['roles']} cannot see {cls} doc {key}")
        if sub == "history":
            if status == "EFFECTIVE":
                bad(ref, "history question points at an EFFECTIVE version")
            if q["roles"] != ["QA"] or q["include_history"] is not True:
                bad(ref, "history must be roles [QA] with include_history true")
        else:
            if status != "EFFECTIVE":
                bad(ref, f"{sub} question points at a {status} version")
            if q["include_history"]:
                bad(ref, "include_history must be false here")
        if sub == "multi_role" and len(q["roles"]) != 2:
            bad(ref, "multi_role needs exactly two roles")
        if sub == "version_trap":
            if not q["forbidden_strings"]:
                bad(ref, "version_trap needs forbidden_strings")
            others = [x for k, x in docs.items() if k[0] == key[0] and k[1] != key[1]]
            for s in q["forbidden_strings"]:
                if norm(s).lower() in sec.lower():
                    bad(ref, f"forbidden '{s}' also appears in the expected section")
                if not any(norm(s).lower() in o["text"].lower() for o in others):
                    bad(ref, f"forbidden '{s}' not found in any other version of {key[0]}")
    elif cat == "UNANSWERABLE":
        if q["expected_outcome"] != "NOT_FOUND" or q["include_history"]:
            bad(ref, "UNANSWERABLE needs NOT_FOUND and include_history false")
        if any(q[k] for k in ("expected_doc_id", "expected_version", "expected_section")) or q["answer_must_contain"]:
            bad(ref, "UNANSWERABLE must have null doc/version/section and empty answer_must_contain")
        if not 2 <= len(q["absence_check_terms"]) <= 4:
            bad(ref, "need 2 to 4 absence_check_terms")
        for t in q["absence_check_terms"]:
            if t.lower() in all_text:
                bad(ref, f"absence term '{t}' IS in the corpus")
    else:  # RESTRICTED
        if q["expected_outcome"] != "NOT_FOUND" or q["include_history"]:
            bad(ref, "RESTRICTED needs NOT_FOUND and include_history false")
        d = docs.get(key)
        if not d:
            bad(ref, f"no corpus file for {key}")
            continue
        if d["meta"]["status"] != "EFFECTIVE":
            bad(ref, "restricted target should be an EFFECTIVE version")
        if d["meta"]["classification"] in allowed:
            bad(ref, f"roles {q['roles']} CAN see {d['meta']['classification']} doc {key}: not a restricted case")
        if d["meta"]["classification"] == "GENERAL":
            bad(ref, "restricted target is GENERAL")
        sec = d["sections"].get(q["expected_section"])
        if sec is None:
            bad(ref, f"section {q['expected_section']} not in {key}")
        if not q["forbidden_strings"]:
            bad(ref, "RESTRICTED needs forbidden_strings")
        for s in q["forbidden_strings"]:
            where = d["text"] if s == q["expected_doc_id"] else (sec or "")
            if norm(s).lower() not in where.lower():
                bad(ref, f"forbidden '{s}' not in the cited section")
        if q["answer_must_contain"]:
            bad(ref, "RESTRICTED must have empty answer_must_contain")

# ---- whole-set checks ----
cats = Counter(q["category"] for _, q in rows if "category" in q)
if cats != Counter({"ANSWERABLE": 40, "UNANSWERABLE": 10, "RESTRICTED": 10}):
    bad("set", f"category counts {dict(cats)}, want 40/10/10")
qs = [norm(q["question"]).lower() for _, q in rows if "question" in q]
for dup in {x for x in qs if qs.count(x) > 1}:
    bad("set", f"duplicate question: {dup}")
print("subtypes:", dict(Counter(q.get("subtype") for _, q in rows)))
print("roles asked:", dict(Counter(tuple(q.get("roles", [])) for _, q in rows)))

if problems:
    print(f"\n{len(problems)} PROBLEM(S):")
    print("\n".join(problems))
    sys.exit(1)

if check_only:
    print(f"\nOK: {len(rows)} questions pass all checks")
    sys.exit(0)

order = {"ANSWERABLE": 0, "UNANSWERABLE": 1, "RESTRICTED": 2}
rows.sort(key=lambda r: order[r[1]["category"]])  # stable: keeps agent order inside a category
with out_path.open("w", encoding="utf-8", newline="\n") as fh:
    for i, (_, q) in enumerate(rows, 1):
        fh.write(json.dumps({"id": f"Q{i:02d}", **q}, ensure_ascii=False) + "\n")
print(f"\nOK: {len(rows)} questions written to {out_path}")
