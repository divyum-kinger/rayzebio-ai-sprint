# Permission matrix: OneRayze assistant (Team C)

Status: DRAFT for contract freeze, matches `contracts/onerayze.schema.json` version `1.0.0-draft.1`.
Base path: `/api/v1/ai/onerayze-assistant`. All data is fictional (study ID `RZ-SIM-001`).

Labels: **(brief)** required by the sprint brief, **(PM)** PM decision of 25 Nov, **(assumption)** Team C's choice, waiting for the platform developers.

## 1. Role by what it may read

| Role | GENERAL | GMP_RESTRICTED | CLINICAL_CONFIDENTIAL | SUPERSEDED and DRAFT | Ingest |
|---|---|---|---|---|---|
| EMPLOYEE | yes | no | no | no | no |
| MANUFACTURING | yes | yes | no | no | no |
| CLINICAL | yes | no | yes | no | no |
| QA | yes | yes | yes | only when explicitly requested | yes |

(brief). EFFECTIVE is the only status used by default, for every role, QA included. QA asks for the others with `include_history: true` on `/ask`, or `status=SUPERSEDED|DRAFT` on `GET /documents` (assumption).

Sizes in the sprint corpus (`data/onerayze/corpus/` on `main`): 40 documents, each with one EFFECTIVE version (13 GENERAL, 19 GMP_RESTRICTED, 8 CLINICAL_CONFIDENTIAL), plus 5 SUPERSEDED and 3 DRAFT versions. So the default `GET /documents` has `total_items` of 13 for EMPLOYEE, 32 for MANUFACTURING, 21 for CLINICAL, 40 for MANUFACTURING + CLINICAL, and 40 for QA (48 with history).

## 2. Endpoint by role

| Endpoint | No token | Unknown role only | EMPLOYEE | MANUFACTURING | CLINICAL | QA |
|---|---|---|---|---|---|---|
| `GET /health` | 200 (assumption) | 200 | 200 | 200 | 200 | 200 |
| `POST /ask` | 401 | 403 | 200, GENERAL only | 200, GENERAL + GMP_RESTRICTED | 200, GENERAL + CLINICAL_CONFIDENTIAL | 200, all classifications; SUPERSEDED/DRAFT only with `include_history: true` |
| `POST /ask` with `include_history: true` | 401 | 403 | 403 | 403 | 403 | 200 |
| `GET /documents` | 401 | 403 | 200, filtered to GENERAL | 200, filtered to GENERAL + GMP_RESTRICTED | 200, filtered to GENERAL + CLINICAL_CONFIDENTIAL | 200, all classifications |
| `GET /documents?status=SUPERSEDED` or `DRAFT` | 401 | 403 | 403 | 403 | 403 | 200 |
| `GET /documents/{doc_id}/versions` | 401 | 403 | 200 for a GENERAL document, EFFECTIVE versions only; 404 otherwise | 200 for GENERAL / GMP_RESTRICTED, EFFECTIVE versions only; 404 otherwise | 200 for GENERAL / CLINICAL_CONFIDENTIAL, EFFECTIVE versions only; 404 otherwise | 200, all versions of any document; 404 only if it does not exist |
| `POST /documents` (ingest) | 401 | 403 | 403 | 403 | 403 | 201; 409 if doc_id + version exists; 422 if invalid |

Check order on every endpoint: 401, then 403, then 422, then 404 / 409 / the normal result (brief: 401 for a missing or bad token, 403 for the wrong role, 422 for an invalid request).

## 3. Several roles at once (PM)

- The JWT carries a `roles` list. A token with only a single `role` claim counts as a list of one. If both are present, `roles` wins (assumption).
- A user may read the **union** of their roles' classifications. MANUFACTURING + CLINICAL reads GENERAL, GMP_RESTRICTED and CLINICAL_CONFIDENTIAL.
- QA among the roles gives every QA power. Nothing else widens access.
- An unknown role name grants nothing and is ignored. A token with no recognised role at all gets 403 on every endpoint except `/health` (assumption). An empty `roles` list is treated the same way.

## 4. Nothing leaks (brief)

