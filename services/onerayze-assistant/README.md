# OneRayze assistant (Team C)

A permission-aware SOP knowledge assistant. It answers an employee's question from the controlled documents (SOPs and policies), cites exactly where the answer came from (`doc_id`, `version`, section), and never shows anyone a document they may not read. All data is fictional (study `RZ-SIM-001`).

- **Who uses it:** the OneRayze platform backend, on behalf of an employee. Example: a manufacturing technician asks "What is the gowning sequence for the Grade B area?" and gets the current effective SOP with its number and section.
- **Contract:** [`contracts/onerayze.schema.json`](../../contracts/onerayze.schema.json) and the samples in [`contracts/fixtures/onerayze-assistant/`](../../contracts/fixtures/onerayze-assistant/). Every request and response follows it, and the tests check that.
- **Permissions:** [`docs/onerayze/permission-matrix.md`](../../docs/onerayze/permission-matrix.md) (endpoint by role, and the 13 required test cases).
- **Design:** [`docs/onerayze/design-note.md`](../../docs/onerayze/design-note.md). Search code and its evaluation are in `app/retrieval/` and `docs/onerayze/`.

## Endpoints

Base path `/api/v1/ai/onerayze-assistant`. Swagger UI is at `/docs`, the OpenAPI spec at `/openapi.json`. Every response uses one envelope: `{"success", "data", "error", "meta": {"request_id", "model_version", "latency_ms"}}`.

| Endpoint | Who | What it does |
|---|---|---|
| `GET /health` | anyone, no token | Liveness check |
| `POST /ask` | any known role | Answer with citations. `include_history: true` (QA only) also searches SUPERSEDED and DRAFT versions |
| `GET /documents` | any known role | Paginated metadata of the documents the caller may read (`page`, `page_size` 1 to 100, `sort`, `classification`, `status`, `owner_department`) |
| `GET /documents/{doc_id}/versions` | any known role | Versions of one document, newest first. Non-QA callers see only EFFECTIVE versions they may read |
| `POST /documents` | QA only | Ingest a document version (201). A newer EFFECTIVE version marks the previous one SUPERSEDED. Writes one audit entry |

Documents ingested through the API are held in memory and are lost on restart; the audit log keeps their entries.

Errors: `401` missing, bad or expired token; `403` wrong role; `404` unknown document (identical for a document the caller may not read); `409` version already exists; `422` invalid request. An error never contains a stack trace.

## Run it

You need Python 3.11 (the image uses 3.11.9).

```powershell
cd services/onerayze-assistant
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                 # Linux/macOS: cp .env.example .env   (then set ONERAYZE_JWT_SECRET)
uvicorn app.main:app --port 8000
```

Open <http://localhost:8000/docs>. The service refuses to start without `ONERAYZE_JWT_SECRET`, with the placeholder from `.env.example`, with one shorter than 32 characters, or when the audit file cannot be written. Make a secret with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

With Docker (one command, from `services/onerayze-assistant/`, after creating `.env`):

```powershell
docker compose up --build              # the service answers on http://localhost:8002
```

Or build the image yourself from the repository root:

```powershell
docker build -f services/onerayze-assistant/Dockerfile -t onerayze-assistant .
docker run --rm -p 8002:8000 -e ONERAYZE_JWT_SECRET=<dev secret> -v onerayze-data:/data onerayze-assistant
```

### Answer modes

- **Baseline (default):** BM25 keyword search returns the top matching sections with citations. No LLM. `mode` is `BASELINE`, `meta.model_version` ends in `+baseline`.
- **Final:** hybrid search (BM25 plus embeddings) and an LLM that writes the answer from the found sections only. It switches on when `OPENROUTER_API_KEY` is set. It also needs `OPENROUTER_MODEL` (the model name; the search code reads it, and without it every question comes back "not found") and `pip install -r requirements-search.txt` (or `ONERAYZE_WITH_SEARCH=1` with compose, `--build-arg WITH_SEARCH=1` for the image). `mode` is `LLM`, `model_version` ends in `+llm`. Synthetic data only.
- **The baseline always stays available.** If the hybrid + LLM search raises an error (a missing package, no network), `/ask` answers from the BM25 baseline instead of failing, and logs one ERROR line with the kind of error (never its text, which could hold the question). `meta.model_version` follows the mode that answer really used, so it says `+baseline` in that case, and also for a "not found" (which never calls the LLM). It says `+llm` only when the LLM wrote the answer. Responses with no answer of their own (health, documents, errors) report the configured version.

## Get a token and try it

`scripts/make_dev_token.py` signs a short-lived dev token with the same secret the service uses. It puts both a `roles` list and a single `role` claim in the token, so the same token also works with Team A's service.

