# Layer 2: registration decisions (`rdkit-2025.09.2`, split: all)

400 labelled cases in the split; the registry is cumulative (seed of 207 parents, cases applied in order).

## Free-running (engine decides, registry follows its own decisions)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 110/110 = 1.000 [0.966, 1.000] | >= 0.95 |
| Duplicate recall | 110/110 = 1.000 [0.966, 1.000] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 50 | 0 |
| Invalid rejected with a reason | 40/40 = 1.000 [0.912, 1.000] | 100% |
| Overall decision accuracy | 400/400 = 1.000 [0.990, 1.000] | report |
| Same submission twice, same ID | 360/360 = 1.000 [0.989, 1.000] | all |

| Group | Cases | Correct |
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

Stereo cases by kind: E/Z: 0 merged of 4, R/S: 0 merged of 46.

Failures: 0.

## Teacher-forced (engine decides each case on the label-correct registry)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 110/110 = 1.000 [0.966, 1.000] | >= 0.95 |
| Duplicate recall | 110/110 = 1.000 [0.966, 1.000] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 50 | 0 |
| Invalid rejected with a reason | 40/40 = 1.000 [0.912, 1.000] | 100% |
| Overall decision accuracy | 400/400 = 1.000 [0.990, 1.000] | report |

| Group | Cases | Correct |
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

Stereo cases by kind: E/Z: 0 merged of 4, R/S: 0 merged of 46.

Failures: 0.

## Backend-only (label-derived analyses; the engine is not involved)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 110/110 = 1.000 [0.966, 1.000] | >= 0.95 |
| Duplicate recall | 110/110 = 1.000 [0.966, 1.000] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 50 | 0 |
| Invalid rejected with a reason | 40/40 = 1.000 [0.912, 1.000] | 100% |
| Overall decision accuracy | 400/400 = 1.000 [0.990, 1.000] | report |

| Group | Cases | Correct |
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

Stereo cases by kind: E/Z: 0 merged of 4, R/S: 0 merged of 46.

Failures: 0.

Label-derived analyses used the engine's components for 412 distinct unlabelled submissions (duplicate, near-miss, new and stereo cases carry no component labels).
