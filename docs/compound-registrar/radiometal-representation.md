# Compound Registrar: radiometal and form representation

**Status: DRAFT for the contract freeze.** This records how the Compound Registrar represents radiometals, labelled forms and salts, and which chemistry questions are still open. It supports the "decide and document how you represent the chelated radiometal" requirement in the PM sprint brief and the contract in `contracts/compound.schema.json`.

| Label | Meaning |
|---|---|
| **Confirmed** | Stated by the PM sprint brief, the agreed Team A design decisions, or Aatish's chemistry clarifications. |
| **Proposed** | Team A choice that needs Kauseyo's approval. |
| **Provisional** | Chemistry rule not yet resolved with Aatish. Do not rely on it. |

The radiometal representation as a whole stays **provisional** per the team decision, even where individual rules below are confirmed. Exact representation may change, and any change after the contract freeze needs a schema version bump.

## 1. Confirmed rules

### Parent and forms

| # | Rule |
|---|---|
| 1 | The **parent** is the plain neutral ligand-chelator conjugate, with no counterions, metals or isotope labels. |
| 2 | The parent is **derived automatically** from the submitted structure: strip counterions, metals and isotope labels, neutralise the main molecule, then canonicalise. Stereochemistry is kept. |
| 3 | Every salt, radiolabelled, isotope-labelled and cold metal standard is a **separate form** with its own record. |
| 4 | Every parent has exactly one **BASE** form. A BASE is created only when it can be derived and is never fabricated. |
| 5 | The submitted structure is retained **for display only**. It is never the form identity key and is never changed after the form is created. |

### Radiometal representation

| # | Rule |
|---|---|
| 6 | A radiometal is written as a **separate charged ion with isotope notation**, for example `[177Lu+3]` or `[225Ac+3]`. |
| 7 | There are **no metal-chelator bonds** in the submitted structure. No coordination representation is invented. |
| 8 | Coordinating groups on the chelator are drawn **deprotonated** so the drawing is charge-balanced (for DOTA, the carboxylate arms). |
| 9 | Only **Lu** and **Ac** are supported metals. Any other metal is rejected, naming the offending fragment. |
| 10 | The nuclide is stored as **element and mass number in separate fields**. `mass_number` is required and nullable. `null` means natural abundance and is used for cold natural lutetium. A mass number is never invented. |
| 11 | Cold Lu is a **separate form under the same parent** as Lu-177. |
| 12 | Metals and isotopes are never stripped **silently**. Every removal made to derive the parent is reported in `warnings`. |

### Form identity

A form's identity key is made of normalised components, not of its structure string:

| Component | Schema field | Notes |
|---|---|---|
| Parent registration ID | `identity.registration_id` | `RZ-NNNNNN` |
| Metal element and mass number | `identity.metal` (`{element, mass_number}` or `null`) | `mass_number` required, nullable |
| Counterion codes and counts | `identity.counterions` (code to count, `{}` when none) | Codes: `TFA`, `ACETATE`, `FORMATE`, `CHLORIDE`, `SODIUM` |
| Ligand isotope labels | `identity.isotope_labels` (array, `[]` when none) | Labels on the ligand itself |

| # | Rule |
|---|---|
| 13 | Re-registering the same identity returns the existing record (`DUPLICATE`). |
| 14 | The main molecule is **neutralised before comparison**, so how the ligand is protonated does not change identity. |
| 15 | The approved counterions for this sprint are **TFA, acetate, formate, chloride and sodium**. Neutral and ionic drawings of an approved counterion map to the **same code**. The mappings live in service configuration, not in code. |
| 16 | One acetate and two acetates are different forms (`{ACETATE: 1}` versus `{ACETATE: 2}`). |
| 17 | A fragment that is not an approved counterion, a supported metal or the ligand is **rejected as an unknown fragment**, naming the fragment. |

### Team decisions that apply

- Do not strip metal atoms or isotopes blindly during standardisation.
- Do not invent a radiometal coordination representation.
- Preserve isotope and stereochemical information.
- InChIKey is deferred.
- Document RDKit's limits for coordination chemistry (section 3).

## 2. Worked example: protonation does not change the form

Test T3 (`contracts/fixtures/compound-registrar/scenarios/T3_dotatate_protonation.json`) registers two Lu-177 DOTATATE drawings:

| Drawing | Ligand protonation | Metal |
|---|---|---|
| A | three DOTA-arm carboxylates deprotonated | `[177Lu+3]` |
| B | two DOTA-arm carboxylates and the C-terminal carboxylate deprotonated | `[177Lu+3]` |

