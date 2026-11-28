# Layer 2: registration decisions (`rdkit-2025.09.2`, split: eval)

309 labelled cases in the split; the registry is cumulative (seed of 207 parents, cases applied in order).

## Free-running (engine decides, registry follows its own decisions)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 84/84 = 1.000 [0.956, 1.000] | >= 0.95 |
| Duplicate recall | 84/84 = 1.000 [0.956, 1.000] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 40 | 0 |
| Invalid rejected with a reason | 27/27 = 1.000 [0.875, 1.000] | 100% |
| Overall decision accuracy | 309/309 = 1.000 [0.988, 1.000] | report |
| Same submission twice, same ID | 282/282 = 1.000 [0.987, 1.000] | all |

| Group | Cases | Correct |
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

Stereo cases by kind: E/Z: 0 merged of 4, R/S: 0 merged of 36.

Failures: 0.

## Teacher-forced (engine decides each case on the label-correct registry)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 84/84 = 1.000 [0.956, 1.000] | >= 0.95 |
| Duplicate recall | 84/84 = 1.000 [0.956, 1.000] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 40 | 0 |
| Invalid rejected with a reason | 27/27 = 1.000 [0.875, 1.000] | 100% |
| Overall decision accuracy | 309/309 = 1.000 [0.988, 1.000] | report |

| Group | Cases | Correct |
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

Stereo cases by kind: E/Z: 0 merged of 4, R/S: 0 merged of 36.

Failures: 0.

## Backend-only (label-derived analyses; the engine is not involved)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 84/84 = 1.000 [0.956, 1.000] | >= 0.95 |
| Duplicate recall | 84/84 = 1.000 [0.956, 1.000] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 40 | 0 |
| Invalid rejected with a reason | 27/27 = 1.000 [0.875, 1.000] | 100% |
| Overall decision accuracy | 309/309 = 1.000 [0.988, 1.000] | report |

| Group | Cases | Correct |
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

Stereo cases by kind: E/Z: 0 merged of 4, R/S: 0 merged of 36.

Failures: 0.

Label-derived analyses used the engine's components for 412 distinct unlabelled submissions (duplicate, near-miss, new and stereo cases carry no component labels).
