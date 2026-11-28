# Layer 1: chemistry engine correctness (`rdkit-2025.09.2`, split: eval)

309 labelled cases plus 207 seed parents. No registry or backend is involved.
Oracle = PR #8's independent parent derivation (same team and library, so agreement shows consistency, not chemical truth).

## Results

| Measure | Result | Internal target |
|---|---|---|
| Invalid cases rejected with the expected reason code | 27/27 = 1.000 [0.875, 1.000] | 100% |
| Valid cases wrongly rejected | 0 of 282 | 0 |
| Components match labels, where labelled (counterions, metal, isotope, form type) | 122/122 = 1.000 [0.969, 1.000] | 100% |
| Parent equals oracle parent | 282/282 = 1.000 [0.987, 1.000] | report |
| Isotope cases: parent equals the unlabelled parent | 20/20 = 1.000 [0.839, 1.000] | 100% |
| Atom-order invariance (random redraws) | 2445/2445 = 1.000 [0.998, 1.000] | 100% |
| Parent is a fixed point of the engine | 489/489 = 1.000 [0.992, 1.000] | 100% |
| Stereo relatives kept as separate parents | 40/40 = 1.000 [0.912, 1.000] | 100% |
| Stereo relatives share a stereo_key | 40/40 = 1.000 [0.912, 1.000] | 100% |

## Pair precision and recall of "same parent"

| Reference | Items | Precision | Recall | Wrongly merged pairs | Wrongly split pairs |
|---|---|---|---|---|---|
| oracle | 489 | 1.0000 | 1.0000 | 0 | 0 |
| InChIKey | 489 | 1.0000 | 0.9852 | 0 | 4 |

Stereo cases by kind: {'E/Z': 4, 'R/S': 36}.
InChIKey review items (engine splits what InChI merges): 1.

## By group (all aspects correct)

| Group | Cases | Fully correct |
|---|---|---|
| duplicate | 56 | 56 |
| invalid | 27 | 27 |
| isotope | 20 | 20 |
| labelled | 22 | 22 |
| labelled-duplicate | 9 | 9 |
| near-miss | 45 | 45 |
| new | 19 | 19 |
| salt | 52 | 52 |
| salt-duplicate | 19 | 19 |
| stereo | 40 | 40 |

## Failures (0; up to 12 examples per aspect)

None.
