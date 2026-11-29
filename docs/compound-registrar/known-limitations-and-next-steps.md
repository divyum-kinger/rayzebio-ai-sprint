# Known limitations and next steps: Compound Registrar (Team A)

Written 2026-11-30 for the Monday demo, from the state of PR #12 (head `fc8c53d`). `e628a95` (the merge of PR #8) was the base commit of PR #12; it is **not** the current `main` HEAD. The latest `main` HEAD verified on GitHub was `ace7a05` (Team C merges only, with no files in common with PR #12). It lists what the implementation and the Stage 3 evaluation do NOT do, what that means in practice, and what we would do with one more week.

How to read it:
- **Confirmed**: observed in the code, the tests or the frozen evaluation results.
- **Unresolved question**: a decision nobody has made. Nothing is implemented either way.
- **Integration dependency**: needs a change to files Rohan owns, or a result we do not have yet.
- "With another week" items are plans. **None of them has been implemented**, unless the text says so.
- "Sprint acceptance" refers to the brief's acceptance criteria. Five are submission-level: duplicate precision >= 0.95, recall >= 0.90, 0 stereoisomers wrongly merged, 100% invalid structures rejected with a reason, and the same submission twice gives the same ID. In the frozen Stage 3 evaluation of the RDKit engine all five passed, both on the 309-case held-out eval split and on all 400 labelled submissions. The sixth criterion is latency, which is not a submission-level measure: similarity search p95 < 500 ms over 10,000 compounds. It was measured separately, on the 10,000-structure registry, at p95 30.5 ms end to end (13.6 ms index-only), on one machine (see P1). That evaluation ran the engine inside the harness. **The service on `main` still runs the mock engine** (see B1).

## Summary

| ID | Limitation | Type | Affects the acceptance criteria? |
|---|---|---|---|
| C1 | Strict input policy, 2,000-character cap | Confirmed | No |
| C2 | Fixed counterion table; other fragments rejected | Confirmed, policy unresolved | No |
| C3 | Only Lu/Ac, one metal, no charge balance, no coordination | Confirmed, partly unresolved | No |
| C4 | Zwitterions merged; charge-separated forms not normalised | Confirmed, partly unresolved | No |
| C5 | Properties for the parent only | Confirmed | No |
| S1 | Only tetrahedral centres and non-cumulene double bonds are labelled | Confirmed | No |
| S2 | Pseudo-asymmetric centres reported UNDEFINED | Confirmed, contract-limited | No |
| S3 | Flat and partly specified stereo are separate parents | Decided, not chemist-reviewed | No |
| S4 | Labile C=N geometry treated as stable stereo | Confirmed, one case | No |
| S5 | Isotope identity: position collision, isotope-created stereo lost | Confirmed | No |
| S6 | Radiometal representation is provisional | Unresolved | No |
| T1 | Tautomers are not normalised | Confirmed | No (not in the data), but see T1 |
| T2 | Identity depends on one RDKit version's canonical string | Confirmed | No |
| M1 | Tanimoto 1.0 is not identity | Confirmed | No (internal target missed) |
| M2 | Fingerprint configuration chosen on a small dev sample | Confirmed | No |
| M3 | Exact scan, in memory, measured only to 10,000 | Confirmed | No |
| D1 | Labels and oracle share the engine's rules; no chemist review | Confirmed | Confidence, not pass/fail |
| D2 | Narrow dataset coverage | Confirmed | Confidence |
| D3 | Label gaps and questionable labels | Confirmed | Confidence |
| D4 | Synthetic data and padding caveats | Confirmed | Confidence |
| D5 | Small subgroups and a ceiling effect | Confirmed | Confidence |
| D6 | Evidence hashes depend on Windows line endings | Confirmed | No |
| P1 | One machine, in-process, not Docker or Linux | Confirmed | Partly (criterion measured there) |
| P2 | Docker: install, build and mock smoke test verified; RDKit runtime in the container not verified | Integration dependency | Live demo |
| P3 | Concurrency checked only in a scratch copy | Confirmed | No |
| B1 | The RDKit engine is not wired into the service | Integration dependency | Live demo |
| B2 | 40 strict xfails wait for the wiring | Integration dependency | No |
| B3 | No engine version stored with registry rows | Confirmed | No |
| B4 | Index updated after commit; docs and README still say mock | Confirmed | No |
| U1 | Form-ID namespace and serialisation | Unresolved | Fixture parity only |
| U2 | Audit scope (duplicates and rejections) | Unresolved | Possibly |
| U3 | What an admin override does | Unresolved | Possibly |

