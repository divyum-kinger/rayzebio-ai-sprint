# Compound Registrar: evaluation data

Public (PubChem) structures and synthetic variants of them only. No RayzeBio compounds.

## Files

| File | What | Committed |
|---|---|---|
| `fetch_reference.py` | Downloads the reference parents from PubChem by name (run once; needs network) | yes |
| `reference_parents.csv` | 232 public parents with provenance | yes |
| `generate.py` | Builds everything below from `reference_parents.csv` and a seed (offline) | yes |
| `reference.smi` | Registry seed: 207 parents registered before the cases (brief: at least 150) | yes |
| `labelled.jsonl` | 400 labelled submissions, applied **in order** after the seed | yes |
| `padded_10000.smi` | 10,000 unique structures for the similarity latency test | no, regenerate with `--pad` |

## Reproduce

```powershell
py -3.11 -m venv .venv-data
.\.venv-data\Scripts\Activate.ps1
pip install -r data/compound-registrar/requirements.txt
python data/compound-registrar/generate.py --seed 20261127 --pad 10000
```

The same seed gives byte-identical `reference.smi` and `labelled.jsonl`. `fetch_reference.py` is only needed to refresh the reference set from PubChem; its output is committed so the generator runs offline.

Evaluate and benchmark (from `services/compound-registrar/`, with the RDKit engine configured):

```powershell
python -m scripts.evaluate --cases ../../data/compound-registrar/labelled.jsonl --registry ../../data/compound-registrar/reference.smi --out ../../docs/compound-registrar/evaluation-report.md
python -m scripts.benchmark_similarity --smiles-file ../../data/compound-registrar/padded_10000.smi
```

## Case mix (seed 20261127)

| Group | Cases | Expected decision | How it is built |
|---|---:|---|---|
| `duplicate` | 70 | `DUPLICATE` | A registered parent written with a random atom order (stereo kept) |
| `salt` | 60 | `NEW_SALT_FORM` | Registered parent + approved counterion not yet registered for it. TFA, acetate, formate and HCl only on parents with a basic N; sodium (carboxylate + `[Na+]`) only on parents with a carboxylic acid; x2 only with two such sites |
| `salt-duplicate` | 25 | `DUPLICATE` | A salt form registered earlier in the sequence, redrawn, fragments reordered |
| `labelled` | 30 | `NEW_LABELLED_FORM` | DOTA-type ligand-chelator with Lu-177, Ac-225 or cold Lu: three chelator arms deprotonated, metal as a separate ion, no coordination bonds (`radiometal-representation.md`) |
| `isotope` | 25 | `NEW_LABELLED_FORM` | One 13C, 15N or 2H label on the ligand |
| `labelled-duplicate` | 15 | `DUPLICATE` | A registered labelled form with a different set of carboxylates deprotonated (like fixture T3) |
| `stereo` | 50 | `NEW_PARENT` | One stereocentre inverted, all inverted, or one E/Z flipped; some submitted as HCl salts. Must never be merged |
| `near-miss` | 60 | `NEW_PARENT` | One small edit: methyl added, F/Cl swapped, N- or O-methylation, OH removed, chain extended |
| `new` | 25 | `NEW_PARENT` | Public compounds held out of the registry seed |
| `invalid` | 40 | `REJECTED` | Unbalanced parentheses, unclosed ring, unknown element, five-bond carbon, unsupported metal (Cu, Ga, Y, In), unknown fragment |

Totals: 110 DUPLICATE, 135 NEW_PARENT, 60 NEW_SALT_FORM, 55 NEW_LABELLED_FORM, 40 REJECTED. Split: 91 dev, 309 eval (fixed by case ID hash).

## Data dictionary

`reference_parents.csv`

| Column | Meaning |
|---|---|
| `name` | Name used for the PubChem lookup |
| `compound_class` | `somatostatin_analogue`, `psma_ligand`, `chelator`, `rpt_other` or `drug` |
| `pubchem_cid` | PubChem compound ID |
| `smiles` | PubChem isomeric SMILES (stereo included) |
| `molecular_formula` | From PubChem |
| `source`, `source_url`, `retrieved` | Provenance |

Kept only if RDKit parses it, it is one fragment, net neutral, metal-free and unlabelled.

`labelled.jsonl` (one JSON object per line)

| Field | Meaning |
|---|---|
| `id` | `c001` ... `c400`, in submission order |
| `group` | Case group (table above) |
| `smiles` | The submitted structure |
| `expected_decision` | `NEW_PARENT`, `DUPLICATE`, `NEW_SALT_FORM`, `NEW_LABELLED_FORM` or `REJECTED` |
| `rationale` | Why that decision is expected |
| `parent` | The registered parent it was derived from (name, or a description for generated parents) |
| `split` | `dev` (tune on this) or `eval` (report on this) |
| `counterions`, `metal`, `isotope`, `reason_code` | Present where relevant: the expected form components or rejection code |

## How labels are checked

Labels are built by construction from the registry state at that point in the sequence. `generate.py` then re-derives each case's parent with an independent RDKit standardiser (largest fragment, isotopes removed, neutralised) and fails if any label disagrees: a `NEW_PARENT` whose parent is already known, a form decision whose parent is unknown, or a `REJECTED` case that parses without a fragment reason.

## Limits (to state in the evaluation report)

- Synthetic variants test the rules, not real-world chemist drawing errors.
- Near-misses are single edits; they do not cover tautomers or resonance forms.
- Labelled forms use the provisional radiometal representation. If it changes, regenerate.
- The expected decisions encode Team A's reading of the brief and `radiometal-representation.md`; they need a chemistry review (Ansh) before the numbers are reported.

## Latency feasibility (measured 27 Nov, laptop, not the engine)

Plain RDKit Morgan fingerprints (radius 2, 2048 bits) with `BulkTanimotoSimilarity` over `padded_10000.smi`: build 4.0 s, p50 2.8 ms, p95 3.6 ms per top-10 query (target: p95 < 500 ms).