Both neutralise to the same parent (`RZ-000002`) with the same components: `metal {Lu, 177}`, `counterions {}`, `isotope_labels []`. The first registration returns `NEW_LABELLED_FORM`. The second returns `DUPLICATE` with the same `form_id`. The stored `submitted_smiles` of the form stays drawing A. Drawing B is a drawing variant used to test identity. It is not a claim about the real coordination state of the complex.

## 3. RDKit limits

These follow from the representation above and from how RDKit works. They apply to the pinned RDKit version only.

1. **No coordination chemistry.** The metal is a separate ion, so nothing models how it binds the chelator. RDKit sanitisation checks valence, not chemical completeness of a radiopharmaceutical. A structure that sanitises is not thereby a correct complex.
2. **Charge balance is only a drawing convention** (rule 8). Whether the service checks it is open (section 4).
3. **Canonical strings can change between RDKit versions.** Parent keys and the atom indices in `stereochemistry` and `isotope_labels` depend on the stored canonical string. Pin RDKit, record its version in `meta.model_version`, and treat an upgrade as a re-keying migration.
4. **Tautomers are not standardised** in this sprint, so different tautomers of one molecule give different parents.
5. **Neutralisation** uses RDKit's Uncharger. Its behaviour on unusual zwitterions has not been reviewed with Aatish.
6. **Molecular properties** are given for the parent only. Properties of a metal-bearing form are not provided.

## 4. Unresolved chemistry decisions (provisional)

These are open and are marked `provisional` or noted in the schema. None is decided here.

| # | Question | Current behaviour in the contract |
|---|---|---|
| 1 | Does the **position** of a ligand isotope label count in identity (for example CD3 on one N-methyl versus the other), or only element, mass number and count? | `atom_index` is optional on `IsotopeLabel` and marked provisional. |
| 2 | **Covalent metal bonds.** Should a covalently drawn sodium (O-Na) be disconnected so it maps to `SODIUM`? Should Lu or Ac bonded to the ligand be rejected or disconnected? | Not decided. `UNSUPPORTED_REPRESENTATION` exists as a provisional reason code. |
| 3 | **Charge balance.** With the main molecule neutralised, should a charge imbalance be rejected, warned about or ignored? | Not enforced by the schema. |
| 4 | **Allowed mass numbers** per element. Proposed: Lu 177 or natural; Ac 225 only (natural actinium does not exist). | The schema allows any positive integer or `null` and does not restrict per element. |
| 5 | **Several metals**, or a metal together with sodium. Proposed: at most one Lu or Ac, with sodium only as a counterion. | Not enforced. |
| 6 | **Edge fragments**: water and other solvates, isotope-labelled counterions, a submission that is only a counterion. | Treated as unknown fragments for now. |
| 7 | **Labelled salts**: a form with both a metal or isotope labels and counterions. | Classified `LABELLED` with counterions allowed. Provisional. |
| 8 | **Isotope-created stereocentres** (for example CHD). | Not handled. |
| 9 | **Form-level molecular properties** (formula and weight of a metal-bearing form). | Not provided. |
| 10 | **Neutralisation method** and **tautomer handling** (section 3, items 4 and 5). | RDKit Uncharger; tautomers not standardised. |

Contract choices that need Kauseyo's approval (proposed, not chemistry): mapping cold natural Lu to `form_type: LABELLED` with decision `NEW_LABELLED_FORM`, because the brief's decision list has no other fit; listing the counterion codes in the schema; and the per-form-type rules in the schema.

## 5. Public data and RYZ101

- Fixtures use public molecules only. Lu-177 DOTATATE in T3 and fixture 04 is a synthetic example built from the public DOTATATE structure (PubChem CID 11170867).
- Ac-225 DOTATATE is RYZ101. No Ac-225 structure appears in any fixture, and nothing here is presented as RYZ101 or ACTION-1 data.
- `Ac` is a supported metal in the schema, as required. The `[225Ac+3]` notation above only illustrates the ion notation.

## 6. Where this appears in the contract

| Rule | Schema definition | Fixtures |
|---|---|---|
| 6 to 11 | `Metal`, `MetalElement` | `04_register_new_labelled_form`, T3 |
| 13 to 16 | `FormIdentity`, `Counterions`, `CounterionCode` | `02_register_duplicate`, `03_register_new_salt_form` |
| Ligand isotope labels | `IsotopeLabel` | schema checks only (no fixture) |
| 1, 2, 4, 5 | `ParentStructureFields`, `Compound`, `CompoundForm` | all registration fixtures |
| 9, 17 | `RejectionReasonCode` (`UNSUPPORTED_METAL`, `UNKNOWN_FRAGMENT`), `offending_fragments` | schema checks only (no fixture) |
| 12 | `RegistrationResult.warnings` | fixtures 02 to 04 |
