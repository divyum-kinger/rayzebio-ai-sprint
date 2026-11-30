# Stage 4 integration proposal (for Rohan; nothing here is applied)

These diffs change files that Rohan owns. They are prepared and checked, not applied. Apply them only after he agrees.

| Diff | File(s) | What it does |
|---|---|---|
| `01-config-and-main.diff` | `app/config.py`, `app/main.py` | `chemistry_engine` accepts `"rdkit"`; `build_engine` and `build_similarity_index` build `RdkitChemistryEngine` and `RdkitSimilarityIndex` (imported only when selected, so mock mode never loads RDKit); the startup log line also shows the engine version. The default stays `"mock"`. |
| `02-dockerfile.diff` | `Dockerfile` | `ENV REGISTRAR_CHEMISTRY_ENGINE=rdkit`, so the image (and Team B's shared compose, which builds it) runs RDKit. |
| `03-ci-workflow.diff` | `.github/workflows/compound-registrar.yml` | Tests job: a step that fails if RDKit cannot be imported, and `pytest -rs` to show skips. Docker job: runs `scripts/smoke_rdkit.py` (real structures, salt, stereoisomers, similarity), restarts the container, and checks the index was rebuilt from the database. |
| `04-default-flip-after-docker-verification.diff` | `app/config.py`, `tests/conftest.py` | The intended final behaviour: default `"rdkit"`, with `conftest.py` selecting `mock` explicitly for the original tests. **Do not apply until the CI docker job has passed with 01 to 03.** Apply it after 01 (its config.py part builds on 01). |

No contract, schema, registration-logic, engine or index change is needed. Rohan's `evaluate.py` and `benchmark_similarity.py` pick RDKit up from `REGISTRAR_CHEMISTRY_ENGINE=rdkit` without edits.

## What was verified, and where

All of this is post-evaluation integration checking. None of it is part of, or changes, the frozen Stage 3 results (see `evaluation-frozen-snapshot.md`).

Checked on a throwaway COPY of the repository with diffs 01 to 03 applied (the real files are untouched):

- `tests/test_integration_rdkit.py`: 49 passed, 0 xfailed (in the real repo, without the diffs, 9 pass and 40 are marked xfail with the reason "waiting for Rohan's change").
- Full suite on the patched copy: 555 passed, including all the original mock tests (the default is still mock).
- The concurrency tests passed 6 runs in a row.
- A real uvicorn server with `REGISTRAR_CHEMISTRY_ENGINE=rdkit`, driven over HTTP by `scripts/smoke_rdkit.py`, then stopped and restarted on the same database file: both runs passed, and the startup log showed `parents: 3`, `index: morgan-r2-2048-chiral-tanimoto`, `engine: rdkit-2025.09.2`. This emulates the CI docker steps; it is NOT a Docker run.
- With diff 04 on top (default `rdkit`, `conftest.py` selecting `mock`): full suite 555 passed.
- Each of 01 to 03 passes `git apply --check`.

**Not verified:** the Docker image itself. Docker is not available on this machine, so the build, the RDKit install on `python:3.11.9-slim-bookworm` and the CI docker job have not run. The CI run after diffs 01 to 03 is the verification; the default should not be flipped before it passes. A `registrar-data` volume created under the mock engine should not be reused with RDKit (the database does not record which engine wrote it).

## Related, still open
- Form-ID UUID name serialisation (unresolved; the tests only compare form IDs for equality).
- numpy and Pillow stay unpinned (not requested).
