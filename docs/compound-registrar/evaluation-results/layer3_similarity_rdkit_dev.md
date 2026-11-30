# Layer 3: similarity (`morgan-r2-2048-chiral-tanimoto`, split: dev)

78 queries against the label-advanced registry (seed plus earlier cases).

**Read this first.** A Tanimoto of 1.0 does NOT guarantee chemical identity: distinct parents can have identical Morgan fingerprints (examples below), and ties are ordered by `registration_id`, so the exact parent can rank second. Similarity only ranks candidates. Registration identity and duplicate decisions come from the canonical parent and form components, never from a similarity score (DECISIONS.md #16). The ordering contract is unchanged.

| Measure | Result [95% Wilson] | Internal target |
|---|---|---|
| Exact parent at rank 1 with Tanimoto 1.0 (own redrawn, salt, labelled or isotope drawing) | 47/47 = 1.000 [0.924, 1.000] | >= 0.99 |
| Exact parent inside the top-score tie group | 47/47 = 1.000 [0.924, 1.000] | report |
| Exact queries whose top-score tie group has more than one parent | 1 of 47 | report |
| Exact parent: mean reciprocal rank | 1.0000 | report |
| Stereo: relative in the top 10 and not scored 1.0 | 10/10 = 1.000 [0.722, 1.000] | report |
| Stereo: relative ranked first | 10/10 = 1.000 [0.722, 1.000] | report |
| Near-miss: source parent in the top 10 | 12/12 = 1.000 [0.757, 1.000] | report |
| Near-miss: source parent ranked first | 10/12 = 0.833 [0.552, 0.953] | report |
| Near-miss: mean reciprocal rank | 0.917 | report |
| New compounds with no hit at 1.0 | 6/6 = 1.000 [0.610, 1.000] | 100% |
| Ordering-rule violations (sorted, <= 1.0, 4 dp, tie order) | 0 of 78 | 0 |
| Differences from a direct pair-by-pair RDKit computation | 0 of 78 | 0 |

Exact-parent rank counts: {'1': 47}.
Near-miss cases whose source parent could not be resolved by name: 3.



## Failures (0; first 12 shown)

None.

## Distinct parents with identical fingerprints (score 1.0 to each other)

**seed registry**: 207 distinct parents; 3 groups (6 structures) share a fingerprint: 1 constitutional (different structures: repeated groups, swapped substituents or longer chains that radius 2 cannot tell apart) and 2 stereo-only (same skeleton, stereo that Morgan radius 2 cannot see).

Constitutional examples:
- `O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC1` | `O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CC1`

Flat versus specified stereo examples:
- `COc1ccc2nc(S(=O)Cc3ncc(C)c(OC)c3C)[nH]c2c1` | `COc1ccc2nc([S@@](=O)Cc3ncc(C)c(OC)c3C)[nH]c2c1`
- `O=C(O)COCCN1CCN(C(c2ccccc2)c2ccc(Cl)cc2)CC1` | `O=C(O)COCCN1CCN([C@H](c2ccccc2)c2ccc(Cl)cc2)CC1`

