# Compound Registrar service

Team A service for the RayzeBio AI/ML sprint. Validates submitted structures, decides whether a molecule is new or already registered, and finds similar registered compounds. Base path: `/api/v1/ai/compound-registrar`.

> Status: all six endpoints are live. Chemistry and similarity currently use **mock** implementations that only know the contract-fixture structures, until the RDKit engine is plugged in (see `docs/compound-registrar/chemistry-engine-interface.md`).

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
| `REGISTRAR_CHEMISTRY_ENGINE` | `mock` | Chemistry engine (`rdkit` once Ansh's engine is added) |
| `REGISTRAR_DATABASE_URL` | `sqlite:///./registrar.db` (Docker: `/data/registrar.db`) | Registry database |
| `REGISTRAR_FORM_ID_NAMESPACE` | proposed UUID | UUIDv5 namespace for form IDs; must match the contract fixtures (pending Ansh) |
| `REGISTRAR_MOCK_FIXTURES_DIR` | auto-detected | Where the mock engine reads `contracts/fixtures/compound-registrar` |
| `REGISTRAR_LOG_LEVEL` | `INFO` | Log level (logs are JSON on stdout) |

## Auth rules

Tokens need `sub`, `role` and `exp` claims. A missing or invalid token gets 401. A valid token whose role is not allowed (or unknown) gets 403. See `docs/compound-registrar/permission-matrix.md`.

## Known limitations

- A request with **no token and a body that is not valid JSON** gets 422, not 401. FastAPI parses JSON before running auth dependencies. All other cases follow 401 → 403 → 422.
- `405 Method Not Allowed` uses error code `VALIDATION_ERROR`, because the contract has no dedicated code.
- The mock chemistry engine only knows the structures in `contracts/fixtures/compound-registrar/`.
