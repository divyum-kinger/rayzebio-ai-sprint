# Compound Registrar service

Team A service for the RayzeBio AI/ML sprint. Validates submitted structures, decides whether a molecule is new or already registered, and finds similar registered compounds. Base path: `/api/v1/ai/compound-registrar`.

> Status: all six endpoints are live with the **RDKit** chemistry engine and Morgan/Tanimoto similarity index (`app/chemistry/rdkit_engine/`, Ansh). RDKit is the default, locally and in Docker (verified in CI: image build, RDKit smoke test, restart). `REGISTRAR_CHEMISTRY_ENGINE=mock` selects a fixture-only stand-in, which the original tests use. Evaluation results: `docs/compound-registrar/evaluation-report.md`.

## Run with Docker (one command)

Create `services/compound-registrar/.env` containing `REGISTRAR_JWT_SECRET=...` (see below). Then, from `services/compound-registrar/`:

```powershell
docker compose up --build
```

- Swagger UI: http://127.0.0.1:8001/docs. Host port 8001 is the default; change it with `REGISTRAR_HOST_PORT`.
- Get a token from inside the container: `docker compose exec compound-registrar python -m scripts.make_dev_token --role CHEMIST`.
- The registry is stored in the `registrar-data` volume and survives restarts. `docker compose down -v` wipes it.
- The image is built from the **repository root**, because it also needs `contracts/fixtures`. `Dockerfile.dockerignore` keeps `.env`, `.venv`, local databases and the other services out of the image.

### Running with the other services (repo-root `docker-compose.yml`, owned by Team B)

```yaml
  compound-registrar:
    build:
      context: .
      dockerfile: services/compound-registrar/Dockerfile
    environment:
      REGISTRAR_JWT_SECRET: ${JWT_SECRET}        # dev secret from the shared .env.example
    ports:
      - "8001:8000"
    volumes:
      - registrar-data:/data
```

The container listens on port 8000. Its health check is `GET /api/v1/ai/compound-registrar/health`.

## Run locally without Docker (Windows PowerShell)

```powershell
cd services\compound-registrar
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

The service needs the JWT dev secret and **refuses to start without it**. The brief says to use the dev secret from the platform's `.env.example`. Until that file is shared, use a throwaway local value. Put it in `services/compound-registrar/.env`, which is git-ignored:

```
REGISTRAR_JWT_SECRET=<dev secret from the platform .env.example>
```

Then start the service:

```powershell
uvicorn app.main:app --reload --port 8000
```

Swagger UI: http://127.0.0.1:8000/docs

## Get a token for Swagger or curl

```powershell
python -m scripts.make_dev_token --role CHEMIST     # or REGISTRAR_ADMIN, VIEWER
```

In Swagger, click **Authorize** and paste the token. Do not include the word `Bearer`.

## Example requests

All paths are under `http://127.0.0.1:8000/api/v1/ai/compound-registrar` (port 8001 with Docker). Every response uses the shared envelope `{success, data, error, meta}`; send `X-Request-ID` to have it echoed in `meta.request_id` and in the logs. With the mock engine use a structure from `contracts/fixtures/compound-registrar/`; with the RDKit engine any SMILES works. In PowerShell, use `curl.exe` (plain `curl` is an alias for something else) and set the token first:

```powershell
$TOKEN = python -m scripts.make_dev_token --role CHEMIST
$BASE = "http://127.0.0.1:8000/api/v1/ai/compound-registrar"
$H = @("-H", "Authorization: Bearer $TOKEN", "-H", "Content-Type: application/json", "-H", "X-Request-ID: demo-1")
```

| Endpoint | Request |
|---|---|
| Health (no token) | `curl.exe $BASE/health` |
| Validate (does not register) | `curl.exe -X POST $BASE/validate @H -d '{\"smiles\": \"CCO\"}'` |
| Register | `curl.exe -X POST $BASE/register @H -d '{\"smiles\": \"CCO\"}'` |
| Similarity search (top 10 by default) | `curl.exe -X POST $BASE/search/similarity @H -d '{\"smiles\": \"CCO\", \"top_k\": 5}'` |
| Get one compound and its forms | `curl.exe $BASE/compounds/RZ-000001 @H` |
| List compounds (paginated) | `curl.exe "$BASE/compounds?page=1&page_size=20&sort=registration_id&form_type=SALT" @H` |

`/register` returns one of `NEW_PARENT`, `DUPLICATE`, `NEW_SALT_FORM`, `NEW_LABELLED_FORM` or `REJECTED` (HTTP 200 with a reason; no ID is issued for a rejection). Registering the same structure twice returns the same IDs.

Error cases to try (the demo needs one error and one forbidden role):

