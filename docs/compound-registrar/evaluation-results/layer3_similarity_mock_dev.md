# Layer 3: similarity (`mock-trigram`, split: dev)

78 queries against the label-advanced registry (seed plus earlier cases).

**Read this first.** A Tanimoto of 1.0 does NOT guarantee chemical identity: distinct parents can have identical Morgan fingerprints (examples below), and ties are ordered by `registration_id`, so the exact parent can rank second. Similarity only ranks candidates. Registration identity and duplicate decisions come from the canonical parent and form components, never from a similarity score (DECISIONS.md #16). The ordering contract is unchanged.

| Measure | Result [95% Wilson] | Internal target |
|---|---|---|
| Exact parent at rank 1 with Tanimoto 1.0 (own redrawn, salt, labelled or isotope drawing) | 42/47 = 0.894 [0.774, 0.954] | >= 0.99 |
| Exact parent inside the top-score tie group | 47/47 = 1.000 [0.924, 1.000] | report |
| Exact queries whose top-score tie group has more than one parent | 9 of 47 | report |
| Exact parent: mean reciprocal rank | 0.9468 | report |
| Stereo: relative in the top 10 and not scored 1.0 | 6/10 = 0.600 [0.313, 0.832] | report |
| Stereo: relative ranked first | 10/10 = 1.000 [0.722, 1.000] | report |
| Near-miss: source parent in the top 10 | 12/12 = 1.000 [0.757, 1.000] | report |
| Near-miss: source parent ranked first | 10/12 = 0.833 [0.552, 0.953] | report |
| Near-miss: mean reciprocal rank | 0.887 | report |
| New compounds with no hit at 1.0 | 6/6 = 1.000 [0.610, 1.000] | 100% |
| Ordering-rule violations (sorted, <= 1.0, 4 dp, tie order) | 0 of 78 | 0 |
| Differences from a direct pair-by-pair RDKit computation | n/a (mock index) | 0 |

Exact-parent rank counts: {'1': 42, '2': 5}.
Near-miss cases whose source parent could not be resolved by name: 3.

Exact parent NOT ranked first (5 shown): `c068` (labelled) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c189` (labelled-duplicate) rank 2 top [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]; `c270` (salt) rank 2 top [('RZ-000224', 1.0), ('RZ-000260', 1.0), ('RZ-000110', 0.9643)]; `c309` (duplicate) rank 2 top [('RZ-000101', 1.0), ('RZ-000301', 1.0), ('RZ-000100', 0.898)]; `c349` (salt-duplicate) rank 2 top [('RZ-000224', 1.0), ('RZ-000260', 1.0), ('RZ-000110', 0.9643)]


## Failures (9; first 12 shown)

- `c016` (stereo, stereo): top hits [('RZ-000099', 1.0), ('RZ-000010', 0.3654), ('RZ-000003', 0.3529)]  
  submitted: `c1(CN(C(N[C@@H](C(N[C@@H](C[C@@H](O)[C@H](NC(=O)OCc2cncs2)Cc2ccccc2)Cc2ccccc2)=O)C(C)C)=O)C)nc(C(C)C)sc1`
- `c017` (stereo, stereo): top hits [('RZ-000002', 1.0), ('RZ-000003', 0.9398), ('RZ-000004', 0.7765)]  
  submitted: `C(CCCN)[C@@H]1NC(=O)[C@@H](Cc2c3c([nH]c2)cccc3)NC(=O)[C@H](Cc2ccc(cc2)O)NC(=O)[C@@H](CSSC[C@H](NC([C@H]([C@H](O)C)NC1=O)=O)C(N[C@@H]([C@H](O)C)CO)=O)NC([C@H](NC(=O)CN1CCN(CCN(CCN(CC(O)=O)CC1)CC(O)=O)C`
- `c065` (stereo, stereo): top hits [('RZ-000140', 1.0), ('RZ-000092', 0.4717), ('RZ-000143', 0.4444)]  
  submitted: `Fc1c(NC(OCCCCC)=O)nc(=O)n(c1)[C@H]1[C@H](O)[C@@H]([C@H](C)O1)O`
- `c068` (labelled, exact): top hits [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]  
  submitted: `[O-]C(CN1CCN(CC([O-])=O)CCN(CC(N[C@H](Cc2ccccc2)C(=O)N[C@@H]2CSSC[C@H](NC([C@@H](NC([C@H](CCCCN)NC([C@@H](Cc3c[nH]c4ccccc43)NC(=O)[C@@H](NC2=O)Cc2ccc(O)cc2)=O)=O)[C@H](O)C)=O)C(=O)N[C@H](CO)[C@H](O)C)`
- `c189` (labelled-duplicate, exact): top hits [('RZ-000002', 1.0), ('RZ-000219', 1.0), ('RZ-000003', 0.9398)]  
  submitted: `[nH]1cc(C[C@H]2NC(=O)[C@@H](NC(=O)[C@H](NC(=O)[C@@H](Cc3ccccc3)NC(=O)CN3CCN(CC([O-])=O)CCN(CC([O-])=O)CCN(CC([O-])=O)CC3)CSSC[C@@H](C(=O)N[C@H](CO)[C@@H](C)O)NC(=O)[C@@H](NC(=O)[C@@H](NC2=O)CCCCN)[C@H`
- `c256` (stereo, stereo): top hits [('RZ-000141', 1.0), ('RZ-000143', 0.7674), ('RZ-000095', 0.5306)]  
  submitted: `[C@H]1(n2ccc(nc2=O)N)O[C@H]([C@@H](C1(F)F)O)CO`
- `c270` (salt, exact): top hits [('RZ-000224', 1.0), ('RZ-000260', 1.0), ('RZ-000110', 0.9643)]  
  submitted: `Cl.O([C@H]1O[C@H](C[C@@H](N(C)C)[C@@H]1O)C)[C@@H]1[C@](C[C@H](C)C(=O)[C@@H](C)[C@@H]([C@@](C)(O)[C@@H](OC([C@H]([C@H](O[C@@H]2C[C@@]([C@@H]([C@H](O2)C)O)(OC)CC)[C@H]1C)C)=O)CC)O)(OC)C`
- `c309` (duplicate, exact): top hits [('RZ-000101', 1.0), ('RZ-000301', 1.0), ('RZ-000100', 0.898)]  
  submitted: `[C@H]12[C@@H](NC([C@@H](N)c3ccccc3)=O)C(=O)N1[C@H](C(O)=O)C(C)(C)S2`
- `c349` (salt-duplicate, exact): top hits [('RZ-000224', 1.0), ('RZ-000260', 1.0), ('RZ-000110', 0.9643)]  
  submitted: `Cl.CN([C@@H]1C[C@H](C)O[C@@H]([C@H]1O)O[C@H]1[C@H](C)[C@@H](O[C@@H]2C[C@@](CC)([C@@H]([C@@H](C)O2)O)OC)[C@H](C)C(=O)O[C@@H](CC)[C@@]([C@H]([C@@H](C([C@H](C[C@]1(C)OC)C)=O)C)O)(O)C)C`
