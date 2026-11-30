# Layer 3: similarity (`mock-trigram`, split: eval)

282 queries against the label-advanced registry (seed plus earlier cases).

**Read this first.** A Tanimoto of 1.0 does NOT guarantee chemical identity: distinct parents can have identical Morgan fingerprints (examples below), and ties are ordered by `registration_id`, so the exact parent can rank second. Similarity only ranks candidates. Registration identity and duplicate decisions come from the canonical parent and form components, never from a similarity score (DECISIONS.md #16). The ordering contract is unchanged.

| Measure | Result [95% Wilson] | Internal target |
|---|---|---|
| Exact parent at rank 1 with Tanimoto 1.0 (own redrawn, salt, labelled or isotope drawing) | 168/178 = 0.944 [0.900, 0.969] | >= 0.99 |
| Exact parent inside the top-score tie group | 178/178 = 1.000 [0.979, 1.000] | report |
| Exact queries whose top-score tie group has more than one parent | 26 of 178 | report |
| Exact parent: mean reciprocal rank | 0.9719 | report |
| Stereo: relative in the top 10 and not scored 1.0 | 21/40 = 0.525 [0.375, 0.671] | report |
| Stereo: relative ranked first | 40/40 = 1.000 [0.912, 1.000] | report |
| Near-miss: source parent in the top 10 | 33/34 = 0.971 [0.851, 0.995] | report |
| Near-miss: source parent ranked first | 25/34 = 0.735 [0.569, 0.854] | report |
| Near-miss: mean reciprocal rank | 0.812 | report |
| New compounds with no hit at 1.0 | 19/19 = 1.000 [0.832, 1.000] | 100% |
| Ordering-rule violations (sorted, <= 1.0, 4 dp, tie order) | 0 of 282 | 0 |
| Differences from a direct pair-by-pair RDKit computation | n/a (mock index) | 0 |

Exact-parent rank counts: {'1': 168, '2': 10}.
Near-miss cases whose source parent could not be resolved by name: 11.

Exact parent NOT ranked first (10 shown): `c071` (labelled) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c086` (labelled) rank 2 top [('RZ-000011', 1.0), ('RZ-000228', 1.0), ('RZ-000013', 0.6456)]; `c090` (labelled-duplicate) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c127` (salt) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c172` (salt) rank 2 top [('RZ-000018', 1.0), ('RZ-000020', 1.0), ('RZ-000019', 0.76)]; `c216` (labelled) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c288` (isotope) rank 2 top [('RZ-000019', 1.0), ('RZ-000021', 1.0), ('RZ-000018', 0.76)]; `c342` (salt) rank 2 top [('RZ-000101', 1.0), ('RZ-000301', 1.0), ('RZ-000100', 0.898)]; `c350` (duplicate) rank 2 top [('RZ-000004', 1.0), ('RZ-000276', 1.0), ('RZ-000313', 0.8148)]; `c382` (isotope) rank 2 top [('RZ-000080', 1.0), ('RZ-000256', 1.0), ('RZ-000253', 0.9412)]


## Failures (30; first 12 shown)

- `c021` (stereo, stereo): top hits [('RZ-000205', 1.0), ('RZ-000204', 0.9535), ('RZ-000214', 0.3333)]  
  submitted: `c1nc2c(cc(cc2)OC)c(c1)[C@H]([C@H]1N2C[C@H]([C@H](CC2)C1)C=C)O.Cl`
- `c030` (stereo, stereo): top hits [('RZ-000148', 1.0), ('RZ-000150', 0.9184), ('RZ-000149', 0.5606)]  
  submitted: `C1=C[C@]2(C)C(CC[C@@H]3[C@H]4CC[C@@](C(CO)=O)([C@]4(C)C[C@H]([C@H]32)O)O)=CC1=O`
- `c031` (stereo, stereo): top hits [('RZ-000221', 1.0), ('RZ-000083', 0.2609), ('RZ-000043', 0.2537)]  
  submitted: `c1c(ccc([C@H]2CCNC[C@@H]2COc2ccc3c(OCO3)c2)c1)F`
- `c054` (stereo, stereo): top hits [('RZ-000011', 1.0), ('RZ-000013', 0.6456), ('RZ-000012', 0.55)]  
  submitted: `C(C1CCC(C(=O)N[C@H](Cc2cc3c(cc2)cccc3)C(NCCCC[C@@H](C(O)=O)NC(N[C@@H](CCC(O)=O)C(O)=O)=O)=O)CC1)NC(CN1CCN(CCN(CC(O)=O)CCN(CC1)CC(O)=O)CC(O)=O)=O`
- `c071` (labelled, exact): top hits [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]  
  submitted: `c1cccc2c(c[nH]c21)C[C@@H]1C(=O)N[C@@H](CCCCN)C(N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC[C@H](C(=O)N[C@@H](Cc2ccc(O)cc2)C(=O)N1)NC([C@H](NC(CN1CCN(CCN(CC([O-])=O)CCN(CC([O-])=O)CC1)CC([O-])=O)=O)Cc1ccccc1)`
- `c076` (stereo, stereo): top hits [('RZ-000088', 1.0), ('RZ-000215', 0.3387), ('RZ-000043', 0.3056)]  
  submitted: `c1c(O[C@H]2CCOC2)ccc(c1)Cc1c(ccc([C@@H]2O[C@H]([C@H]([C@H](O)[C@H]2O)O)CO)c1)Cl`
- `c077` (stereo, stereo): top hits [('RZ-000043', 1.0), ('RZ-000089', 0.375), ('RZ-000209', 0.3485)]  
  submitted: `c1(ccc(cc1)[C@@H](CC[C@H]1C(N(c2ccc(F)cc2)[C@@H]1c1ccc(O)cc1)=O)O)F`
- `c086` (labelled, exact): top hits [('RZ-000011', 1.0), ('RZ-000228', 1.0), ('RZ-000013', 0.6456)]  
  submitted: `C1CN(CCN(CCN(CCN1CC([O-])=O)CC([O-])=O)CC(=O)NCC1CCC(C(=O)N[C@H](Cc2cc3ccccc3cc2)C(NCCCC[C@H](NC(N[C@@H](CCC(=O)O)C(O)=O)=O)C(O)=O)=O)CC1)CC(=O)[O-].[Lu+3]`
- `c088` (stereo, stereo): top hits [('RZ-000110', 1.0), ('RZ-000224', 0.9643), ('RZ-000109', 0.9298)]  
  submitted: `C[C@@H]1[C@@H](O[C@H]2O[C@@H]([C@H]([C@](C2)(OC)C)O)C)[C@@H](C(=O)O[C@@H](CC)[C@](C)(O)[C@@H](O)[C@@H](C(=O)[C@H](C[C@@](C)([C@H]1O[C@@H]1[C@H]([C@H](N(C)C)C[C@@H](O1)C)O)OC)C)C)C.Cl`
- `c090` (labelled-duplicate, exact): top hits [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]  
  submitted: `C1CN(CC([O-])=O)CCN(CC([O-])=O)CCN(CCN1CC([O-])=O)CC(=O)N[C@@H](C(N[C@@H]1CSSC[C@H](NC(=O)[C@@H](NC([C@H](CCCCN)NC(=O)[C@H](NC(=O)[C@H](Cc2ccc(O)cc2)NC1=O)Cc1c2c(cccc2)[nH]c1)=O)[C@H](O)C)C(N[C@@H]([C`
- `c107` (stereo, stereo): top hits [('RZ-000234', 1.0), ('RZ-000009', 0.7157), ('RZ-000010', 0.699)]  
  submitted: `O=C([C@@H](Cc1ccc(cc1)O)NC(=O)[C@@H]1CSSC[C@@H](NC(=O)[C@H](Cc2ccc(cc2C)Cl)NC(CN2CCN(CCN(CCN(CC(O)=O)CC2)CC(=O)O)CC(O)=O)=O)C(=O)N[C@@H](Cc2ccc(cc2)NC([C@@H]2CC(=O)NC(N2)=O)=O)C(=O)N[C@H](Cc2ccc(cc2)N`
- `c127` (salt, exact): top hits [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]  
  submitted: `[C@H]1(C(=O)N[C@H](C(=O)N[C@H](C(=O)N[C@H](C(=O)N[C@@H]([C@@H](C)O)CO)CSSC[C@@H](NC(=O)[C@@H](Cc2ccccc2)NC(=O)CN2CCN(CCN(CCN(CC2)CC(=O)O)CC(O)=O)CC(=O)O)C(N[C@H](C(N1)=O)Cc1ccc(O)cc1)=O)[C@H](O)C)CCCC`

## Performance with 10,000 registered parents (`mock-trigram`)

Build time 0.19 s. Padded file SHA-256 `b09171087d6081bd...`. Hardware: Intel64 Family 6 Model 186 Stepping 2, GenuineIntel, Python 3.11.9, RDKit 2025.09.2, Windows-10-10.0.26300-SP0. Top-10 per query, 10 warm-up queries discarded.

| Path | p50 ms | p95 ms | p99 ms | max ms | Queries |
|---|---|---|---|---|---|
| index only, indexed structures as queries | 64.2 | 120.6 | 181.1 | 254.5 | 200 |
| index only, new structures as queries | 44.2 | 93.3 | 107.8 | 111.9 | 142 |
| end to end POST /search/similarity, indexed queries | 53.0 | 141.5 | 161.8 | 165.5 | 200 |
| end to end POST /search/similarity, new queries | 51.5 | 134.7 | 203.3 | 238.5 | 142 |

Worst p95 across the four rows: 141.5 ms against the brief's 500 ms target: **met**.
