# Layer 2: registration decisions (`rdkit-2025.09.2`, split: dev)

91 labelled cases in the split; the registry is cumulative (seed of 207 parents, cases applied in order).

## Free-running (engine decides, registry follows its own decisions)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 26/26 = 1.000 [0.871, 1.000] | >= 0.95 |
| Duplicate recall | 26/26 = 1.000 [0.871, 1.000] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 10 | 0 |
| Invalid rejected with a reason | 13/13 = 1.000 [0.772, 1.000] | 100% |
| Overall decision accuracy | 91/91 = 1.000 [0.959, 1.000] | report |
| Same submission twice, same ID | 78/78 = 1.000 [0.953, 1.000] | all |

| Group | Cases | Correct |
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

Stereo cases by kind: R/S: 0 merged of 10.

Failures: 0.

## Teacher-forced (engine decides each case on the label-correct registry)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 26/26 = 1.000 [0.871, 1.000] | >= 0.95 |
| Duplicate recall | 26/26 = 1.000 [0.871, 1.000] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 10 | 0 |
| Invalid rejected with a reason | 13/13 = 1.000 [0.772, 1.000] | 100% |
| Overall decision accuracy | 91/91 = 1.000 [0.959, 1.000] | report |

| Group | Cases | Correct |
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

Stereo cases by kind: R/S: 0 merged of 10.

Failures: 0.

## Backend-only (label-derived analyses; the engine is not involved)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 26/26 = 1.000 [0.871, 1.000] | >= 0.95 |
| Duplicate recall | 26/26 = 1.000 [0.871, 1.000] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 10 | 0 |
| Invalid rejected with a reason | 13/13 = 1.000 [0.772, 1.000] | 100% |
| Overall decision accuracy | 91/91 = 1.000 [0.959, 1.000] | report |

| Group | Cases | Correct |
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

Stereo cases by kind: R/S: 0 merged of 10.

Failures: 0.

Label-derived analyses used the engine's components for 412 distinct unlabelled submissions (duplicate, near-miss, new and stereo cases carry no component labels).