| Case | How | Result |
|---|---|---|
| Forbidden role | `/register` or `/validate` with a `VIEWER` token | 403 `FORBIDDEN` |
| No or bad token | omit the header | 401 `UNAUTHORIZED` |
| Malformed body | `{"smiles": ""}` | 422 `VALIDATION_ERROR` |
| Invalid structure | register a pentavalent carbon, e.g. `C(C)(C)(C)(C)C` | 200, decision `REJECTED` with a reason |
| Override by a non-admin | `{"smiles": "...", "override": {"reason": "..."}}` with a `CHEMIST` token | 403 `FORBIDDEN` |

Admin override of a duplicate (`REGISTRAR_ADMIN` token): `{"smiles": "<an already registered structure>", "override": {"reason": "batch confirmed identical by QA"}}` returns `DUPLICATE` with the existing IDs and the `override` echoed, and writes an `OVERRIDE` audit entry. On a structure that is not a duplicate it returns 422 and stores nothing.

## Evaluate and benchmark

```powershell
# 400 labelled cases (JSONL, applied in order) against the configured engine; writes a markdown report
python -m scripts.evaluate --cases data/compound-registrar/labelled.jsonl --registry data/compound-registrar/reference.smi --out docs/compound-registrar/evaluation-report.md

# similarity latency over 10,000 entries (prints hardware, build time, p50, p95)
python -m scripts.benchmark_similarity --entries 10000 --queries 200
```

The evaluation reports duplicate precision and recall, wrongly merged stereoisomers, invalid structures rejected with a reason, and same-submission-same-ID, against the brief's targets. See the docstrings for the input format.

## Test

```powershell
pytest -q
```

Tests set their own throwaway secret, so they need no `.env`.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `REGISTRAR_JWT_SECRET` (or `JWT_SECRET`) | none, required | HMAC secret used to verify JWTs |
| `REGISTRAR_JWT_ALGORITHM` | `HS256` | Only this algorithm is accepted |
| `REGISTRAR_JWT_REQUIRE_EXP` | `true` | Reject tokens without an expiry |
| `REGISTRAR_CHEMISTRY_ENGINE` | `rdkit` | `rdkit` = RDKit engine + Morgan/Tanimoto index; `mock` = fixture-only stand-in used by the original tests |
| `REGISTRAR_DATABASE_URL` | `sqlite:///./registrar.db` (Docker: `/data/registrar.db`) | Registry database |
| `REGISTRAR_FORM_ID_NAMESPACE` | `3c444816-1746-5870-80a1-48342cb3818c` | UUIDv5 namespace for form IDs; reproduces every form ID in the contract fixtures |
| `REGISTRAR_MOCK_FIXTURES_DIR` | auto-detected | Where the mock engine reads `contracts/fixtures/compound-registrar` |
| `REGISTRAR_LOG_LEVEL` | `INFO` | Log level (logs are JSON on stdout) |

## Auth rules

Tokens need `sub`, `role` and `exp` claims. A missing or invalid token gets 401. A valid token whose role is not allowed (or unknown) gets 403. See `docs/compound-registrar/permission-matrix.md`.

## Known limitations

- A request with **no token and a body that is not valid JSON** gets 422, not 401. FastAPI parses JSON before running auth dependencies. All other cases follow 401 → 403 → 422.
- `405 Method Not Allowed` uses error code `VALIDATION_ERROR`, because the contract has no dedicated code.
- In `mock` mode only the structures in `contracts/fixtures/compound-registrar/` get real answers, and similarity compares SMILES text. Use `rdkit` for anything else.
- Chemistry limits of the RDKit engine (tautomers, isotope-created stereo, covalently drawn metals, some charge-separated forms) are listed in `docs/compound-registrar/known-limitations-and-next-steps.md`.
- A `registrar-data` volume created under the mock engine should not be reused with RDKit; the database does not record which engine wrote it.
- **Administrative override is an acknowledgement, not a forced registration.** Parents and form identities are unique by design (never two IDs for one molecule), so an override cannot create a second record for an identical structure. A `REGISTRAR_ADMIN` overriding a `DUPLICATE` gets the same IDs back with `override` echoed, and one `OVERRIDE` audit entry is written with the reason. An override on any other decision is refused with 422 and stores nothing. Pending confirmation by the team lead.
- Changing `REGISTRAR_FORM_ID_NAMESPACE` changes every new form ID; a registry created with another namespace holds different IDs and should not be reused.
- The index is in memory and rebuilt from the database at startup; it is not shared between processes.
- SQLite allows one writer at a time; fine for the sprint, not for production load.
- Dependencies are pinned for Python 3.11; other Python versions are untested.

## What we would do with another week

Add Alembic migrations; move to a shared database and a persistent fingerprint index; add rate limiting and token revocation; widen the radiometal rules beyond Lu and Ac; add an attempt log for DUPLICATE and REJECTED results.
