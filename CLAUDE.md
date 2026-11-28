# CLAUDE.md: RayzeBio AI Sprint, Team A (Compound Registrar)

## Session start
1. Read `PROJECT_STATE.md` first. Treat its history as *previously reported* and check the real state (`git status`, `git branch --show-current`, the files themselves) before relying on it.
2. Consult `docs/compound-registrar/decisions.md` when a task touches a design choice, scope, or an open question. Do not reload it for unrelated work.
3. Do not load other docs unless the task needs them. The brief is large; read only the section you need.

## Project
- Sprint: Tue 24 Nov to Mon 30 Nov 2026. **Code freeze Mon 30 Nov 11:00 IST; demo 15:00 IST.** Only what is on `main` by the freeze is assessed.
- Authoritative requirements: the sprint task brief (8 pages; Team A section pp. 3-4, shared standards pp. 2-3, deliverables pp. 7-8). The brief wins over any other document. The PDF is not in the repository: keep your own copy outside git (a local `reference/` folder is fine and is not committed). If it must be re-read, extract its text.
- We are **Team A, Compound Registrar**: structure validation, duplicate detection, similarity search, standardisation, compound registration support, molecular properties, and the shared `contracts/` (JSON schemas + fixtures). Team B (CIL) and Team C (OneRayze) are not our scope.
- Data rule: public or synthetic data only. No real RayzeBio structures, never present anything as RYZ101/ACTION-1 data.

## Ownership
- **Ansh (Chemistry/ML):** RDKit `ChemistryEngine`, SMILES parsing and sanitisation, standardisation, salt/isotope handling, stereochemistry, molecular properties, Morgan fingerprints and Tanimoto `SimilarityIndex`, chemistry evaluation, and the Stage 3 evaluation tooling (`scripts/eval_common.py`, `evaluate_*.py`, `baseline_engine.py`, `freeze_evaluation.py`, `generate_challenge.py`, `benchmark_registration.py`, `smoke_rdkit.py`).
- **Rohan (Backend/Service):** FastAPI endpoints, JWT/RBAC, SQLite persistence, registration decisions, IDs, audit log, Docker, CI, and the PR #8 evaluation data generator (`data/compound-registrar/generate.py`) and `scripts/evaluate.py`.
- **Boundary:** the engine only *analyses* a structure. Registration decisions, ID issuing, database and audit logging belong to the backend. Never move that logic into the chemistry engine. The services, API and database layers never import RDKit.

## Stack
Python 3.11, FastAPI, Pydantic v2, pytest, RDKit (pinned 2025.09.2), SQLAlchemy/SQLite. Pin every version. Service code is in `services/compound-registrar/`. RDKit work is easiest in a separate, git-ignored virtual environment (for example `.venv-chem`) installed from `services/compound-registrar/requirements-dev.txt`.

## Running tests
```
cd services/compound-registrar
pip install -r requirements-dev.txt
pytest -q
```
The mock engine is still the default. `tests/test_integration_rdkit.py` contains 40 strict xfails that wait for the Stage 4 wiring of `app/config.py` and `app/main.py` (proposed in `docs/compound-registrar/stage4-integration-proposal/`, not applied); they become ordinary tests once that wiring exists. Docker has not been verified with RDKit: that depends on CI.

## Shared engineering rules (all teams)
- API base `/api/v1/ai/compound-registrar`; `GET /health`; OpenAPI spec; one response envelope (`success`, `data`, `error`, `meta{request_id, model_version, latency_ms}`); never return a stack trace; echo `X-Request-ID`.
- JWT validated with the dev secret; 401 for missing/bad token, 403 for wrong role. Roles: CHEMIST, REGISTRAR_ADMIN, VIEWER.
- Audit entries (who, what, when, old, new, reason) for every registration and admin override; never updated or deleted.
- Structured JSON logs; no `print()`; never log submitted structures.
- Tests: unit tests for logic, API tests for every endpoint including 401/403/422, at least one end-to-end test on a fixture.
- Contract changes after the Wednesday freeze need a written note to the team lead, agreement of the affected lead, and a schema version bump.

## Frozen Stage 3 evaluation
- Do not edit the frozen evidence: `docs/compound-registrar/evaluation-freeze.json`, `evaluation-report.md`, `evaluation-results/`, `evaluation-frozen-snapshot.zip`, or any recorded hash.
- The freeze covers all of `services/compound-registrar/app/`, `requirements*.txt` and `contracts/compound.schema.json`. A change there means the live tree is no longer the frozen system, and the eval-split scripts will refuse to run. The snapshot zip is how to reproduce the frozen system.
- Results produced after the freeze (for example Stage 4 integration checks) are never part of the Stage 3 numbers. Say so wherever they are reported.

## Development boundaries
- This is a **sprint prototype, not production software.** Implement only explicit brief requirements, contract requirements, or tests that are necessary. Document unresolved edge cases as limitations; do not widen scope on your own.
- Work incrementally: one stage at a time, tests alongside, run the tests before saying something works. Report failures and skipped steps plainly.
- Do not change existing API contracts, fixtures or expected values to make a result pass. If a fixture looks wrong, report it.
- Do not assume fixture or evaluation labels are chemically correct; verify them.
- When asked to wait for approval, stop and wait.

## Repository safety
- Do not commit, push, merge, rebase, switch branches, or approve/open PRs unless explicitly asked. Check `git status` before and after any task that touches files.
- Do not edit Rohan's backend code, `contracts/`, fixtures, or shared `requirements*.txt` unless the task says so. New chemistry code belongs under `services/compound-registrar/app/chemistry/`.
- Put throwaway scripts and experiment output outside the repo (temp/scratch directory).
- Never commit secrets or `.env` files, or virtual environments (`.venv*/` is ignored).
- Report installation or version problems; do not silently change pinned versions.

## Context management
- Keep answers and files concise; cite files as `path:line`. Prefer targeted reads and searches over loading whole directories.
- Update `PROJECT_STATE.md` when a stage finishes or the state changes, and `docs/compound-registrar/decisions.md` only when a decision is actually agreed. Never record an assumption as a decision.
