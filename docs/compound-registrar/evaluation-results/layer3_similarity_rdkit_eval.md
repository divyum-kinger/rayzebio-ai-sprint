# Layer 3: similarity (`morgan-r2-2048-chiral-tanimoto`, split: eval)

282 queries against the label-advanced registry (seed plus earlier cases).

**Read this first.** A Tanimoto of 1.0 does NOT guarantee chemical identity: distinct parents can have identical Morgan fingerprints (examples below), and ties are ordered by `registration_id`, so the exact parent can rank second. Similarity only ranks candidates. Registration identity and duplicate decisions come from the canonical parent and form components, never from a similarity score (DECISIONS.md #16). The ordering contract is unchanged.

| Measure | Result [95% Wilson] | Internal target |
|---|---|---|
| Exact parent at rank 1 with Tanimoto 1.0 (own redrawn, salt, labelled or isotope drawing) | 176/178 = 0.989 [0.960, 0.997] | >= 0.99 |
| Exact parent inside the top-score tie group | 178/178 = 1.000 [0.979, 1.000] | report |
| Exact queries whose top-score tie group has more than one parent | 6 of 178 | report |
| Exact parent: mean reciprocal rank | 0.9944 | report |
| Stereo: relative in the top 10 and not scored 1.0 | 40/40 = 1.000 [0.912, 1.000] | report |
| Stereo: relative ranked first | 39/40 = 0.975 [0.871, 0.996] | report |
| Near-miss: source parent in the top 10 | 34/34 = 1.000 [0.898, 1.000] | report |
| Near-miss: source parent ranked first | 33/34 = 0.971 [0.851, 0.995] | report |
| Near-miss: mean reciprocal rank | 0.985 | report |
| New compounds with no hit at 1.0 | 19/19 = 1.000 [0.832, 1.000] | 100% |
| Ordering-rule violations (sorted, <= 1.0, 4 dp, tie order) | 0 of 282 | 0 |
| Differences from a direct pair-by-pair RDKit computation | 0 of 282 | 0 |

Exact-parent rank counts: {'1': 176, '2': 2}.
Near-miss cases whose source parent could not be resolved by name: 11.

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

**padded registry (10,000)**: 10,000 distinct parents; 145 groups (318 structures) share a fingerprint: 142 constitutional (different structures: repeated groups, swapped substituents or longer chains that radius 2 cannot tell apart) and 3 stereo-only (same skeleton, stereo that Morgan radius 2 cannot see).

Constitutional examples:
- `O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC1` | `O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CC1`
- `O=C1[C@H](CC[C@H](O)c2ccc(Cl)cc2)[C@@H](c2ccc(O)cc2)N1c1ccc(F)cc1` | `O=C1[C@H](CC[C@H](O)c2ccc(F)cc2)[C@@H](c2ccc(O)cc2)N1c1ccc(Cl)cc1`
- `COc1ccc(CCC(=O)NCCCCCC(=O)NCCCC[C@H](NC(=O)N[C@@H](CCC(=O)O)C(=O)O)C(=O)O)cc1CN(CCN(CC(=O)O)Cc1cc(CCC(=O)O)...` | `COc1ccc(CCC(=O)O)cc1CN(CCN(CC(=O)O)Cc1cc(CCC(=O)NCCCCCC(=O)NCCCC[C@H](NC(=O)N[C@@H](CCC(=O)O)C(=O)O)C(=O)O)...`
- `CCCOC(=O)C1=C(COCCN)N(C)C(C)=C(C(=O)OCC)C1c1ccccc1Cl` | `CCCOC(=O)C1=C(C)N(C)C(COCCN)=C(C(=O)OCC)C1c1ccccc1Cl`
- `CCOc1ccc([C@@H]2[C@@H](CC[C@H](O)c3ccc(F)cc3)C(=O)N2c2ccc(Cl)cc2)cc1` | `CCOc1ccc([C@@H]2[C@@H](CC[C@H](O)c3ccc(Cl)cc3)C(=O)N2c2ccc(F)cc2)cc1`
- `CCCCCCS(=O)(=O)Nc1ccc(F)c(C(=O)c2c[nH]c3ncc(-c4ccc(F)cc4)cc23)c1F` | `CCCCCCCS(=O)(=O)Nc1ccc(F)c(C(=O)c2c[nH]c3ncc(-c4ccc(F)cc4)cc23)c1F` | `CCCCCCCCS(=O)(=O)Nc1ccc(F)c(C(=O)c2c[nH]c3ncc(-c4ccc(F)cc4)cc23)c1F`

Flat versus specified stereo examples:
- `COc1ccc2nc(S(=O)Cc3ncc(C)c(OC)c3C)[nH]c2c1` | `COc1ccc2nc([S@@](=O)Cc3ncc(C)c(OC)c3C)[nH]c2c1`
- `O=C(O)COCCN1CCN(C(c2ccccc2)c2ccc(Cl)cc2)CC1` | `O=C(O)COCCN1CCN([C@H](c2ccccc2)c2ccc(Cl)cc2)CC1`
- `CCOc1c(C)cnc(C[S@](=O)c2nc3ccc(OC)cc3[nH]2)c1C` | `CCOc1c(C)cnc(CS(=O)c2nc3ccc(OC)cc3[nH]2)c1C`


## Performance with 10,000 registered parents (`morgan-r2-2048-chiral-tanimoto`)

Build time 5.94 s. Padded file SHA-256 `b09171087d6081bd...`. Hardware: Intel64 Family 6 Model 186 Stepping 2, GenuineIntel, Python 3.11.9, RDKit 2025.09.2, Windows-10-10.0.26300-SP0. Top-10 per query, 10 warm-up queries discarded.

| Path | p50 ms | p95 ms | p99 ms | max ms | Queries |
|---|---|---|---|---|---|
| index only, indexed structures as queries | 10.0 | 13.6 | 27.9 | 36.2 | 200 |
| index only, new structures as queries | 9.7 | 12.8 | 14.4 | 25.3 | 142 |
| end to end POST /search/similarity, indexed queries | 20.1 | 30.5 | 40.5 | 55.9 | 200 |
| end to end POST /search/similarity, new queries | 19.6 | 26.6 | 40.8 | 72.5 | 142 |

Worst p95 across the four rows: 30.5 ms against the brief's 500 ms target: **met**.