"A user must never receive text, citations or hints from a document they cannot open." The service filters chunks by classification and status **before** searching (PM), so a hidden section is never scored, never shown to the model and never cited. In practice:

- **`/ask`:** a question whose only matches are documents the caller may not read gets the identical `NOT_FOUND` result as a question the corpus cannot answer: fixed answer text, no citations, no document identifiers (Q1, assumption).
- **`GET /documents`:** only readable documents appear in `items`, and `total_items` / `total_pages` count only those. Asking for a classification the caller may not read returns an empty page, not an error.
- **`GET /documents/{doc_id}/versions`:** an unknown `doc_id` and a document the caller may not read both return the same 404 (assumption), so existence is not revealed. A non-QA caller never sees SUPERSEDED or DRAFT versions.
- **Errors and logs:** error messages never name a restricted document, and logs never contain document contents or personal identifiers (brief).

## 5. JWT claims (assumption, Q5)

HS256, signed with the dev secret from `.env.example`. Defined in the schema as `JwtClaims`.

| Claim | Type | Meaning |
|---|---|---|
| `sub` | string | Caller identifier, written to the audit trail only, never to logs |
| `roles` | list of strings | Known names: `EMPLOYEE`, `MANUFACTURING`, `CLINICAL`, `QA` |
| `role` | string | Single role, used only when `roles` is absent |
| `exp` | integer | Expiry, seconds since the epoch. An expired token gets 401 |

## 6. Test cases this matrix requires

| # | Caller | Request | Expected |
|---|---|---|---|
| 1 | MANUFACTURING + CLINICAL | `POST /ask` about `SOP-MFG-014` and about `SOP-CLN-002`; `GET /documents` | Both questions are answered with citations; `total_items` is 40 (PM test) |
| 2 | MANUFACTURING only | question about `SOP-CLN-002` (CLINICAL_CONFIDENTIAL) | `NOT_FOUND` result, no citations, nothing from that document; `GET /documents` has none of the CLINICAL_CONFIDENTIAL items and `total_items` is 32 (PM test) |
| 3 | CLINICAL only | question about `SOP-MFG-014` (GMP_RESTRICTED) | same as 2; `total_items` is 21 |
| 4 | Unknown role only (for example `INTERN`) | any endpoint except `/health` | 403 |
| 5 | No token, bad token or expired token | any endpoint except `/health` | 401 |
| 6 | EMPLOYEE | `POST /ask` with `include_history: true` | 403 |
| 7 | EMPLOYEE | `POST /documents` | 403 |
| 8 | QA | `POST /ask` with `include_history: true` | 200; SUPERSEDED / DRAFT citations allowed |
| 9 | MANUFACTURING (or QA without `include_history`) | `POST /ask` about the number of glove pairs for Grade B gowning | cites `SOP-MFG-014` v3.0 (two pairs), never v2.0 (one pair); every citation has status `EFFECTIVE` (superseded or draft citations in default mode = 0) |
| 10 | MANUFACTURING | `GET /documents/SOP-CLN-002/versions` | 404, same response as an unknown `doc_id` |
| 11 | QA | `POST /documents` with an existing doc_id and version | 409 |
| 12 | QA | `POST /documents` of a newer version | 201, previous EFFECTIVE version becomes SUPERSEDED, one audit entry written |
| 13 | Any role | invalid body or query (empty question, `page_size=101`) | 422 |

## 7. Still open

- Q1 hidden documents answer "not found", not "no access".
- Q2 `include_history` on `/ask` as the way QA asks for history, with 403 for anyone else.
- `/health` without a token. The brief says 401 for a missing token on "every endpoint", so this needs a yes from the platform developers. Team A proposes the same (`docs/compound-registrar/permission-matrix.md`).
- Role claim name across services. We accept a `roles` list or a single `role` (PM, 25 Nov). Team A's service currently requires a single string `role` claim and answers 401 without it, so a token carrying only `roles` would be rejected there. A token meant for both services can carry both `role` and `roles`; this needs agreeing between the team leads.
- No retire endpoint: ingesting a newer version supersedes the old one (Q8). The brief asks for an audit entry when a document is retired, so a retire endpoint may still be needed.
