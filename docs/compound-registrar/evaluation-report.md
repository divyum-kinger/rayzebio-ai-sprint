# Evaluation report: Compound Registrar (Team A)

| | |
|---|---|
| Team | A |
| Authors | Ansh Jaiswal (chemistry engine, similarity index, evaluation tooling), with Claude Code assistance. Backend: Rohan. |
| Date | 2026-11-29 |
| Commit evaluated | None yet. Git HEAD `fbb0b30` plus an uncommitted working tree. The exact state is pinned in `evaluation-freeze.json` (48 system-under-test files, digest `b5468bd16b1f0e8f...`; re-verified unchanged after the eval run). |

## 1. Summary
With the RDKit engine, all five of the brief's decision criteria are met on the held-out eval split (309 cases) and on all 400 labelled cases: duplicate precision and recall 1.000, 0 of 40 stereoisomers merged, 40 of 40 invalid structures rejected with a reason, same submission twice gives the same ID. The similarity p95 is 30.5 ms end to end over 10,000 parents (target 500 ms). A naive canonical-SMILES baseline fails every salt, labelled and isotope case. The perfect decision score is weak evidence on its own, because the labels follow the same rules the engine implements (section 7). The real findings are elsewhere: a Tanimoto of 1.0 does not mean identical structure (two exact-parent queries ranked second, which misses our internal 0.99 rank-1 target on the eval split at 0.989), and the engine has documented limits (tautomers, isotope-created stereo, covalent metal, charge-separated forms).

## 2. Dataset
All data is public or synthetic. No RayzeBio structures. Nothing here is RYZ101 or ACTION-1 data.

| Dataset | What it contains | Size | Source |
|---|---|---|---|
| Reference registry (seed) | public parents, registered before the cases | 207 parents | PR #8 `reference.smi` (PubChem), read from `origin/team-a/registrar-data` at commit `04d25e2` without merging |
| Labelled submissions | duplicates, salts, labelled forms, isotope forms, stereoisomers, near-misses, new, invalid; applied in order | 400 cases | PR #8 `labelled.jsonl` (seed 20261127) |
| Challenge set | harder engine-level items, each with a stated basis: 373 independent, 19 consistency with our own isotope and zwitterion decisions, 10 documented limitations | 402 items | `scripts/generate_challenge.py`, seed 20261201 (byte-identical on rerun) |
| Padded registry | 10,000 unique parents for the performance runs | 10,000 | PR #8 generator `--pad 10000`, SHA-256 `b0917108...` |

Labelled decisions: 110 DUPLICATE, 135 NEW_PARENT, 60 NEW_SALT_FORM, 55 NEW_LABELLED_FORM, 40 REJECTED.

## 3. Split
`split` is fixed by a hash of the case ID in the data (and the same rule for the challenge set).

| Part | Labelled cases | Challenge items | Used for |
|---|---:|---:|---|
| dev | 91 | 101 | building and checking the tooling; the only split inspected before the freeze |
| eval | 309 | 301 | final metrics; produced once, after the freeze |

