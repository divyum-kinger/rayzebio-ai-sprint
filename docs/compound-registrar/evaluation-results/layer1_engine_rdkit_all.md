# Layer 1: chemistry engine correctness (`rdkit-2025.09.2`, split: all)

400 labelled cases plus 207 seed parents. No registry or backend is involved.
Oracle = PR #8's independent parent derivation (same team and library, so agreement shows consistency, not chemical truth).

## Results

| Measure | Result | Internal target |
|---|---|---|
| Invalid cases rejected with the expected reason code | 40/40 = 1.000 [0.912, 1.000] | 100% |
| Valid cases wrongly rejected | 0 of 360 | 0 |
| Components match labels, where labelled (counterions, metal, isotope, form type) | 155/155 = 1.000 [0.976, 1.000] | 100% |
| Parent equals oracle parent | 360/360 = 1.000 [0.989, 1.000] | report |
| Isotope cases: parent equals the unlabelled parent | 25/25 = 1.000 [0.867, 1.000] | 100% |
| Atom-order invariance (random redraws) | 2835/2835 = 1.000 [0.999, 1.000] | 100% |
| Parent is a fixed point of the engine | 567/567 = 1.000 [0.993, 1.000] | 100% |
| Stereo relatives kept as separate parents | 50/50 = 1.000 [0.929, 1.000] | 100% |
| Stereo relatives share a stereo_key | 50/50 = 1.000 [0.929, 1.000] | 100% |

## Pair precision and recall of "same parent"

| Reference | Items | Precision | Recall | Wrongly merged pairs | Wrongly split pairs |
|---|---|---|---|---|---|
| oracle | 567 | 1.0000 | 1.0000 | 0 | 0 |
| InChIKey | 567 | 1.0000 | 0.9907 | 0 | 4 |

Stereo cases by kind: {'E/Z': 4, 'R/S': 46}.
InChIKey review items (engine splits what InChI merges): 1.

## By group (all aspects correct)

| Group | Cases | Fully correct |
|---|---|---|
| duplicate | 70 | 70 |
| invalid | 40 | 40 |
| isotope | 25 | 25 |
| labelled | 30 | 30 |
| labelled-duplicate | 15 | 15 |
| near-miss | 60 | 60 |
| new | 25 | 25 |
| salt | 60 | 60 |
| salt-duplicate | 25 | 25 |
| stereo | 50 | 50 |

## Failures (0; up to 12 examples per aspect)

None.
