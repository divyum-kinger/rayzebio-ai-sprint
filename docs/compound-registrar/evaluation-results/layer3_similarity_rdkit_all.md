# Layer 3: similarity (`morgan-r2-2048-chiral-tanimoto`, split: all)

360 queries against the label-advanced registry (seed plus earlier cases).

**Read this first.** A Tanimoto of 1.0 does NOT guarantee chemical identity: distinct parents can have identical Morgan fingerprints (examples below), and ties are ordered by `registration_id`, so the exact parent can rank second. Similarity only ranks candidates. Registration identity and duplicate decisions come from the canonical parent and form components, never from a similarity score (DECISIONS.md #16). The ordering contract is unchanged.

| Measure | Result [95% Wilson] | Internal target |
|---|---|---|
| Exact parent at rank 1 with Tanimoto 1.0 (own redrawn, salt, labelled or isotope drawing) | 223/225 = 0.991 [0.968, 0.998] | >= 0.99 |
| Exact parent inside the top-score tie group | 225/225 = 1.000 [0.983, 1.000] | report |
| Exact queries whose top-score tie group has more than one parent | 7 of 225 | report |
| Exact parent: mean reciprocal rank | 0.9956 | report |
| Stereo: relative in the top 10 and not scored 1.0 | 50/50 = 1.000 [0.929, 1.000] | report |
| Stereo: relative ranked first | 49/50 = 0.980 [0.895, 0.996] | report |
| Near-miss: source parent in the top 10 | 46/46 = 1.000 [0.923, 1.000] | report |
| Near-miss: source parent ranked first | 43/46 = 0.935 [0.825, 0.978] | report |
| Near-miss: mean reciprocal rank | 0.967 | report |
| New compounds with no hit at 1.0 | 25/25 = 1.000 [0.867, 1.000] | 100% |
| Ordering-rule violations (sorted, <= 1.0, 4 dp, tie order) | 0 of 360 | 0 |
| Differences from a direct pair-by-pair RDKit computation | 0 of 360 | 0 |

Exact-parent rank counts: {'1': 223, '2': 2}.
Near-miss cases whose source parent could not be resolved by name: 14.

Exact parent NOT ranked first (2 shown): `c172` (salt) rank 2 top [('RZ-000018', 1.0), ('RZ-000020', 1.0), ('RZ-000021', 0.2609)]; `c383` (salt) rank 2 top [('RZ-000168', 1.0), ('RZ-000169', 1.0), ('RZ-000069', 0.3269)]


## Failures (2; first 12 shown)

- `c172` (salt, exact): top hits [('RZ-000018', 1.0), ('RZ-000020', 1.0), ('RZ-000021', 0.2609)]  
  submitted: `C(N1CCN(CCN(CC1)CC(O)=O)CC(=O)O)C(O)=O.Cl`
- `c383` (salt, exact): top hits [('RZ-000168', 1.0), ('RZ-000169', 1.0), ('RZ-000069', 0.3269)]  
  submitted: `C1N([C@H](c2ccccc2)c2ccc(cc2)Cl)CCN(C1)CCOCC(=O)O.Cl`

## Distinct parents with identical fingerprints (score 1.0 to each other)

**seed registry**: 207 distinct parents; 3 groups (6 structures) share a fingerprint: 1 constitutional (different structures: repeated groups, swapped substituents or longer chains that radius 2 cannot tell apart) and 2 stereo-only (same skeleton, stereo that Morgan radius 2 cannot see).

Constitutional examples:
- `O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC1` | `O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CC1`

Flat versus specified stereo examples:
- `COc1ccc2nc(S(=O)Cc3ncc(C)c(OC)c3C)[nH]c2c1` | `COc1ccc2nc([S@@](=O)Cc3ncc(C)c(OC)c3C)[nH]c2c1`
- `O=C(O)COCCN1CCN(C(c2ccccc2)c2ccc(Cl)cc2)CC1` | `O=C(O)COCCN1CCN([C@H](c2ccccc2)c2ccc(Cl)cc2)CC1`

