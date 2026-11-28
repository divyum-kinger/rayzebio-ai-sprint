# Layer 3: similarity (`mock-trigram`, split: all)

360 queries against the label-advanced registry (seed plus earlier cases).

**Read this first.** A Tanimoto of 1.0 does NOT guarantee chemical identity: distinct parents can have identical Morgan fingerprints (examples below), and ties are ordered by `registration_id`, so the exact parent can rank second. Similarity only ranks candidates. Registration identity and duplicate decisions come from the canonical parent and form components, never from a similarity score (DECISIONS.md #16). The ordering contract is unchanged.

| Measure | Result [95% Wilson] | Internal target |
|---|---|---|
| Exact parent at rank 1 with Tanimoto 1.0 (own redrawn, salt, labelled or isotope drawing) | 210/225 = 0.933 [0.893, 0.959] | >= 0.99 |
| Exact parent inside the top-score tie group | 225/225 = 1.000 [0.983, 1.000] | report |
| Exact queries whose top-score tie group has more than one parent | 35 of 225 | report |
| Exact parent: mean reciprocal rank | 0.9667 | report |
| Stereo: relative in the top 10 and not scored 1.0 | 27/50 = 0.540 [0.404, 0.670] | report |
| Stereo: relative ranked first | 50/50 = 1.000 [0.929, 1.000] | report |
| Near-miss: source parent in the top 10 | 45/46 = 0.978 [0.887, 0.996] | report |
| Near-miss: source parent ranked first | 35/46 = 0.761 [0.621, 0.861] | report |
| Near-miss: mean reciprocal rank | 0.831 | report |
| New compounds with no hit at 1.0 | 25/25 = 1.000 [0.867, 1.000] | 100% |
| Ordering-rule violations (sorted, <= 1.0, 4 dp, tie order) | 0 of 360 | 0 |
| Differences from a direct pair-by-pair RDKit computation | n/a (mock index) | 0 |

Exact-parent rank counts: {'1': 210, '2': 15}.
Near-miss cases whose source parent could not be resolved by name: 14.

Exact parent NOT ranked first (10 shown): `c068` (labelled) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c071` (labelled) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c086` (labelled) rank 2 top [('RZ-000011', 1.0), ('RZ-000228', 1.0), ('RZ-000013', 0.6456)]; `c090` (labelled-duplicate) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c127` (salt) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c172` (salt) rank 2 top [('RZ-000018', 1.0), ('RZ-000020', 1.0), ('RZ-000019', 0.76)]; `c189` (labelled-duplicate) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c216` (labelled) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c270` (salt) rank 2 top [('RZ-000224', 1.0), ('RZ-000260', 1.0), ('RZ-000110', 0.9643)]; `c288` (isotope) rank 2 top [('RZ-000019', 1.0), ('RZ-000021', 1.0), ('RZ-000018', 0.76)]


## Failures (39; first 12 shown)

- `c016` (stereo, stereo): top hits [('RZ-000099', 1.0), ('RZ-000010', 0.3654), ('RZ-000003', 0.3529)]  
  submitted: `c1(CN(C(N[C@@H](C(N[C@@H](C[C@@H](O)[C@H](NC(=O)OCc2cncs2)Cc2ccccc2)Cc2ccccc2)=O)C(C)C)=O)C)nc(C(C)C)sc1`
- `c017` (stereo, stereo): top hits [('RZ-000002', 1.0), ('RZ-000003', 0.9398), ('RZ-000004', 0.7765)]  
  submitted: `C(CCCN)[C@@H]1NC(=O)[C@@H](Cc2c3c([nH]c2)cccc3)NC(=O)[C@H](Cc2ccc(cc2)O)NC(=O)[C@@H](CSSC[C@H](NC([C@H]([C@H](O)C)NC1=O)=O)C(N[C@@H]([C@H](O)C)CO)=O)NC([C@H](NC(=O)CN1CCN(CCN(CCN(CC(O)=O)CC1)CC(O)=O)C`
- `c021` (stereo, stereo): top hits [('RZ-000205', 1.0), ('RZ-000204', 0.9535), ('RZ-000214', 0.3333)]  
  submitted: `c1nc2c(cc(cc2)OC)c(c1)[C@H]([C@H]1N2C[C@H]([C@H](CC2)C1)C=C)O.Cl`
- `c030` (stereo, stereo): top hits [('RZ-000148', 1.0), ('RZ-000150', 0.9184), ('RZ-000149', 0.5606)]  
  submitted: `C1=C[C@]2(C)C(CC[C@@H]3[C@H]4CC[C@@](C(CO)=O)([C@]4(C)C[C@H]([C@H]32)O)O)=CC1=O`
- `c031` (stereo, stereo): top hits [('RZ-000221', 1.0), ('RZ-000083', 0.2609), ('RZ-000043', 0.2537)]  
  submitted: `c1c(ccc([C@H]2CCNC[C@@H]2COc2ccc3c(OCO3)c2)c1)F`
- `c054` (stereo, stereo): top hits [('RZ-000011', 1.0), ('RZ-000013', 0.6456), ('RZ-000012', 0.55)]  
  submitted: `C(C1CCC(C(=O)N[C@H](Cc2cc3c(cc2)cccc3)C(NCCCC[C@@H](C(O)=O)NC(N[C@@H](CCC(O)=O)C(O)=O)=O)=O)CC1)NC(CN1CCN(CCN(CC(O)=O)CCN(CC1)CC(O)=O)CC(O)=O)=O`
- `c065` (stereo, stereo): top hits [('RZ-000140', 1.0), ('RZ-000092', 0.4717), ('RZ-000143', 0.4444)]  
  submitted: `Fc1c(NC(OCCCCC)=O)nc(=O)n(c1)[C@H]1[C@H](O)[C@@H]([C@H](C)O1)O`
- `c068` (labelled, exact): top hits [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]  
  submitted: `[O-]C(CN1CCN(CC([O-])=O)CCN(CC(N[C@H](Cc2ccccc2)C(=O)N[C@@H]2CSSC[C@H](NC([C@@H](NC([C@H](CCCCN)NC([C@@H](Cc3c[nH]c4ccccc43)NC(=O)[C@@H](NC2=O)Cc2ccc(O)cc2)=O)=O)[C@H](O)C)=O)C(=O)N[C@H](CO)[C@H](O)C)`
- `c071` (labelled, exact): top hits [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]  
  submitted: `c1cccc2c(c[nH]c21)C[C@@H]1C(=O)N[C@@H](CCCCN)C(N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC[C@H](C(=O)N[C@@H](Cc2ccc(O)cc2)C(=O)N1)NC([C@H](NC(CN1CCN(CCN(CC([O-])=O)CCN(CC([O-])=O)CC1)CC([O-])=O)=O)Cc1ccccc1)`
- `c076` (stereo, stereo): top hits [('RZ-000088', 1.0), ('RZ-000215', 0.3387), ('RZ-000043', 0.3056)]  
  submitted: `c1c(O[C@H]2CCOC2)ccc(c1)Cc1c(ccc([C@@H]2O[C@H]([C@H]([C@H](O)[C@H]2O)O)CO)c1)Cl`
- `c077` (stereo, stereo): top hits [('RZ-000043', 1.0), ('RZ-000089', 0.375), ('RZ-000209', 0.3485)]  
  submitted: `c1(ccc(cc1)[C@@H](CC[C@H]1C(N(c2ccc(F)cc2)[C@@H]1c1ccc(O)cc1)=O)O)F`
- `c086` (labelled, exact): top hits [('RZ-000011', 1.0), ('RZ-000228', 1.0), ('RZ-000013', 0.6456)]  
  submitted: `C1CN(CCN(CCN(CCN1CC([O-])=O)CC([O-])=O)CC(=O)NCC1CCC(C(=O)N[C@H](Cc2cc3ccccc3cc2)C(NCCCC[C@H](NC(N[C@@H](CCC(=O)O)C(O)=O)=O)C(O)=O)=O)CC1)CC(=O)[O-].[Lu+3]`