How the freeze was kept:
- The engine and index have no tunable thresholds. The one data-driven choice, Morgan chirality, was made on the 10 dev stereo cases before the eval run (see DECISIONS.md #4).
- The system under test (all of `app/`, `requirements*.txt`, the contract schema) was hashed into `evaluation-freeze.json` before any eval-split output. The scripts refuse `--split eval` or `all` without a record whose hashes match. The gate was exercised: it refused with no record, and a tampered copy of the record was refused. After the run the hashes were re-verified unchanged.
- The tooling was run once per split. The brief's acceptance wording is "on your 400 labelled submissions", so the `all` split is also reported. It repeats the eval cases deterministically and is not a second look at new data.
- Nothing was changed after seeing eval results. Evaluation scripts (not part of the frozen system) were still being edited before the freeze.

## 4. Method
- **Baseline:** `scripts/baseline_engine.py`. RDKit parses the whole string with default settings, and the canonical isomeric SMILES of the entire molecule is the parent. Nothing is stripped, neutralised or classified: salts, metals, charges and isotopes all stay in the parent, every form is BASE, and only unparseable input is rejected. For similarity the baseline is Rohan's `MockSimilarityIndex` (character trigrams, not a chemical fingerprint).
- **Final:** the RDKit engine (strict parsing, fragment classification, neutralisation, isotope stripping with positioned labels, CIP stereo labels, `stereo_key`) and `RdkitSimilarityIndex` (Morgan radius 2, 2048 bits, `includeChirality=True`, Tanimoto, ties by `registration_id`). Rohan's registration logic is unchanged.
- **Three layers, kept separate:**
  1. Engine correctness, no registry: labels plus an independent parent oracle (PR #8's `parent_key`) plus an InChIKey cross-check.
  2. Backend decisions, cumulative and in order, in three runs: free-running (the engine's own decisions build the registry), teacher-forced (the registry is advanced by the labels, a database snapshot per case, so each case is judged alone) and backend-only (label-derived analyses, engine not involved).
  3. Similarity ranking and performance.
- Similarity is never used for identity or duplicate decisions (DECISIONS.md #16).
- **External LLM used?** No.

## 5. Results
Eval split (n=309), free-running registration. Intervals are 95% Wilson. Files are in `evaluation-results/`.

| Metric (brief wording) | Target | Baseline | Final | Met? |
|---|---|---|---|---|
| Duplicate detection precision | >= 0.95 | 81/81 = 1.000 | 84/84 = 1.000 [0.956, 1.000] | Yes |
| Duplicate detection recall | >= 0.90 | 81/84 = 0.964 | 84/84 = 1.000 [0.956, 1.000] | Yes |
| Stereoisomers wrongly merged | 0 | 0 of 40 | 0 of 40 | Yes |
| Invalid structures rejected with a reason | 100% | 18/27 = 0.667 | 27/27 = 1.000 [0.875, 1.000] | Yes |
| Same submission twice, same ID | all | 291/291 | 282/282 | Yes |
| Similarity search p95 over 10,000 compounds | < 500 ms | 141.5 ms (mock index, end to end) | 30.5 ms end to end, 13.6 ms index only | Yes |
| Overall decision accuracy (extra) | report | 203/309 = 0.657 | 309/309 = 1.000 [0.988, 1.000] | n/a |

All 400 cases, free-running: final 110/110 duplicate precision and recall, 0 of 50 stereoisomers merged, 40/40 invalid rejected, 360/360 idempotent, accuracy 400/400. Baseline: precision 106/106, recall 106/110 = 0.964, 29/40 invalid rejected, accuracy 0.675.

Read the baseline duplicate row with care. The brief's precision and recall only look at the DUPLICATE class. A baseline that mishandles every salt registers it as a new parent, and later redrawings of that salt then match it, so duplicate recall stays at 0.964 although 52 of 52 salt cases are wrong. Teacher-forced (each case judged on the correct registry) the baseline's duplicate recall is 0.667 on eval (56/84) and 0.636 on all 400, and its accuracy is 0.576.

**Layers on the eval split, final engine:**

| Layer | Result |
|---|---|
| 1. Engine | 27/27 invalid rejected with the expected reason code; 0 of 282 valid cases wrongly rejected; parent equals the oracle parent 282/282; components match labels (where labelled) 122/122; isotope parent equals unlabelled parent 20/20; atom-order invariance 2445/2445 redraws; parent fixed point 489/489; 40/40 stereo relatives kept as separate parents sharing a `stereo_key` (36 R/S, 4 E/Z); pair precision and recall against the oracle 1.0000 / 1.0000 |
| 2. Registration | free-running, teacher-forced and backend-only all 309/309, so no failure falls on the engine or the backend |
| 3. Similarity | see below |
| Challenge set | independent 280/280, consistency 15/15, limitations 1/6 (the 5 misses are the known limits in section 6) |

**Similarity ranking, eval split (282 queries):**

| Measure | Final (Morgan, chirality) | Baseline (trigram mock) | Internal target |
|---|---|---|---|
| Exact parent ranked first with Tanimoto 1.0 | 176/178 = 0.989 [0.960, 0.997] | 168/178 = 0.944 | >= 0.99: **missed** |
| Exact parent inside the top-score tie group | 178/178 = 1.000 | 178/178 | report |
| Exact queries whose top-score tie group has more than one parent | 6 of 178 | 26 of 178 | report |
| Exact parent rank counts | rank 1: 176, rank 2: 2 | rank 1: 168, rank 2: 10 | report |
| Exact parent MRR | 0.9944 | 0.9719 | report |
| Stereo: relative in the top 10 and not scored 1.0 | 40/40 | 21/40 | report |
| Stereo: relative ranked first | 39/40 | 40/40 | report |
| Near-miss: source in top 10 / ranked first / MRR | 34/34, 33/34, 0.985 | 33/34, 25/34, 0.812 | report |
| New compounds with no hit at 1.0 | 19/19 | 19/19 | 100% |
| Ordering-rule violations; differences from a direct RDKit computation | 0 of 282; 0 of 282 | 0 of 282; n/a | 0 |

Over all 400 cases the final exact rank-1 rate is 223/225 = 0.991, which meets 0.99. The eval split, our headline, is 0.989: the two measures differ by one case and both intervals contain 0.99, but the eval figure is below target, so it is reported as missed.

**Performance with 10,000 parents** (one Windows laptop, Python 3.11.9, RDKit 2025.09.2; not run in Docker or on Linux):

| Path | p50 ms | p95 ms | p99 ms | max ms |
|---|---:|---:|---:|---:|
| Index only, indexed structures as queries | 10.0 | 13.6 | 27.9 | 36.2 |
| Index only, new structures as queries | 9.7 | 12.8 | 14.4 | 25.3 |
| `POST /search/similarity`, indexed queries | 20.1 | 30.5 | 40.5 | 55.9 |
| `POST /search/similarity`, new queries | 19.6 | 26.6 | 40.8 | 72.5 |
| `POST /register` of the 400 labelled cases on 10,000+ parents | 17.6 | 23.6 | 31.8 | 64.4 |
| `POST /register` of 200 already registered structures | 9.5 | 13.8 | 16.2 | 21.3 |

Index build 5.9 s. Filling 10,000 registrations through the service took 183 s (p50 16.7 ms; a small rise from 14.9 ms over the first 1,000 to 16.5 ms over the last 1,000). The brief has no registration-latency target; it is reported for information.

**What improved:** salts, labelled forms, isotope forms and rejections, none of which the baseline can do. **What did not:** exact-parent rank 1 is slightly below our own internal target because of fingerprint ties (next section).

## 6. Error analysis

### 6a. Final-engine failures (all genuine and reproducible)
No decision failure occurred (layer 2: 0 of 309, and 0 of 400 over all cases), and there was no failure among the 280 independent challenge items. The failures that exist are the two similarity ties and the five documented limits.

| # | Input | Expected | Got | Why it failed | Fix idea |
|---|---|---|---|---|---|
| 1 | `c172` (salt): `C(N1CCN(CCN(CC1)CC(O)=O)CC(=O)O)C(O)=O.Cl` | exact parent `RZ-000020` (DO3A) ranked first | rank 2; `RZ-000018` (DOTA) also scores 1.0 and wins the tie on ID | DOTA and DO3A have identical Morgan bit fingerprints (the repeated arm adds no new bit). Tanimoto 1.0 is not identity. Ordering contract kept (DECISIONS.md #16) | count fingerprints (DOTA/DO3A only) or an exact-SMILES-first tie-break; both are interface or configuration changes |
| 2 | `c383` (salt): `C1N([C@H](c2ccccc2)c2ccc(cc2)Cl)CCN(C1)CCOCC(=O)O.Cl` | exact parent `RZ-000169` ranked first | rank 2; `RZ-000168` (the flat cetirizine) also scores 1.0 | flat and specified cetirizine share a fingerprint: the stereo is far from the environment Morgan radius 2 can see | exact-SMILES-first tie-break or larger radius |
| 3 | challenge `x385`: `Oc1ccccn1` | same parent as `O=c1cccc[nH]1` | different parents | tautomers are not normalised (DECISIONS.md, open question) | tautomer canonicalisation (out of scope) |
| 4 | challenge `x398`: `Oc1ccncc1` | same parent as `O=c1cc[nH]cc1` | different parents | same limit | same |
| 5 | challenge `x387`: `[2H][C@H](F)Cl` | different parent from `[2H][C@@H](F)Cl` | identical parents (merged) | isotopes are stripped before the parent, so isotope-created stereo is lost (DECISIONS.md #9 limit) | keep isotope-created stereo (needs a design decision) |
| 6 | challenge `x388`: `CC(=O)O[Lu]` | read as a Lu complex | rejected, `INVALID_STRUCTURE` | covalent metal bonds are rejected, coordination is not modelled | model coordination (out of scope for this sprint) |
| 7 | challenge `x401`: `C[S+](C)[O-]` | same parent as `CS(C)=O` | different parents | the `Uncharger` does not convert charge-separated sulfoxide drawings | resonance normalisation (out of scope) |

Failures 3 to 7 are known limitations, listed because they are real misses against what chemistry would say, not because they are unexpected. The dev part of the challenge set adds four more known-limit misses (`x386` enol and keto acetone, `x399` amide and imidic acid, `x400` guanine tautomers, `x402` phosphine oxide), preserved in `challenge_rdkit_dev.md` and `challenge_rdkit_all.md` (1 of 10 limitation items passes overall). Pattern: the ties come from the fingerprint, and the misses from chemistry the engine deliberately does not model.

### 6b. Baseline failures (separate from the above)
Baseline free-running on the eval split: 106 of 309 decisions wrong. Counts by expected-to-got: 52 salt cases NEW_SALT_FORM to NEW_PARENT, 22 labelled and 20 isotope NEW_LABELLED_FORM to NEW_PARENT, 9 invalid REJECTED to NEW_PARENT, 2 labelled-duplicate and 1 duplicate DUPLICATE to NEW_PARENT. Examples:

| # | Input | Expected | Got | Why |
|---|---|---|---|---|
| 1 | `c015` (salt): `Cl.c1(/C(=C(\c2ccc(cc2)OCCN(C)C)c2ccccc2)CC)ccccc1` | NEW_SALT_FORM | NEW_PARENT | the HCl stays in the parent, so the parent is new |
| 2 | `c027` (labelled): Lu-DOTA conjugate with a separate Lu ion | NEW_LABELLED_FORM | NEW_PARENT | the metal ion stays in the parent; no form is classified |
| 3 | `c010` (isotope): `[2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12` | NEW_LABELLED_FORM | NEW_PARENT | the isotope stays in the parent |
| 4 | `c018` (invalid): crown-ether picolinate plus `.CCO` | REJECTED (`UNKNOWN_FRAGMENT`) | NEW_PARENT | unknown fragments are accepted |
| 5 | `c145` (labelled duplicate): iodo-tyrosine DOTA conjugate drawn with another protonation | DUPLICATE | NEW_PARENT | other protonation gives another whole-string SMILES |
| 6 | `c350` (duplicate) | DUPLICATE | NEW_PARENT | cascade: the stereoisomer `RZ-000004` was registered differently earlier |

Baseline challenge-set failures include `x339` (mesylate or similar accepted, expected `UNKNOWN_FRAGMENT`), `x315` and `x391` (approved and ionic salts not recognised) and `x369` (13C label kept in the parent). Full lists are in `layer2_registration_baseline_eval.md`, `layer1_engine_baseline_eval.md` and `challenge_baseline_eval.md`.

### 6c. A finding that is not an engine failure
The InChIKey cross-check lists one case where the engine keeps two parents apart that InChI treats as one: famotidine's amidine C=N written as E and Z (`NC(N)=Nc1nc(CSCC/C(N)=N/S(N)(=O)=O)cs1` against the `\` form). The engine follows the label (an E/Z flip, expected NEW_PARENT), so there is no failure against the labels. But the C=N geometry of a sulfamoylamidine is labile because of tautomerism, which InChI normalises. This is a candidate label to review with a chemist: it changed the engine-versus-InChI pair recall to 0.9852 (4 wrongly split pairs), not the oracle precision and recall.

## 7. Known limitations
- **The labels and the oracle are not independent of the engine.** PR #8 builds its labels from largest-fragment, strip-isotope and `Uncharger` rules, then checks them with a derivation (`parent_key`) that uses the same rules. The engine follows the same rules in the same library. Perfect scores show consistency, not chemical truth. The labels have not been reviewed by a chemist.
- **Synthetic variants** test rules, not real chemists' drawing errors. Near-misses are single edits, with no tautomers or resonance forms.
- **Small groups:** several groups have under 30 eval cases, so intervals are wide (for example 0 of 4 E/Z stereo cases merged, 4 E/Z in total).
- **Labelled components** are checked only where PR #8 labels them. Duplicate, near-miss, new and stereo cases carry no component labels, and some stereo cases are submitted as HCl salts (for example `c017`), so those are not checked for components.
- **No isotope-duplicate or isotope-position labelled cases**, so the position-identity decision (DECISIONS.md #9) is only covered by the challenge set, whose isotope items follow our own decision (consistency, not independent). The two-D collision is documented there.
- **Challenge set** is built by us. Its independent items are true by construction or from the brief, and each was checked against the oracle at generation time. Internal targets are ours, not the brief's.
- **Similarity ground truth is derived** (the data has no ranking labels). Near-miss sources are resolved by name: 11 of 45 eval near-miss queries could not be resolved and are excluded. The saved output does not list which stereo and near-miss cases missed rank 1 (stereo 39 of 40, near-miss 33 of 34); that detail was not added after the run to keep the freeze honest.
- **Tanimoto 1.0 is not identity** (DECISIONS.md #16). Ties are ordered by `registration_id`, the exact parent can rank second, and 145 groups (318 structures) in the 10,000 padded set share a fingerprint.
- **Free-running baseline duplicate recall hides salt errors** (section 5). Use teacher-forced numbers for the baseline.
- **Performance** was measured once on one Windows laptop, in-process (ASGI test client), not in Docker or on Linux, and with an analogue-heavy padded registry.
- **Not covered:** fixture `form_id` parity (the UUID name serialisation is unresolved, DECISIONS.md), tautomers, coordination chemistry, zwitterion handling (the open DECISIONS.md question, covered only by consistency items), the service itself (`config.py` and `main.py` still wire the mock engine and mock index; wiring is a separate change to coordinate with Rohan), and the Docker image, which was not built or run with RDKit.

## Reproduce
From `services/compound-registrar/`, with `.venv-chem` active and the PR #8 branch fetched:

```powershell
python -m scripts.generate_challenge
python -m scripts.freeze_evaluation
python -m scripts.evaluate_engine --engine rdkit --split eval --freeze ../../docs/compound-registrar/evaluation-freeze.json
python -m scripts.evaluate_registration --engine rdkit --split eval --freeze ../../docs/compound-registrar/evaluation-freeze.json
python -m scripts.evaluate_similarity --index rdkit --split eval --perf --freeze ../../docs/compound-registrar/evaluation-freeze.json
python -m scripts.evaluate_challenge --engine rdkit --split eval --freeze ../../docs/compound-registrar/evaluation-freeze.json
python -m scripts.benchmark_registration --freeze ../../docs/compound-registrar/evaluation-freeze.json
```

Use `--engine baseline` or `--index mock` for the baseline. Raw outputs for every split are in `docs/compound-registrar/evaluation-results/` (markdown and JSON).
