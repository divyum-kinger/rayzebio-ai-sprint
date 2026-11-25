# OneRayze assistant fixtures

Samples for `contracts/onerayze.schema.json` (draft `1.0.0-draft.1`). **Status: draft for contract freeze.** Items marked "(assumption)" are Team C's choices and wait for the platform developers' answers. All data is fictional (study ID `RZ-SIM-001`).

Base path: `/api/v1/ai/onerayze-assistant`. Permission matrix: `docs/onerayze/permission-matrix.md`.

## Files

Response files are full envelopes. They validate against the schema root (the envelope) and against the definition listed. Request files validate against the request definition. The HTTP status is not part of the body, so it is recorded here.

| File | Endpoint | Caller | HTTP | Definition | Shows |
|---|---|---|---|---|---|
| `00_health.response.json` | `GET /health` | no token | 200 | `HealthResponse` | Liveness check (no auth, assumption) |
| `01_ask.request.json` | `POST /ask` | any role | n/a | `AskRequest` | The brief's user story question |
| `02_ask.request.history.json` | `POST /ask` | QA | n/a | `AskRequest` | `include_history: true`; any caller without QA gets 403 (Q2, assumption) |
| `03_ask.response.answer.json` | `POST /ask` | MANUFACTURING | 200 | `AskResponse` | `ANSWERED`, two real sections of SOP-MFG-014 v3.0 (§4.1 and §4.3), `mode: BASELINE` |
| `04_ask.response.not_found.json` | `POST /ask` | MANUFACTURING | 200 | `AskResponse` | `NOT_FOUND`: fixed text, no citations, no document IDs |
| `05_documents_list.response.json` | `GET /documents?sort=-doc_id&page_size=5` | MANUFACTURING | 200 | `DocumentsListResponse` | Page 1 of 7: 5 of 32 documents, GENERAL and GMP_RESTRICTED mixed, no CLINICAL_CONFIDENTIAL, no document text |
| `06_document_versions.response.json` | `GET /documents/SOP-MFG-014/versions` | QA | 200 | `DocumentVersionsResponse` | All versions, newest first. Other callers would see only v3.0 |
| `07_document_ingest.request.json` | `POST /documents` | QA | n/a | `IngestRequest` | Metadata, Markdown `content` with numbered sections, audit `reason` |
| `08_document_ingest.response.json` | `POST /documents` | QA | 201 | `DocumentIngestResponse` | Stored v4.0; v3.0 now `SUPERSEDED`; `audit_id` |
| `09_error_401.response.json` | any except `/health` | no or bad token | 401 | any `*Response` | `UNAUTHORIZED` |
| `10_error_403.response.json` | for example `POST /documents` | EMPLOYEE | 403 | any `*Response` | `FORBIDDEN` |
| `11_error_404.response.json` | `GET /documents/{doc_id}/versions` | any non-QA role | 404 | `DocumentVersionsResponse` | Unknown document and unreadable document look the same |
| `12_error_422.response.json` | for example `POST /ask` | any role | 422 | any `*Response` | `VALIDATION_ERROR`, field `question` missing |

## Rules these fixtures show

- `NOT_FOUND` on `/ask` is a successful 200 with `success: true`, not an error. It is also what a caller gets when the only matching documents are ones they may not read (Q1, assumption), so nothing about a hidden document leaks.
- Every `citation` carries `doc_id`, `version`, `section` plus a `display` string such as `SOP-MFG-014 v3.0 §4.2` (Q6, assumption). In default mode every citation has status `EFFECTIVE`. The schema cannot check that, and the service must filter before searching.
- Two EFFECTIVE documents that disagree are both cited and `conflict` is `true` (Q7, assumption). No fixture shows this; the schema requires at least two citations when `conflict` is true.
- `mode` is `BASELINE` when the answer is built from the cited sections without an LLM, and `LLM` when an LLM wrote it from those sections only (Q3). The two answers differ only in `answer` text and `mode`.
- Ingesting a newer version marks the previous EFFECTIVE version `SUPERSEDED` and writes an audit entry (Q8, assumption). The audit entry itself is internal and not part of this contract. It records who, what, when, old value, new value and reason, and is never updated or deleted.
- `GET /documents` page fields (`items`, `page`, `page_size`, `total_items`, `total_pages`) are the same as Team A's. `page_size` is at most 100.
- The test set in `data/onerayze/testset/` writes `expected_outcome` as `ANSWER` or `NOT_FOUND`. The API's `data.status` is `ANSWERED` or `NOT_FOUND`, so the evaluation script maps `ANSWER` to `ANSWERED`. Its `roles` list and `include_history` flag are the same as the request and JWT fields here.

## Checked against the corpus

Checked against `data/onerayze/corpus/` on `main` (48 files, 40 documents, from PR #5).

- Every `doc_id`, `version`, `status`, `effective_date`, `classification` and `owner_department` in fixtures `03`, `05`, `06` and `08` is copied from the corpus front matter. For example `SOP-MFG-014` v3.0 EFFECTIVE (2026-07-01) and v2.0 SUPERSEDED (2025-03-01) are `GMP_RESTRICTED`, owned by Manufacturing.
- The citation `text` in fixture `03` is the stored section word for word: `SOP-MFG-014` v3.0 section 4.1 "Gowning order" and section 4.3 "Gown inspection". The section numbers and titles are the real ones.
- Every corpus file passes the schema patterns for `doc_id`, `version` and section numbers, uses a `status` and `classification` the schema allows, and has numbered `##` / `###` headings that the ingest `content` rule accepts.
- Sizes for test assertions: 40 documents, each with exactly one EFFECTIVE version. EMPLOYEE can read 13 of them, MANUFACTURING 32, CLINICAL 21, QA 40 (48 files with history). A MANUFACTURING + CLINICAL user reads all 40. That is why fixture `05` says `total_items: 32`.

## What is illustrative

- Version 4.0 of `SOP-MFG-014` in fixtures `07` and `08` is a hypothetical future version. It is not in the corpus, and its `content` is shortened.
- The `score` values, `latency_ms` values, `audit_id` and request IDs are made up.
- The `answer` sentence in fixture `03` is what a baseline would say. An LLM-written answer would differ in `answer` text and `mode` only.

## Not covered by a fixture

409 `CONFLICT`, 500 `INTERNAL_ERROR`, an `LLM`-mode answer, a `conflict: true` answer, and an `/ask` response with SUPERSEDED or DRAFT citations. All are valid under the schema.

## Changing this contract

Changing a contract after Wednesday is allowed only with a written note in the team channel, agreement from the affected team's lead, and a version bump in the schema (`x-schema-version`). Any change under `contracts/` needs a PR with a reviewer from each team.

Team C's lead is Divyum. Questions and contract changes go through the lead, in writing, in the team channel.