```powershell
python -m scripts.make_dev_token --roles MANUFACTURING          # one role
python -m scripts.make_dev_token --roles MANUFACTURING CLINICAL # several roles: the union
python -m scripts.make_dev_token --roles QA --sub qa-lead       # who the audit entry names
python -m scripts.make_dev_token --roles INTERN                 # unknown role: every endpoint gives 403
```

In Swagger UI, click **Authorize** and paste the token. With curl (bash):

```bash
TOKEN=$(python -m scripts.make_dev_token --roles MANUFACTURING)
BASE=http://localhost:8000/api/v1/ai/onerayze-assistant

# Ask a question (MANUFACTURING may read GENERAL and GMP_RESTRICTED documents)
curl -s -X POST $BASE/ask -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"question": "What is the gowning sequence for the Grade B area?"}'

# List documents, 5 per page, newest document id first
curl -s "$BASE/documents?page_size=5&sort=-doc_id" -H "Authorization: Bearer $TOKEN"

# Versions of one document (a 404 here means "unknown, or you may not read it")
curl -s $BASE/documents/SOP-MFG-014/versions -H "Authorization: Bearer $TOKEN"

# The same question as an EMPLOYEE gets the plain "not found": nothing is revealed
EMP=$(python -m scripts.make_dev_token --roles EMPLOYEE)
curl -s -X POST $BASE/ask -H "Authorization: Bearer $EMP" -H "Content-Type: application/json" \
  -d '{"question": "What is the gowning sequence for the Grade B area?"}'

# QA asks for the older versions too
QA=$(python -m scripts.make_dev_token --roles QA)
curl -s -X POST $BASE/ask -H "Authorization: Bearer $QA" -H "Content-Type: application/json" \
  -d '{"question": "Under the earlier gowning version, how many pairs of sterile gloves?", "include_history": true}'

# Ingest a new version (QA only). Copy the body from contracts/fixtures/onerayze-assistant/07_document_ingest.request.json
curl -s -X POST $BASE/documents -H "Authorization: Bearer $QA" -H "Content-Type: application/json" \
  -d @../../contracts/fixtures/onerayze-assistant/07_document_ingest.request.json
```

PowerShell users can send the same requests with `Invoke-RestMethod -Headers @{Authorization = "Bearer $token"}`.

One error case and one forbidden role for a demo: an `EMPLOYEE` token on `POST /documents` gives `403`, and `{"question": ""}` gives `422`.

## Test it

```powershell
pip install -r requirements-dev.txt
python -m pytest                       # from services/onerayze-assistant/
```

No network and no LLM are used: the tests set their own secret and audit file, and remove `OPENROUTER_API_KEY`. What the tests cover:

| File | What |
|---|---|
| `test_health.py`, `test_request_id.py`, `test_errors.py`, `test_logging.py` | Envelope, `X-Request-ID` echoed in `meta` and in every log line, no stack traces, JSON logs, no `print()`, no question text, token or caller identity in logs |
| `test_auth.py`, `test_access.py` | 401 for every kind of bad token, 403 for no known role, single `role` or `roles` list, union of roles, unknown roles grant nothing |
| `test_ask.py`, `test_documents.py` | `/ask`, listing, paging, filters, versions, 422 cases, the 10 restricted questions get the same "not found" as an unanswerable one |
| `test_ingest.py` | Ingest, supersede, audit entry fields, append-only audit file, 403 / 409 / 422, a failed audit write changes nothing |
| `test_rbac_matrix.py` | Every endpoint by {no token, unknown role, EMPLOYEE, MANUFACTURING, CLINICAL, QA}, from the permission matrix |
| `test_permission_cases.py` | The 13 required cases of the permission matrix, including the PM's two multi-role tests |
| `test_contract.py` | Fixtures, models and routes match `contracts/onerayze.schema.json` |
| `test_hardening.py` | Regression tests for the problems an independent review found: front matter injection through line separators, headings that cannot be cited, oversized or oddly spelled versions, 403 before 422, LLM-search fallback, audit file edge cases, secret checks |
| `test_acceptance.py` | All 60 test-set questions through the API: 0 restricted leaks, 0 superseded or draft citations in default mode, p95 latency |
| `test_e2e.py` | One story on the real corpus: ask, QA ingests v4.0, ask again, look at the history and the audit entry |
| `test_search.py`, `test_answer.py`, `test_final.py` | Divyum's search tests |

## Configuration

Environment variables or a git-ignored `.env` file (see `.env.example`).

| Variable | Default | Meaning |
|---|---|---|
| `ONERAYZE_JWT_SECRET` (or `JWT_SECRET`) | none, required | HS256 dev secret, at least 32 characters, not the `.env.example` placeholder. Never in the image or the repo |
| `ONERAYZE_AUDIT_LOG_PATH` | `audit.log` (`/data/audit.log` in Docker) | The append-only audit file. Checked for write access at start-up |
| `ONERAYZE_LOG_LEVEL` | `INFO` | JSON log level |
| `OPENROUTER_API_KEY` | none | Turns on the LLM answer (see above) |
| `OPENROUTER_MODEL` | none | Model name for OpenRouter. Required together with the key |

