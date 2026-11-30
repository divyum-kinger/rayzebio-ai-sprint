# Decisions: Team A, Compound Registrar

Moved here from `DECISIONS.md` at the repository root. References to `DECISIONS.md` in the frozen Stage 3 artifacts (report, raw results, freeze record) mean this file.

## Agreed decisions
1. **Sprint prototype, not production software.** Acceptance is the brief's criteria on the 400 labelled submissions (the sprint task brief, kept outside the repository).
2. **RDKit** is the chemistry library for analysis (version pinned at 2025.09.2).
3. **`ChemistryEngine` and backend registration logic stay separate.** The engine analyses; the backend decides, issues IDs, stores and audits.
4. **Similarity configuration:** Morgan fingerprints, radius 2, 2048 bits, `includeChirality=True`, Tanimoto. Chirality approved 2026-11-28 after a dev-split probe (stereo-blind: the exact parent ranked first in 0 of 10 stereo cases because its stereoisomer tied at 1.0; with chirality 10 of 10).
5. **Existing API contracts and fixtures are preserved.** Changes after the freeze need a written note, lead agreement and a schema version bump.
6. **Scope discipline:** implement only explicit brief requirements, contract requirements, or necessary tests.
7. **Unresolved edge cases are documented as limitations**, not used as a reason to expand scope automatically.
8. **One metal per structure, for this sprint.** The current `FormComponents` contract holds a single metal (Lu or Ac), so a submission with two or more metal ions is rejected as `INVALID_STRUCTURE`. Agreed 2026-11-28; revisit only with a contract change.

9. **Isotope position is part of form identity.** Each ligand isotope label records the carrying atom's position (`atom_index`) in the parent's canonical SMILES; symmetric atoms take the lowest position in their symmetry class; `count` is the number of labelled atoms on that heavy atom (CD3 gives H, 2, count 3). Agreed 2026-11-28. Known limit: one D on each of two equivalent methyls and two D on one methyl give the same label.
10. **Isotope removal warning wording:** `Isotope label 13C x1 removed to derive the parent; the form keeps it.` One warning per isotope (element and mass), with the total count. Agreed 2026-11-28 (no fixture covers it).
11. **Pseudo-asymmetric centres (CIP r/s) are NOT mapped to R or S.** The contract enum has only R, S and UNDEFINED, so they are reported as `UNDEFINED` with a warning saying the structure does specify the centre; the parent's canonical SMILES keeps the configuration, so identity is unaffected. A representational limitation, not a chemistry claim. Agreed 2026-11-28.
12. **Genuinely unspecified stereochemistry is reported as `UNDEFINED`** (stereocentres and double bonds), without a warning. Agreed 2026-11-28.
13. **Flat and specified stereo on one skeleton are separate parents that share a `stereo_key`** (stereo relatives, never merged). Agreed 2026-11-28.
14. **RDKit dependency:** `rdkit==2025.09.2` is added to `services/compound-registrar/requirements.txt` in the Team A RDKit pull request, for Rohan's review (approved 2026-11-28 as a change coordinated with him). numpy and Pillow, which RDKit pulls in, are not pinned independently (agreed). Installing RDKit in the Docker image is not yet verified: that check is the CI docker job of that pull request.
15. **Evaluation method (Stage 3, agreed 2026-11-28).** Three separate layers: engine correctness, cumulative backend decisions, similarity ranking and performance. Registration is run free-running and teacher-forced (plus a backend-only run with label-derived analyses). Baseline = naive whole-string canonical SMILES (`scripts/baseline_engine.py`, behaviour documented in the file). A fixed-seed challenge set carries a basis per item (independent, consistency with our own decisions, documented limitation). PR #8 data was read from its branch for the Stage 3 run; after the merge the evaluation scripts default to `data/compound-registrar/` (`--data-dir` and `ref=` still override), and the freeze verifier accepts LF or CRLF line endings so that a freeze made on Windows also verifies on Linux (agreed 2026-11-29). Dev split for any choice, eval split reported once after a freeze record (`scripts/freeze_evaluation.py`; no commit existed at the time, so tree state plus file hashes were recorded). Failure examples are never invented; baseline and final-engine failures are labelled separately.
16. **Similarity index and ordering stay as approved; Tanimoto 1.0 is not identity.** Keep Morgan r2 / 2048 / chirality / Tanimoto with ties ordered by `registration_id`, and keep the interface's ordering text unchanged. Distinct parents can share an identical fingerprint (DOTA and DO3A; flat versus specified stereo that radius 2 cannot see), so a score of 1.0 does NOT guarantee chemical identity and can leave the exact parent ranked second. Similarity only ranks candidates. Registration identity and duplicate decisions come from the canonical parent and form components, never from a similarity score. The evaluation reports exact-parent rank 1, presence in the top-score tie group, rank and MRR separately. Agreed 2026-11-29.
17. **Stage 4 engine selection (agreed 2026-11-29).** Final behaviour: RDKit becomes the application default after integration verification; mock stays selectable with `REGISTRAR_CHEMISTRY_ENGINE=mock`; the Docker image and demo use RDKit; mock-specific tests select mock explicitly. The default is NOT switched until the integration tests and the Docker/CI verification pass. Until then the code default stays `mock` and the image selects `rdkit` by `ENV`. Edits to Rohan's files need his agreement. numpy and Pillow are not pinned independently.

## Unresolved questions (not decisions)
Form identity and IDs
- Form-ID UUID name serialisation compatible with the fixtures (needs Rohan). The namespace found in earlier investigation is `3c444816-1746-5870-80a1-48342cb3818c`; the exact UUIDv5 name string is unknown. Do not guess.

Chemistry (see `docs/compound-registrar/radiometal-representation.md` section 4 for the contract's own open list)
- Tanimoto 1.0 is not identity: settled as decision 16 (kept as is, documented). Whether a later version should add an exact-SMILES tie-break or count fingerprints remains open for any future interface revision.
- Parser policy: empty input, whitespace, CXSMILES, name suffixes, dummy atoms, lone counterion or lone metal (RDKit accepts several by default).
- Zwitterions: RDKit's Uncharger neutralises them, merging with the neutral drawing. Confirm this is wanted.
- Counterion and fragment rules: HCl drawing forms, covalent sodium, water and solvates, labelled salts, unknown fragments.
- Metals: allowed mass numbers per element, charge-balance checks, covalent metal bonds.
- Isotope-created stereocentres, tautomers.
- Tanimoto rounding (4 dp) versus tie-break order and clamping to 1.0. `RdkitSimilarityIndex` currently orders by the ROUNDED score (equal displayed scores tie-break by `registration_id`), whereas the mock orders by the raw score. An implementation assumption, not an agreed decision.
- Exact reading of the radiometal representation, which is marked provisional.
- Chemistry review of the 400 evaluation labels (isotopes, salts, stereoisomers).
