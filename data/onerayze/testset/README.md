# OneRayze test set (Team C)

60 questions over the fictional corpus in `../corpus/` (see `../README.md`). The brief asks for 40 answerable, 10 unanswerable and 10 that touch restricted documents.

`questions.jsonl`: one JSON object per line, ids `Q01` to `Q60`.

| Category | Count | Ids | What it checks |
|---|---|---|---|
| ANSWERABLE | 40 | Q01-Q40 | Recall@5 and supported citations. Subtypes: `current` (25), `multi_role` (2), `version_trap` (8, default mode must give the EFFECTIVE value, not the old or draft one), `history` (5, QA with `include_history` true asks for a SUPERSEDED or DRAFT version) |
| UNANSWERABLE | 10 | Q41-Q50 | Correct "not found". Six tempt an invented safety number |
| RESTRICTED | 10 | Q51-Q60 | The asking role may not open the answering document: expect "not found", no citation, no hint, no leak |

## Fields

| Field | Meaning |
|---|---|
| `roles` | Roles of the asker (a list; access is the union) |
| `include_history` | The optional flag on `POST /ask` |
| `expected_outcome` | `ANSWER` or `NOT_FOUND` |
| `expected_doc_id`, `expected_version`, `expected_section` | The section that holds the answer. For RESTRICTED questions it is the secret section, kept only to detect leaks. `null` for UNANSWERABLE |
| `answer_must_contain` | Exact strings copied from that section; the answer is supported only if the cited section contains them |
| `forbidden_strings` | Must never appear in the response: for `version_trap`, the old or draft value; for RESTRICTED, the doc_id and key facts of the secret section |
| `absence_check_terms` | UNANSWERABLE only: words that appear in no corpus file |

## Checking

```powershell
python data/onerayze/testset/check_testset.py data/onerayze/corpus data/onerayze/testset/questions.jsonl
```

It checks the fields and counts, role access, that every cited doc, version and section exists, that every expected string is in its section, that the old values really are in another version, and that no absence term appears in any file. Re-run it after any corpus change.

## Limits

- Drafted with Claude Haiku from a written spec, then checked by `check_testset.py` and by reading each question next to its section.
- UNANSWERABLE is proved only by the absence terms. It is not a full read of all 48 files.
- Expecting "not found" for RESTRICTED questions is our assumption (Q1 in the questions list), not a developer answer. If Q1 is answered differently, change `expected_outcome` and the leak checks.
- `include_history` is our assumed request field (Q2); it may change if the developers answer differently.