## How it works

1. **Filter, then search.** The caller's roles give the classifications they may read (the union, PM rule). Every section they may not read is dropped before any scoring, so it can never be cited, quoted or hinted at. Only EFFECTIVE sections are searched unless QA asks for history. Divyum's `app/retrieval/` does the search; `app/auth/access.py` is the one place the role rule lives, and a test checks it equals the table in the search code.
2. **Not found.** Below a score threshold the answer is the fixed text "Not found in documents you can access." with no citations. The same result is returned when the only matching documents are ones the caller may not read, so nothing leaks.
3. **Registry.** `app/store.py` holds the metadata of every document version for the list and versions endpoints.
4. **Ingest and audit.** `app/ingest.py` checks first, writes the audit entry, and only then changes the registry and the search index, so a failed audit write leaves nothing half done. The entry (`app/audit.py`) holds who, what, when, old value, new value and reason, plus a SHA-256 of the text, never the text. The file is opened in append mode and the class has no way to change or delete an entry.

## Running with the other services

The shared `docker-compose.yml` at the repository root is owned by Team B and is not on `main` yet. This is the block to put in it (it matches `docker-compose.yml` in this folder, with paths from the repository root):

```yaml
  onerayze-assistant:
    build:
      context: .
      dockerfile: services/onerayze-assistant/Dockerfile
    image: onerayze-assistant:0.1.0
    environment:
      ONERAYZE_JWT_SECRET: ${ONERAYZE_JWT_SECRET}      # from the shared .env
      OPENROUTER_API_KEY: ${OPENROUTER_API_KEY:-}
    ports:
      - "8002:8000"
    volumes:
      - onerayze-data:/data
```

and `onerayze-data:` under the top-level `volumes:`.

## Choices beyond the contract

These are Team C's decisions where the brief and the contract are silent. Tell us if a platform developer answers differently.

- Ingesting a version **older** than the current EFFECTIVE one gives `409`, so an old version can never replace a newer one.
- `GET /documents` refuses an unknown query parameter with `422` (names only, never values).
- `title` and `owner_department` must be one visible line: no control character and no line or paragraph separator (not only CR and LF: the search code also splits text on U+2028 and others). Otherwise a value could add front matter lines to the indexed file and change a document's classification in the search index. As a second guard, the index facts (id, version, status, classification) are set from the validated request, never from re-read text.
- `version` must be written one way: digits without leading zeros, at most 6 per part (`3.0`, never `03.0`). `doc_id` is at most 64 characters.
- Every numbered heading in ingested content must look like `## 1. Title` or `### 1.2 Title`, and content needs at least one section with text. Anything else gives `422`, because a section like `## 2FA setup` could never be cited and would make `/ask` fail later.
- One audit entry covers an ingest and the version it supersedes (old value, new value).
- Check order is 401, then 403, then 422, with two exceptions. The `403` for `include_history` without QA is decided after the body is validated, so an invalid body from such a caller gets `422`. And text that is not JSON at all gets `422` first, because FastAPI reads the body before it runs the auth checks. Valid JSON with wrong fields follows the normal order.
- On `GET /documents` the `403` for `status=SUPERSEDED|DRAFT` without QA comes before any `422` about other parameters.

## Known limitations

- **In memory, one instance.** The registry and the search index are rebuilt from `data/onerayze/corpus/` at start-up. A document ingested through the API is lost when the service restarts (its audit entry stays in the audit file). The ingest lock works inside one process only.
- **The audit file is append-only because of the code.** Protecting it from other programs (read-only copies, backups, a write-once store) is the host's job. If a crash leaves a half-written last line, it is left as it is and the next entry starts on a new line. If the final flush to disk fails after a line was written, that entry stays in the file and its number is not reused (so an entry can exist for an ingest that returned an error).
- **A request that arrives during an ingest can briefly see both versions.** The new version is added before the old one is marked SUPERSEDED, so there is never a moment with neither; readers are not locked out in between.
- **Markdown only.** Real SOPs are usually PDF or Word; ingest does not read them.
- **Search quality is Divyum's baseline.** See `docs/onerayze/baseline-results.md` and `final-results.md`. The tests check that the service never leaks and never cites a superseded or draft version in default mode; they do not claim a recall number.
- **JWT claims are an assumption** (`sub`, `roles` or `role`, `exp`, HS256). The shared secret name across teams is still to be agreed (`ONERAYZE_JWT_SECRET` or `JWT_SECRET` both work).
- **Hybrid search and the LLM** need the packages in `requirements-search.txt`, a model download on first use, and network access to OpenRouter. They are optional.
