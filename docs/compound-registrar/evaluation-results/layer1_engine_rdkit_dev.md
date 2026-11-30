# Layer 1: chemistry engine correctness (`rdkit-2025.09.2`, split: dev)

91 labelled cases plus 207 seed parents. No registry or backend is involved.
Oracle = PR #8's independent parent derivation (same team and library, so agreement shows consistency, not chemical truth).

## Results

| Measure | Result | Internal target |
|---|---|---|
| Invalid cases rejected with the expected reason code | 13/13 = 1.000 [0.772, 1.000] | 100% |
| Valid cases wrongly rejected | 0 of 78 | 0 |
| Components match labels, where labelled (counterions, metal, isotope, form type) | 33/33 = 1.000 [0.896, 1.000] | 100% |
| Parent equals oracle parent | 78/78 = 1.000 [0.953, 1.000] | report |
| Isotope cases: parent equals the unlabelled parent | 5/5 = 1.000 [0.566, 1.000] | 100% |
| Atom-order invariance (random redraws) | 1425/1425 = 1.000 [0.997, 1.000] | 100% |
| Parent is a fixed point of the engine | 285/285 = 1.000 [0.987, 1.000] | 100% |
| Stereo relatives kept as separate parents | 10/10 = 1.000 [0.722, 1.000] | 100% |
| Stereo relatives share a stereo_key | 10/10 = 1.000 [0.722, 1.000] | 100% |

## Pair precision and recall of "same parent"

| Reference | Items | Precision | Recall | Wrongly merged pairs | Wrongly split pairs |
|---|---|---|---|---|---|
| oracle | 285 | 1.0000 | 1.0000 | 0 | 0 |
| InChIKey | 285 | 1.0000 | 1.0000 | 0 | 0 |

Stereo cases by kind: {'R/S': 10}.
InChIKey review items (engine splits what InChI merges): 0.

## By group (all aspects correct)

| Group | Cases | Fully correct |
|---|---|---|
| duplicate | 14 | 14 |
| invalid | 13 | 13 |
| isotope | 5 | 5 |
| labelled | 8 | 8 |
| labelled-duplicate | 6 | 6 |
| near-miss | 15 | 15 |
| new | 6 | 6 |
| salt | 8 | 8 |
| salt-duplicate | 6 | 6 |
| stereo | 10 | 10 |

## Failures (0; up to 12 examples per aspect)

None.
