# Compound Registrar fixtures

Sample responses for `contracts/compound.schema.json` (draft `1.0.0-draft.1`). **Status: draft, pending Kauseyo approvals and Aatish's chemistry answers.** All values are illustrative examples built from public molecules.

## Required response fixtures

Each file is a full `POST /api/v1/ai/compound-registrar/register` response envelope. It validates against the schema root (the envelope) and against `#/$defs/RegisterResponse`.

| File | Decision | Submission | Result |
|---|---|---|---|
| `01_register_new_parent.response.json` | `NEW_PARENT` | (E)-tamoxifen | New parent `RZ-000003`, flagged as a stereo relative of `RZ-000001` |
| `02_register_duplicate.response.json` | `DUPLICATE` | DOTATATE acetate, drawn as an ion pair with shuffled atom order | Existing `RZ-000002` ACETATE form returned |
| `03_register_new_salt_form.response.json` | `NEW_SALT_FORM` | DOTATATE + trifluoroacetic acid | New TFA form under `RZ-000002` |
| `04_register_new_labelled_form.response.json` | `NEW_LABELLED_FORM` | DOTATATE with `[177Lu+3]` | New Lu-177 form under `RZ-000002` |
| `05_register_rejected.response.json` | `REJECTED` | `C(C)(C)(C)(C)C` (pentavalent carbon) | `INVALID_STRUCTURE`, no ID issued, HTTP 200 with `success: true` |

## API-level error fixture

| File | HTTP | Envelope | Shows |
|---|---|---|---|
| `06_register_api_error_422.response.json` | 422 | `success: false`, `data: null`, `error.code: VALIDATION_ERROR` | A malformed `POST /register` request (field `smiles` missing). The request failed before any chemistry was run. |

This is not a chemistry decision. Fixture `05` is a `REJECTED` decision: the request was well formed, so it returns HTTP 200 with `success: true` and a decision. Fixture `06` has no decision at all. The HTTP status is not part of the body, so it is recorded here. The fixture validates against the schema root and `#/$defs/RegisterResponse`. The error codes are proposed and need agreeing with Teams B and C. Other API errors (401, 403, 404, 500, and the similarity-only 422 `INVALID_STRUCTURE`) are described in `x-error-model` but have no fixture.

## Additional test: T3 protonation invariance

`scenarios/T3_dotatate_protonation.json` is an extra test and does not replace any of the five fixtures above. Two Lu-177 DOTATATE drawings with different protonation must land on the same parent, the same normalised components and the same `form_id`, and the second registration returns `DUPLICATE`. The first stored submission must stay unchanged. The file holds three steps (register A, register B, read back) with the expected response for each, and assertions `T3.1` to `T3.9`. Step 1 is identical to fixture `04`.

The scenario file format and location are **proposed** (Kauseyo). The T1 to T10 scenario suite is not created yet.

## Registry story

The fixtures describe one registry in time order, so IDs and parent/form relationships agree across files.

| Parent | Compound | Forms (identity components) |
|---|---|---|
| `RZ-000001` | (Z)-tamoxifen | BASE (submitted). Existing before fixture 01. |
| `RZ-000002` | DOTATATE | BASE (derived from the ACETATE form), ACETATE `{ACETATE: 1}` (existing before 02), TFA `{TFA: 1}` (added by 03), LABELLED `metal {Lu, 177}` (added by 04) |
| `RZ-000003` | (E)-tamoxifen | BASE (submitted). Created by fixture 01. |

- A form's identity is its parent registration ID plus the normalised metal and mass number, counterion codes and counts, and ligand isotope labels. The submitted SMILES is kept for display only. Fixture 02 shows this: its `submitted_smiles` differs from the stored ACETATE form and it still resolves to that form.
- `form_id` values are opaque. Here they are deterministic UUIDv5 values built from the form identity, so the same form has the same `form_id` in every file. The service's generation method is proposed.
- The BASE form of `RZ-000002` is derived from the ACETATE form (`submitted_smiles: null`, `derived_from_form_id` set), because DOTATATE was first registered as a salt. A BASE is never invented.
- Fixtures 02, 03 and 04 show `RZ-000002` accumulating forms. Earlier forms never change.

## Sources (public data only)

| Structure | PubChem CID | InChIKey |
|---|---|---|
| DOTATATE (oxodotreotide) | 11170867 | `QVFLVLMYXXNJDT-CSBVGUNJSA-N` |
| (Z)-tamoxifen | 2733526 | `NKANXQFJJICGDU-QPLCGJKRSA-N` |
| (E)-tamoxifen | 3032583 | `NKANXQFJJICGDU-OCEACIFDSA-N` |

RDKit reproduces each InChIKey from the SMILES used here. The ion-pair, deprotonated and Lu-177 drawings were generated from the DOTATATE structure with RDKit, and the (E)-tamoxifen SMILES differs from the (Z) SMILES only in one double-bond direction. The salt drawings append the counterion's SMILES to the PubChem string. None were typed by hand. Lu-177 DOTATATE here is a synthetic example. It is not RYZ101 (Ac-225 DOTATATE) data, and no Ac-225 structure appears in these files.

## What is provisional or not covered

- **Radiometal representation** (a separate charged ion, no metal-chelator bonds) follows Aatish's rule but remains provisional per the team decision. The `warnings` text in fixture 04 says so. The confirmed rules and the open questions are in `docs/compound-registrar/radiometal-representation.md`.
- **Audit entries** are internal and not part of the contract. The requirement is in `docs/compound-registrar/audit-requirements.md`.
- **Not shown in the fixtures** (supported by the schema and covered by the validation checks): natural Lu with `mass_number: null`, ligand isotope labels, `UNKNOWN_FRAGMENT` and `UNSUPPORTED_METAL` rejections, the override echo, and the API errors other than fixture `06` (401, 403, 404, 500, similarity-only 422).
- **Open chemistry questions for Aatish**: isotope-label position, covalent metal bonds, charge balance, allowed mass numbers per element, multiple metals, water and solvates, labelled salts, isotope-created stereocentres, tautomers.
- **Message wording** in `reason` and `warnings` is illustrative. The `reason` for fixture 05 is RDKit's sanitisation message.
- **Reproducibility.** Canonical SMILES, formulas, molecular weights (3 decimal places) and stereo labels were produced with RDKit 2025.09.2 on Python 3.11. Regenerate them under the team's pinned environment before the contract is frozen, because an RDKit upgrade can change canonical strings.
- **Validation harness.** The checks (schema, every fixture, the T3 scenario, RDKit recomputation of identity, properties and stereochemistry, and endpoint/envelope/decision consistency) ran from outside the repository. Where it should live is not decided.