## 1. Chemistry standardisation and edge cases

**C1. Strict input policy** (Confirmed)
- *What:* the parser rejects whitespace and trailing names, CXSMILES extensions (`|`), control characters, dummy atoms, empty input and any string over 2,000 characters. The 2,000-character cap is a **defensive safeguard** based on observed parser behaviour: very long inputs were seen to kill the whole process with a stack overflow, which no try/except can catch. A one-off re-check on 2026-11-30 (a scratch script, not in the repository; Windows, Python 3.11.9, RDKit 2025.09.2, with the engine's parser settings: sanitisation off, CXSMILES and name parsing off) saw the process die for a linear chain, a long ring closure and deeply nested branches of 5,000 atoms or more, while 2,000 atoms parsed. The exact threshold between 2,000 and 5,000 was **not located**, the behaviour depends on the parser settings, and it was not tested on Linux or in Docker (stack sizes can differ). Other repository text (a comment in `parsing.py`, a test docstring and `PROJECT_STATE.md`) still quotes "about 4,000 atoms"; no recorded experiment supports that figure. The request model has no length limit, so the cap exists only in the engine.
- *Impact:* a SMILES pasted with a name, or a very large construct, is rejected as `INVALID_STRUCTURE` rather than cleaned up. Real structures here are far smaller (the Lu-177 DOTATATE fixture is 243 characters and the longest labelled case 288), but the real maximum was not measured.
- *Sprint acceptance:* no. The labelled cases are all within the limit.
- *With another week:* agree a policy with the chemists for names and CXSMILES; replace the blunt cap with a size-aware, isolated parse; measure real structure sizes.

**C2. Fixed counterion table and fragment rules** (Confirmed; the policy is an open question)
- *What:* five approved counterions (TFA, acetate, formate, chloride, sodium) are matched on canonical SMILES. Every other fragment (mesylate, tosylate, water, ethanol, DMSO, triethylamine) is rejected as `UNKNOWN_FRAGMENT`. A submission that is only a counterion is rejected as "no ligand". An isotope-labelled counterion is an unknown fragment.
- *Impact:* legitimate salts and solvates outside the table cannot be registered. This is a deliberate policy, not a defect, but it has not been confirmed with the chemistry leads (it is listed as open in `decisions.md` and `radiometal-representation.md`).
- *Sprint acceptance:* no. The brief names HCl, TFA and acetate, and the labelled invalid cases expect the other fragments to be rejected.
- *With another week:* agree the list and a solvate policy; add counterion stoichiometry checks.

**C3. Metals** (Confirmed; mass numbers, charge balance and multiple metals are open in `radiometal-representation.md`)
- *What:* only Lu and Ac are supported. At most one metal ion per structure (decision 8, because the current `FormComponents` contract holds a single metal). Lu or Ac bonded into the ligand is rejected as `INVALID_STRUCTURE` (coordination is not modelled). Charge balance is not checked: Lu/Ac are accepted in any charge state. Mass numbers are not restricted per element. Any other metal is `UNSUPPORTED_METAL`.
- *Impact:* complexes of other radiometals, or two metals, cannot be registered; an unusual charge state is accepted silently. A structure that passes RDKit sanitisation is not thereby a correct complex.
- *Sprint acceptance:* no. The three unsupported-metal cases in the data (Cu, Y, In) are rejected as expected.
- *With another week:* decide per-element mass numbers and a charge-balance rule (reject, warn or ignore); change the contract only if several metals are wanted.

**C4. Neutralisation and charge forms** (Confirmed; zwitterion behaviour is an open question)
- *What:* neutralisation uses RDKit's `Uncharger`. A zwitterion and its neutral drawing give the same parent (tested only by our own consistency items; whether this is wanted is open). Charge-separated and double-bond drawings of the same group are not converted into each other: the sulfoxide and phosphine-oxide pairs in the challenge set fail. Permanent charges (quaternary ammonium, N-oxides) are left alone. RDKit's own parse-time handling of the pentavalent nitro drawing does work (that challenge item passes).
- *Impact:* two drawings of one compound can register as two parents; a zwitterion merges with its neutral form.
- *Sprint acceptance:* no.
- *With another week:* review with a chemist; compare RDKit's normalisation options against InChI on a larger set; then decide.

**C5. Properties are for the parent only** (Confirmed; the contract has no form-level properties)
- *What:* formula, weight and heavy-atom count come from the neutral, isotope-free parent, so a salt, a labelled drawing and the plain structure report the same values.
- *Impact:* no formula or weight for a metal-bearing or salt form.
- *Sprint acceptance:* no (the brief asks for properties on registration of the parent).
- *With another week:* discuss form-level properties as a contract change.

Evidence: `app/chemistry/rdkit_engine/{parsing,fragments,standardise,properties}.py`; `tests/test_rdkit_stage1.py`; `docs/compound-registrar/radiometal-representation.md` sections 3 and 4; `decisions.md` (decision 8 and the unresolved list); challenge results `evaluation-results/challenge_rdkit_all.md`; `app/schemas/requests.py` (no length limit); a one-off scratch re-check of parser behaviour on long inputs (not in the repository); SMILES lengths measured on `contracts/fixtures/compound-registrar/04_register_new_labelled_form.response.json` and `data/compound-registrar/labelled.jsonl`.

## 2. Stereochemistry and isotope representation

**S1. Labelled stereo scope** (Confirmed)
- *What:* only tetrahedral centres and double bonds that are not part of an allene or cumulene are listed. Allenes, atropisomers and other stereo types get no labels. Whether the canonical SMILES distinguishes them was not tested.
- *Impact:* for those structures the stereo labels are silent.
- *Sprint acceptance:* no (none occur in the data as far as the labels go).
- *With another week:* test these cases and decide what to report.

**S2. Pseudo-asymmetric centres** (Confirmed; limited by the contract)
- *What:* the contract label enum is R, S, UNDEFINED. CIP pseudo-asymmetric centres (lowercase r/s, for example in 1,4-dimethylcyclohexane) are reported as `UNDEFINED` with a warning that the structure does specify them (decision 11). The `UNDEFINED` label alone cannot tell them from unspecified centres; only the warning does. The parent's canonical SMILES keeps the real configuration, so identity is unaffected.
- *Impact:* a consumer that reads only the labels cannot distinguish the two cases.
- *Sprint acceptance:* no.
- *With another week:* propose a contract change (a new label value or a field) through the contract-change process.

**S3. Flat and partly specified stereo are separate parents** (Decided in decision 13; not chemist-reviewed)
- *What:* a flat drawing and a specified drawing of one skeleton are two parents that share a `stereo_key`. The registry already has seven such pairs (for example omeprazole and esomeprazole), and five stereo cases have only partly specified relatives (c021, c054, c140, c247, c386).
- *Impact:* a racemate and one of its enantiomers register as stereo relatives, never as one compound.
- *Sprint acceptance:* no; the labels agree with this rule.
- *With another week:* confirm the rule with chemists; consider a warning on partly specified input.

**S4. Labile double-bond geometry** (Confirmed, one case)
- *What:* E/Z is treated as stable for every listed double bond. The C=N of famotidine's sulfamoylamidine (case c268) is labile through tautomerism, and standard InChI treats the two forms as one. The engine follows the label and keeps them apart.
- *Impact:* one compound may exist as two parents in the registry.
- *Sprint acceptance:* no.
- *With another week:* chemist review of c268; decide whether to restrict E/Z to C=C or flag C=N.

**S5. Isotope identity** (Confirmed)
- *What:* each ligand isotope label records the position of the carrying atom (decision 9). Two limits are known: one D on each of two equivalent methyls gives the same label as two D on one methyl; and isotope-created stereocentres (CHD) are lost, so the two enantiomers share a parent and a label (challenge case x387). Labelled counterions are unsupported. Positions are indices into the canonical SMILES of the pinned RDKit version, so a version upgrade is a re-keying migration.
- *Impact:* some different isotopologues are indistinguishable; an RDKit upgrade would change stored keys.
- *Sprint acceptance:* no. The labelled data has no isotope-duplicate or isotope-position cases; the position rule is only covered by our own consistency items.
- *With another week:* collect real isotopologue cases, decide whether isotope-created stereo should be kept, and write migration tooling for RDKit upgrades.

**S6. Radiometal representation is provisional** (Unresolved)
- *What:* the metal is a separate ion with no bonds to the chelator. The 45 labelled radiometal cases all follow one pattern (three deprotonated chelator arms plus the ion) on 17 DOTA-type parents.
- *Impact:* the representation is a drawing convention, not chemistry; other chelators and binding modes are untested.
- *Sprint acceptance:* no.
- *With another week:* review the representation with the chemistry lead and extend the cases.

Evidence: `app/chemistry/rdkit_engine/{stereo,isotopes}.py` docstrings; `tests/test_rdkit_stereo.py`, `tests/test_rdkit_isotopes.py`; `decisions.md` (decisions 9, 11, 13); `evaluation-results/challenge_rdkit_*.md` (x387, c268 cross-check in `layer1_engine_rdkit_eval.md`); `radiometal-representation.md`; the PR #8 data review (seven registry pairs and the partly specified cases, measured on the committed `data/compound-registrar/` files with a scratch script; not part of the frozen evidence).

## 3. Tautomers and molecular identity

**T1. Tautomers are not normalised** (Confirmed)
- *What:* different tautomers of one molecule give different parents. All five tautomer pairs in the challenge set fail (2-hydroxypyridine and 2-pyridone, 4-hydroxypyridine and 4-pyridone, enol and keto acetone, an imidic acid and an amide, and guanine's enol and keto forms).
- *Impact:* the brief's user story says "never test the same molecule twice under two IDs". A tautomeric compound drawn two ways would get two IDs. Standard InChI would merge some of these, but InChI classes are a cross-check, not ground truth.
- *Sprint acceptance:* no. The labelled set and its near-misses contain no tautomers, so the measured criteria are unaffected, but the user story is not fully met for tautomeric compounds.
- *With another week:* evaluate tautomer canonicalisation against the challenge items and real examples, and decide the identity semantics first. Changing identity would re-key every parent.

**T2. Identity is one string from one RDKit version** (Confirmed)
- *What:* a parent is unique by its canonical isomeric SMILES from RDKit 2025.09.2 (pinned). The same applies to the atom indices in the stereo and isotope labels.
- *Impact:* an RDKit upgrade, or a different build, can change keys.
- *Sprint acceptance:* no.
- *With another week:* a migration check that compares keys across versions before any upgrade.

Evidence: `evaluation-results/challenge_rdkit_all.md` (limitation items x385, x386, x398, x399, x400); `radiometal-representation.md` section 3 (items 3 and 4); `requirements.txt` pin; the brief's user story.

## 4. Similarity ranking and Tanimoto

**M1. Tanimoto 1.0 is not chemical identity** (Confirmed; decision 16)
- *What:* with Morgan radius 2, 2048 bits and chirality, distinct parents can have identical fingerprints. In the 207-parent seed there are 3 such groups (DOTA and DO3A, flat and specified omeprazole, flat and specified cetirizine); in the 10,000-structure padding there are 145 groups (318 structures). Ties are ordered by `registration_id` (the interface's rule, kept unchanged), so the exact parent can rank second. On the eval split two exact queries did (c172, c383): exact rank-1 is 176/178 = 0.989, below our own internal 0.99 target. Over all 400 cases it is 223/225 = 0.991.
- *Impact:* a result list can show two parents at 1.0 with the exact one second. Similarity never decides identity or duplicates; that comes from the canonical parent and form components.
- *Sprint acceptance:* no. The brief's similarity criterion is latency, which is met; the 0.99 target is ours.
- *With another week:* propose an interface revision with an exact-match-first tie rule, and evaluate count-based fingerprints (they fix DOTA/DO3A but not the stereo cases).

**M2. The fingerprint configuration rests on a small sample** (Confirmed)
- *What:* chirality was chosen on 10 dev stereo cases (0 of 10 exact parents first without it, 10 of 10 with it). Radius 2 cannot see stereo far from the environment, which is why flat and specified omeprazole and cetirizine collide.
- *Impact:* other radii, sizes or fingerprint types were not compared on a larger ground truth.
- *Sprint acceptance:* no.
- *With another week:* compare alternatives on a larger labelled ranking set built with chemists.

**M3. Exact scan, in memory, measured only to 10,000** (Confirmed)
- *What:* search scans every fingerprint and the index lives in process memory, rebuilt from the database at startup. Ordering uses the rounded 4-decimal score (the mock orders by the raw score, an implementation assumption, not an agreed decision). Ranking quality is measured against derived ground truth; the saved output does not say which stereo and near-miss queries missed rank 1 (stereo 39/40, near-miss 33/34), and 11 of 45 eval near-miss queries had no resolvable source.
- *Impact:* cost grows linearly with the registry; nothing was measured above 10,000 parents.
- *Sprint acceptance:* no (p95 30.5 ms end to end at 10,000 against a 500 ms target).
- *With another week:* measure larger registries; keep per-query ranks in the output; consider an approximate index only if the measurements justify it.

Evidence: `app/chemistry/rdkit_engine/similarity.py`; `evaluation-results/layer3_similarity_rdkit_{dev,eval,all}.md`; `evaluation-report.md` sections 5 to 7; `decisions.md` (decisions 4 and 16, unresolved rounding note); the dev-probe numbers recorded in decision 4.

## 5. Dataset coverage, synthetic data and evaluation limits

**D1. Labels and oracle are not independent of the engine** (Confirmed)
- *What:* PR #8 builds its labels from largest-fragment, strip-isotope and `Uncharger` rules and checks them with a derivation that uses the same rules. The engine follows the same rules in the same library. A separate cumulative check run during the PR #8 review (a scratch script over the committed data) agreed with all 400 expected decisions, but it rests on the same ideas. No chemist has reviewed the labels.
- *Impact:* perfect scores show consistency, not chemical truth.
- *Sprint acceptance:* confidence in the numbers, not pass or fail.
- *With another week:* chemist review of the labels; publish a corrected, versioned label set instead of silently editing PR #8's files; add an InChI-based second oracle with review of disagreements.

**D2. Narrow coverage** (Confirmed)
- *What:* 232 compounds from PubChem, 204 of them generic drugs and 28 radioligand-relevant. The 45 radiometal cases cover 17 parents, the 25 isotope cases 25 parents. Near-misses use 8 edit types, and 47% are "methyl added to an aromatic CH". There are no tautomer, zwitterion, labelled-salt or isotope-duplicate cases, and no case where a plain parent follows a salt-first registration.
- *Impact:* behaviour outside these patterns is untested.
- *Sprint acceptance:* confidence only.
- *With another week:* add those cases, more edit types, and ChEMBL-sourced structures.

**D3. Label gaps and questionable labels** (Confirmed)
- *What:* 11 stereo cases submitted as HCl salts carry no `counterions` label (c017, c021, c088, c140, c179, c207, c247, c284, c334, c335, c384), so their components are not checked. 29 invalid cases have no `reason_code`. c268 (see S4), the five partly specified stereo cases (S3) and c373 (grouped as a near-miss but also a stereoisomer of an earlier case) are open for review.
- *Impact:* some expectations cannot be checked or are debatable.
- *Sprint acceptance:* none of these changes a pass or fail.
- *With another week:* fix them in the versioned label set after chemist review.

**D4. Synthetic data and padding** (Confirmed)
- *What:* the variants test rules, not real drawing mistakes. The 10,000-structure padding is 97.9% synthetic analogues, with no ID or provenance flag. 34 of the 60 near-miss case parents already occur in the padded registry, so applying the cases on top of it would change their decisions. Our registration-latency run did apply them on top, so its near-miss figures partly measure the duplicate path (latency only; decisions were not reported).
- *Impact:* the padding is valid for latency, not for decision evaluation.
- *Sprint acceptance:* no.
- *With another week:* flag synthetic records in the padding and build a separate decision test set.

**D5. Small subgroups and a ceiling effect** (Confirmed)
- *What:* several groups have fewer than 30 eval cases (4 E/Z cases in total), so intervals are wide. The 400-case set scores 400/400, so it cannot show weaknesses; the real failures came from the challenge set, which we built, and the internal targets are our own.
- *Impact:* limited evidence of robustness.
- *Sprint acceptance:* confidence only.
- *With another week:* a larger, independently built set and a fresh generator seed for a clean confirmatory run.

**D6. Evidence hashes depend on Windows line endings** (Confirmed)
- *What:* the freeze hashed the files as they were on a Windows checkout (CRLF); git commits LF. The committed blobs of the report, the freeze record, the 50 raw results and 38 of the 48 frozen code files therefore differ from the recorded hashes, unless compared ignoring line endings (converting the committed blobs to CRLF reproduces the recorded hashes). The verifier accepts either form for the 48 code files and the snapshot zip verifies on its own; the recorded hashes of the report, the freeze record and the raw results are byte-exact only for a Windows checkout. The report also says "no commit yet" for the evaluated state, which is no longer current; the frozen state is the snapshot zip.
- *Impact:* verifying the evidence on Linux needs a line-ending-insensitive comparison.
- *Sprint acceptance:* no.
- *With another week:* ship a small verification script for the evidence files, and declare the line-ending handling in a `.gitattributes` for future runs.

Evidence: `evaluation-report.md` section 7; `evaluation-frozen-snapshot.md`; `decisions.md` (decisions 15 and the unresolved list); the PR #8 data review (counts of cases, labels, padding overlap; scratch scripts over the committed data); the commit-time hash checks of the committed blobs.

## 6. Performance and deployment

**P1. One machine, in process** (Confirmed)
- *What:* all latency was measured once on one Windows laptop (Python 3.11.9, RDKit 2025.09.2) through an in-process test client, not in Docker or on Linux. At 10,000 parents: index build 5.9 s; similarity p95 13.6 ms index-only and 30.5 ms end to end; registering the labelled cases p95 23.6 ms; filling 10,000 registrations took 183 s. Nothing was measured above 10,000 parents or under concurrent load.
- *Impact:* numbers may differ in the container or on the demo machine.
- *Sprint acceptance:* the p95 < 500 ms criterion is met on this machine.
- *With another week:* repeat in Docker and on Linux, with larger registries and concurrent clients.

**P2. Docker: three separate facts, only two of them verified** (Integration dependency)
- *RDKit dependency installation: verified in CI.* In the PR #12 docker job, the image build installed `rdkit==2025.9.2` (with numpy 2.4.6 and Pillow 13.0.0) on the slim Debian base. numpy and Pillow are unpinned transitive dependencies.
- *Docker build and mock-engine smoke test: passed.* The image built, the container started, passed the CI health-check gate and completed the mock-engine smoke test. That smoke test ran against the mock engine.
- *RDKit runtime inside Docker: not yet verified.* The container still uses the mock engine, so RDKit is never imported at runtime in the image. The image size and the startup time with RDKit loaded were not measured, and a large registry's index rebuild could outlast the Dockerfile's 15-second health-check start period (an extrapolation from 5.9 s at 10,000, not measured).
- *Impact:* RDKit running inside the container is unverified.
- *Sprint acceptance:* affects the live demo, not the measured criteria.
- *With another week:* apply the wiring, run `scripts/smoke_rdkit.py` in the container (the proposed CI step), and pin numpy and Pillow if the team wants it.

**P3. Concurrency is verified only in a scratch copy** (Confirmed)
- *What:* the concurrency tests (parallel validation, registration of one structure from many threads, distinct structures with searches) pass in a scratch copy with the wiring applied, six runs in a row, and a one-off 32-thread probe of registration passed with no errors (a scratch script, not in the suite). In the committed repository those tests are among the 40 strict xfails.
- *Impact:* no concurrency test of the RDKit path runs in CI yet.
- *Sprint acceptance:* no.
- *With another week:* run them in CI once wired, and add a load test.

Evidence: `evaluation-results/layer3_similarity_rdkit_eval.md`, `registration_latency_10000.md`; `evaluation-report.md` section 5; PR #12 CI run logs (RDKit install lines in the docker job, `518 passed, 40 xfailed` in the tests job); `services/compound-registrar/Dockerfile` (health check, single uvicorn worker); `stage4-integration-proposal/README.md` (scratch-copy results).

## 7. Backend integration dependencies

These need Rohan, because the files are his: `app/config.py`, `app/main.py`, the Dockerfile, the CI workflow, the README and `tests/conftest.py`.

**B1. The RDKit engine is not wired into the service** (Integration dependency)
- *What:* `Settings.chemistry_engine` still allows only `"mock"`, and `build_engine` and `build_similarity_index` only build the mock objects. The wiring is proposed as diffs 01 to 04 in `docs/compound-registrar/stage4-integration-proposal/` and is not applied. Diff 04 (RDKit as the default) must wait until the CI docker job has passed with diffs 01 to 03.
- *Impact:* the running API refuses any structure outside the seven contract fixtures ("the mock does not know it"). A live RDKit demo through the API is not possible until the diffs are applied.
- *Sprint acceptance:* the acceptance criteria were measured with the engine in the harness (the five submission-level ones) and in-process (latency), but the brief also asks for a live API demo.
- *With another week (really: now):* Rohan applies diffs 01 to 03, CI verifies, then diff 04.

**B2. 40 strict xfails wait for the wiring** (Integration dependency)
- *What:* `tests/test_integration_rdkit.py` has 49 tests: 9 pass and 40 are strict xfails, with a visible reason, that become ordinary tests once the wiring exists. In a scratch copy with the diffs applied all 49 pass and the full suite is 555 passed.
- *Impact:* until then, the integration behaviour is verified only in the scratch copy.
- *Sprint acceptance:* no.
- *With another week:* nothing to add on our side beyond the wiring.

**B3. No engine version is stored with registry rows** (Confirmed)
- *What:* the database does not record which engine produced a row. A database created under the mock engine should not be reused with the RDKit engine. The index rebuild at startup fails fast if a stored SMILES cannot be parsed.
- *Impact:* a mixed database could misbehave; this is untested.
- *Sprint acceptance:* no.
- *With another week:* record the engine version per registration, which needs a backend change.

**B4. Index update after commit; stale documentation** (Confirmed)
- *What:* a new parent is added to the in-memory index after its transaction commits (`registration.py`). If that call ever failed, the client would get an error for a registration that is stored, until the next restart. It cannot happen with the RDKit engine's own canonical parents, but it was not tested. The service README and `chemistry-engine-interface.md` still describe the mock as current.
- *Impact:* low.
- *Sprint acceptance:* no.
- *With another week:* a test for the failure path, and README updates after the wiring.

Evidence: `services/compound-registrar/app/config.py`, `app/main.py`, `app/services/registration.py` (lines 121 to 123), `tests/test_integration_rdkit.py`; `stage4-integration-proposal/README.md`; `PROJECT_STATE.md` (current status); PR #7 review notes.

## 8. Audit, override and form-ID decisions that remain unresolved

**U1. Form-ID namespace and serialisation** (Unresolved)
- *What:* the service uses a placeholder UUIDv5 namespace (`6f1c2a5e-8d3b-5f4a-9c7e-2b1d0a9e8f7c`, "PROPOSED" in `config.py`). The namespace found for the contract fixtures is `3c444816-1746-5870-80a1-48342cb3818c`, but the exact name string used to build those UUIDs is unknown and must not be guessed. No test compares generated IDs with the fixture IDs. The database is append-only, so IDs created now can never be corrected.
- *Impact:* generated `form_id` values will not match the fixtures; they are stable and unique on their own.
- *Sprint acceptance:* "same submission twice gives the same ID" is met (self-consistency). Fixture parity is neither met nor testable today.
- *With another week:* find the fixture generator or agree a serialisation with the contract owner, then align the namespace before any real data exists.

**U2. Audit scope** (Unresolved)
- *What:* audit entries are written for new parents, new forms and overrides. `DUPLICATE` and `REJECTED` results write nothing, because neither creates a record. The audit requirements list this as an open point; the brief says "an audit entry for every registration" and "any action that creates or changes a record".
- *Impact:* no record of rejected or duplicate attempts.
- *Sprint acceptance:* possibly, depending on how the brief is read.
- *With another week:* get a decision from the lead; if wanted, add an attempt log.

**U3. What an admin override does** (Unresolved)
- *What:* the brief says only "override a duplicate decision with a reason". The service treats an override as an acknowledgement: same IDs, no new record, one audit entry. This is implemented as a proposal, pending lead confirmation. A refused override (403) is not audited. Which JWT claim identifies "who", and whether the audit store is shared, are also open.
- *Impact:* an admin cannot force a second registration; if that was the intent, the behaviour is wrong.
- *Sprint acceptance:* possibly.
- *With another week:* confirm the meaning with the lead and adjust.

Other open chemistry questions are listed in `docs/compound-registrar/decisions.md` (parser policy, zwitterions, counterion and fragment rules, metals, isotope-created stereocentres, tautomers, rounding versus tie order, the radiometal reading, chemist review of the labels).

Evidence: `services/compound-registrar/app/config.py` (namespace comment); `docs/compound-registrar/audit-requirements.md` section 5 (open points 1 to 5); `docs/compound-registrar/chemistry-engine-interface.md` (the `form_id` open question); `app/services/registration.py`; `decisions.md`; `PROJECT_STATE.md` (Unresolved).

## 9. What we would do with one more week, in order

None of this has been done.

1. Wire the RDKit engine into the service with Rohan (diffs 01 to 04), run `scripts/smoke_rdkit.py` in the container, and let CI run the 40 waiting tests. (B1, B2, P2, P3)
2. Settle the form-ID namespace and serialisation, and decide the audit and override questions with the lead. (U1 to U3)
3. Chemist review of the labels and of the stereo, zwitterion, tautomer and radiometal questions; publish a corrected, versioned label set. (D1, D3, S3, S4, C4, T1, S6)
4. Decide tautomer and zwitterion identity, then test tautomer canonicalisation against the challenge items before changing anything. (T1, C4)
5. Broaden the data: real drawing variants, tautomers, isotope duplicates and positions, labelled salts, more edit types, ChEMBL structures, a second oracle. (D2, D4, D5, S5)
6. Similarity: an interface revision for exact-match-first ties, count-fingerprint experiments, and a larger ranking ground truth. (M1, M2)
7. Measure in Docker and on Linux, above 10,000 parents and under load. (P1, M3)
8. Contract proposals: a label for pseudo-asymmetric centres, form-level properties, and several metals if wanted. (S2, C5, C3)
9. Smaller items: a size-aware parse instead of the 2,000-character cap, engine version stored per registration, a verification script for the evidence files, and README updates. (C1, B3, B4, D6)
