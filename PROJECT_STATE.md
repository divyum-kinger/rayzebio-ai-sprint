# PROJECT_STATE.md: Team A, Compound Registrar

Last updated: 2026-11-29. `main` is at `e628a95` (PR #7 backend and PR #8 evaluation data are merged). The work described here is not on `main` yet: it travels in the Team A RDKit pull request. Items marked *(reported)* come from earlier messages or from Rohan and were not independently re-checked. **Verify the actual repository state before relying on any of this.**

Stage numbers used below: 1 parsing and standardisation, 2 stereochemistry, isotopes, properties and the engine, 3 similarity index and evaluation, 4 backend integration.

## Current status (read this first)
- **Done and evaluated:** the RDKit `ChemistryEngine` (Stages 1-2), `RdkitSimilarityIndex` (Morgan radius 2, 2048 bits, chirality, Tanimoto) and the Stage 3 evaluation. All six of the brief's acceptance criteria are met on the held-out eval split (309 cases) and on all 400 labelled cases. Similarity p95 is 30.5 ms end to end over 10,000 parents (target 500 ms). Report: `docs/compound-registrar/evaluation-report.md`.
- **Not wired into the service.** `app/config.py` and `app/main.py` still select only the mock engine and mock index. The wiring is proposed as diffs 01 to 04 in `docs/compound-registrar/stage4-integration-proposal/` and is **not applied** (these are Rohan's files: `config.py`, `main.py`, `Dockerfile`, the CI workflow). Diff 04 (default `rdkit`) must wait until the CI docker job has passed with 01 to 03.
- **Tests** (chemistry environment): 518 passed, 0 failed, 40 xfailed. The 40 are strict xfails in `tests/test_integration_rdkit.py` that wait for the wiring above; they become ordinary tests when it lands. Docker has not been run with RDKit (not available locally); the pull request's CI is the first real check.
- **Frozen evidence, do not edit:** the freeze record, the report, the 50 raw results and the 48-file snapshot zip (SHA-256 `e3eaaabf4442931c5de1c7b00ba564f12e389bc7d29af57f0448a7ae61e05128`), described in `docs/compound-registrar/evaluation-frozen-snapshot.md`. Changing `app/`, `requirements*.txt` or the contract schema makes the live tree differ from the frozen system (intended); the snapshot zip reproduces it. The freeze was made on a Windows checkout (CRLF); the verifier accepts LF or CRLF so it also verifies on Linux.
- **Open decisions and coordination:** see "Unresolved" below and `docs/compound-registrar/decisions.md`.
- **Known limitations of the final engine and index:**
  - Tanimoto 1.0 is not identity (DOTA and DO3A, flat versus specified stereo that radius 2 cannot see; decision 16). Two eval queries ranked the exact parent second (c172, c383), so exact rank-1 is 0.989 on eval against our internal 0.99 target.
  - Documented chemistry limits: tautomers are not normalised, isotope-created stereocentres are lost, covalent metal bonds are rejected, charge-separated forms (for example a sulfoxide drawn as S+/O-) are not converted.
  - Isotope position identity has one collision: one D on each of two equivalent methyls equals two D on one methyl (decision 9).
  - Pseudo-asymmetric r/s centres are reported UNDEFINED with a warning (decision 11); only tetrahedral centres and non-cumulene double bonds are listed.
  - One metal (Lu or Ac) per structure (decision 8); isotope-labelled counterions are rejected as unknown fragments; the engine raises on the empty string (the API returns 422 first).
  - Label notes from the PR #8 review: 11 stereo cases submitted as HCl salts carry no `counterions` label; c268 (famotidine C=N E/Z) is a chemist-review candidate because InChI merges it; 5 stereo cases (c021, c054, c140, c247, c386) have only partly specified relatives.

## Ownership
| Area | Owner |
|---|---|
| RDKit engine, standardisation, stereo, isotopes, properties, Morgan/Tanimoto index, chemistry evaluation, Stage 3 evaluation tooling and frozen evidence | Ansh |
| FastAPI endpoints, JWT/RBAC, SQLite persistence, registration decisions, IDs, audit log, Docker, CI, PR #8 data generator, `scripts/evaluate.py` | Rohan |
| Shared contracts and fixtures (`contracts/`) | Team A, changes need the freeze process |

`ChemistryEngine` analyses structures only. Registration decisions, IDs, database operations and audit logging belong to Rohan's backend. The services, API and database layers never import RDKit. Contracts live in `contracts/` and `services/compound-registrar/app/chemistry/interface.py`.

## Environment
- Python 3.11.9; RDKit 2025.09.2 (NumPy and Pillow come in as unpinned transitive dependencies); a separate git-ignored virtual environment for chemistry work.
- Deadline: code freeze Mon 30 Nov 11:00 IST, demo 15:00 IST.

## Pending (in order)
1. Rohan reviews the Team A RDKit pull request (new files plus two shared edits: `requirements.txt` gets `rdkit==2025.09.2`, root `.gitignore` gets `.venv*/`).
2. Rohan decides on the Stage 4 diffs: apply 01 to 03, let the CI docker job verify RDKit in the image, then 04 (default `rdkit`, `conftest.py` selects `mock`).
3. Form-ID UUID name serialisation (below).
4. Chemist review of the labels listed under "Known limitations".
5. Optional follow-ups, none requested: pin numpy and Pillow; a CI guard that fails if `import rdkit` fails; CI lint (shared duty); a CI check for `data/**`.
6. Demo preparation for Mon 30 Nov.

## Unresolved / needs coordination
- **Form-ID UUID name serialisation** must match the contract fixtures; coordinate with Rohan. The fixture namespace found earlier is `3c444816-1746-5870-80a1-48342cb3818c`; the name string is unknown and must not be guessed. The service namespace in `config.py` is a placeholder, and no test compares generated IDs with fixture IDs. The database is append-only, so settle this before any real data exists.
- Audit scope (duplicates and rejected submissions are not audited) and the meaning of an admin override are open questions for Rohan and the lead (raised in the PR #7 review).
- Other open chemistry questions are listed in `docs/compound-registrar/decisions.md`.

## History
### Setup and verification *(some reported)*
- Repository cloned, environment configured *(reported)*; RDKit 2025.09.2 installed.
- Backend per Rohan *(reported)*: six endpoints, JWT/RBAC, SQLite, audit trail, Docker, mock engine and index, 216 tests (PR #7, merged 28 Nov 19:43, `9fa84f5`). PR #8 (merged 28 Nov 19:56, `e628a95`): 232 PubChem compounds (checked: all parse, no duplicates), 207-parent seed, 400 labelled cases (an independent consistency check agreed with every expected decision), 10,000-structure padding generator. The generator is reproducible: same seed, same content (platform line endings differ for `reference.smi` and the padded file).
- Scratch verification before Stage 1 (scripts outside the repo): fixtures 01-05 and T3 reproduce under RDKit 2025.09.2 (canonical SMILES, formula, MW, heavy atoms, CIP labels and indices).

### Stage 1: parsing, fragments, standardisation (approved with four defect fixes)
`app/chemistry/rdkit_engine/{parsing,fragments,standardise}.py` and `tests/test_rdkit_stage1.py`. A review pass ran all 400 labelled cases and 9,000 fuzzed strings with no exceptions. Limits that still hold: a lone counterion (for example acetic acid) is rejected as "no ligand"; whitespace, control characters and input over 2,000 characters are rejected (RDKit's parser crashes the process at roughly 4,000 atoms); more than one metal ion is rejected (decision 8); a fragment with no heavy atoms (a bare proton) is never the ligand; trivial parents such as water or ammonia are accepted; Lu/Ac are accepted in any charge state (charge balance is not checked); covalent Na is rejected as UNSUPPORTED_METAL; the natural-abundance metal warning wording is new (no fixture covers it). Superseded by Stage 2: ligand isotopes are now stripped, and stereo labels, `stereo_key` and properties exist.

### Stage 2: stereo, isotopes, properties, engine (approved)
`rdkit_engine/{isotopes,stereo,properties,engine}.py`; `RdkitChemistryEngine` (`version` `rdkit-2025.09.2`) returns a complete `ChemistryAnalysis`. Fixtures 01-04, T3 A/B and 05 are reproduced (parent, stereo indices and labels, formula, MW, heavy atoms, components, form type, warnings, rejection wording). Form IDs are not compared (serialisation unresolved). Decisions 9 to 13 cover isotope identity, the isotope warning wording, pseudo-asymmetric centres, unspecified stereo and flat versus specified stereo.

### Stage 3: similarity index and evaluation (done 2026-11-29)
- `rdkit_engine/similarity.py` with 23 tests; evaluation tooling in `services/compound-registrar/scripts/` (`eval_common.py`, `baseline_engine.py`, `evaluate_engine.py`, `evaluate_registration.py` with free-running, teacher-forced and backend-only runs, `evaluate_similarity.py` with the 10,000 benchmark, `generate_challenge.py` and `evaluate_challenge.py`, `freeze_evaluation.py`, `benchmark_registration.py`); `data/compound-registrar/challenge.jsonl` (402 items, seed 20261201, reproducible).
- The eval-split scripts refuse to run without a freeze record whose hashes match. The freeze was written before any eval output; each layer was run once on dev, eval and all; the frozen hashes were re-verified after the run. By default the scripts read the merged data in `data/compound-registrar/`; `--data-dir` and `ref=` override.
- Headline (eval, n=309): duplicate precision and recall 1.000, 0 of 40 stereoisomers merged, 27/27 invalid rejected, 282/282 idempotent, similarity p95 30.5 ms end to end; the naive baseline reaches accuracy 0.657. Genuine final-engine failures: the two similarity ties and five documented limits (see "Known limitations"). Registration latency with 10,000 parents: p95 23.6 ms for the labelled cases (reported for information).
- Similarity benchmark (a Windows laptop, Python 3.11.9): build 5.9 s; index-only p95 about 13 ms; mock baseline p95 up to 209 ms end to end.

### Stage 4: backend integration (post-evaluation, in progress)
Nothing here is part of the frozen Stage 3 results.
- `tests/test_integration_rdkit.py` (49 tests: 9 pass, 40 strict xfail until the wiring exists) and `scripts/smoke_rdkit.py`.
- Proposals, NOT applied: `docs/compound-registrar/stage4-integration-proposal/` (diffs 01 to 04 and a README). Verified on a throwaway copy: 49/49 integration tests, 555 passed in the full suite, stable concurrency, a real uvicorn run with a restart, and the same with the default flipped to `rdkit`. Docker was not run.
- Stage 4 engine selection is decision 17: RDKit becomes the default only after integration and Docker/CI verification; mock stays selectable with `REGISTRAR_CHEMISTRY_ENGINE=mock`.

## Known notes
- Evaluation labels have not been chemically reviewed by a chemist; PR #8's own check and our oracle use the same rules as the engine, so agreement shows consistency, not chemical truth.
- The frozen report's author line and the stale docstring in `rdkit_engine/__init__.py` were left as they were, because editing frozen files would change the recorded hashes.
