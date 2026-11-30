# Layer 2: registration decisions (`baseline-naive-canonical-smiles`, split: dev)

91 labelled cases in the split; the registry is cumulative (seed of 207 parents, cases applied in order).

## Free-running (engine decides, registry follows its own decisions)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 25/25 = 1.000 [0.867, 1.000] | >= 0.95 |
| Duplicate recall | 25/26 = 0.962 [0.811, 0.993] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 10 | 0 |
| Invalid rejected with a reason | 11/13 = 0.846 [0.578, 0.957] | 100% |
| Overall decision accuracy | 67/91 = 0.736 [0.637, 0.816] | report |
| Same submission twice, same ID | 80/80 = 1.000 [0.954, 1.000] | all |

| Group | Cases | Correct |
|---|---|---|
| duplicate | 14 | 13 |
| invalid | 13 | 11 |
| isotope | 5 | 0 |
| labelled | 8 | 0 |
| labelled-duplicate | 6 | 6 |
| near-miss | 15 | 15 |
| new | 6 | 6 |
| salt | 8 | 0 |
| salt-duplicate | 6 | 6 |
| stereo | 10 | 10 |

Stereo cases by kind: R/S: 0 merged of 10.

Failures: 24 (first 15 shown).
- `c003` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000209.  
  engine check: {'rejection': 'expected a rejection (UNSUPPORTED_METAL) but the structure was accepted'}  
  submitted: `CC(C)(C)C#C/C=C/CN(C)CC1=CC=CC2=CC=CC=C21.[Cu+2]`
- `c032` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000233.  
  engine check: {'parent': 'parent CC(=O)O.CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1 != oracle parent CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1', 'counterions': "counterions {} != expected {'ACETATE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
- `c044` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000242.  
  engine check: {'parent': 'parent CNCCC(Oc1ccc(C(F)(F)F)cc1)c1ccccc1.Cl != oracle parent CNCCC(Oc1ccc(C(F)(F)F)cc1)c1ccccc1', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `Cl.c1c(cccc1)C(Oc1ccc(C(F)(F)F)cc1)CCNC`
- `c058` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000251.  
  engine check: {'parent': 'parent C[C@@H](O)[C@H](NC(=O)[C@@H]1CSSC[C@H](NC(=O)[C@@H](Cc2ccccc2)NC(=O)CN2CCN(CC(=O != oracle parent C[C@@H](O)[C@H](NC(=O)[C@@H]1CSSC[C@H](NC(=O)[C@@H](Cc2ccccc2)NC(=O)CN2CCN(CC(=O', 'metal': "metal None != expected ('Ac', 225)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `c1ccccc1C[C@@H](NC(CN1CCN(CCN(CCN(CC1)CC([O-])=O)CC(=O)[O-])CC([O-])=O)=O)C(N[C@@H]1C(N[C@@H](Cc2ccc(O)cc2)C(=O)N[C@@H](C(N[C@@H](CCCCN)C(=O)N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC1)C(=O)N[C@H](C(=O)O)[C@@H](C)O)=O)Cc1c[nH]c2ccccc21)=O)=O.[225Ac+3]`
- `c064` (isotope): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. It is a stereoisomer of RZ-000114, so it is registered as a new parent flagged as a stereo relative of RZ-000114.  
  engine check: {'parent': 'parent O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])c[13cH]1)C(Cl)Cl != oracle parent O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])cc1)C(Cl)Cl', 'isotopes': "isotopes {} != expected {('C', 13): 1}", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])c[13cH]1)C(Cl)Cl`
- `c068` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000260.  
  engine check: {'parent': 'parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc', 'metal': "metal None != expected ('Lu', 177)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[O-]C(CN1CCN(CC([O-])=O)CCN(CC(N[C@H](Cc2ccccc2)C(=O)N[C@@H]2CSSC[C@H](NC([C@@H](NC([C@H](CCCCN)NC([C@@H](Cc3c[nH]c4ccccc43)NC(=O)[C@@H](NC2=O)Cc2ccc(O)cc2)=O)=O)[C@H](O)C)=O)C(=O)N[C@H](CO)[C@H](O)C)=O)CCN(CC1)CC(=O)[O-])=O.[177Lu+3]`
- `c074` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000265.  
  engine check: {'parent': 'parent O=C([O-])CN1CCN(CC(=O)[O-])CCN(CC(=O)O)CCN(CC(=O)[O-])CC1.[Lu+3] != oracle parent O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC1', 'metal': "metal None != expected ('Lu', None)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[O-]C(CN1CCN(CCN(CCN(CC1)CC(=O)O)CC([O-])=O)CC(=O)[O-])=O.[Lu+3]`
- `c075` (isotope): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000266.  
  engine check: {'parent': 'parent [2H][C@@]1(C(=O)O)N2C(=O)[C@@H](NC(=O)[C@H](N)c3ccc(O)cc3)[C@H]2SC1(C)C != oracle parent CC1(C)S[C@@H]2[C@H](NC(=O)[C@H](N)c3ccc(O)cc3)C(=O)N2[C@H]1C(=O)O', 'isotopes': "isotopes {} != expected {('H', 2): 1}", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[2H][C@@]1(C(=O)O)N2C(=O)[C@@H](NC(=O)[C@H](N)c3ccc(O)cc3)[C@H]2SC1(C)C`
- `c082` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000270.  
  engine check: {'parent': 'parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2ccc(NC(N)=O)cc2)NC(=O)[C@H](C != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2ccc(NC(N)=O)cc2)NC(=O)[C@H](C', 'metal': "metal None != expected ('Lu', None)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[C@@H]1(NC([C@@H](NC([C@@H](CSSC[C@H](NC(=O)[C@H]([C@H](O)C)NC(=O)[C@@H](NC1=O)CCCCN)C(=O)N[C@H](Cc1ccc(cc1)O)C(N)=O)NC([C@H](Cc1ccc(cc1)Cl)NC(=O)CN1CCN(CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC1)CC(=O)[O-])=O)=O)Cc1ccc(NC(=O)[C@@H]2CC(NC(=O)N2)=O)cc1)=O)Cc1ccc(NC(N)=O)cc1.[Lu+3]`
- `c108` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. It is a stereoisomer of RZ-000260, so it is registered as a new parent flagged as a stereo relative of RZ-000260.  
  engine check: {'parent': 'parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc', 'metal': "metal None != expected ('Lu', 177)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `N1C([C@H]([C@@H](C)O)NC(=O)[C@H](CCCCN)NC(=O)[C@H](NC([C@@H](NC([C@H](CSSC[C@H]1C(N[C@H](CO)[C@H](O)C)=O)NC(=O)[C@H](NC(CN1CCN(CC([O-])=O)CCN(CC(=O)[O-])CCN(CC([O-])=O)CC1)=O)Cc1ccccc1)=O)Cc1ccc(cc1)O)=O)Cc1c2c([nH]c1)cccc2)=O.[177Lu+3]`
- `c111` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000288.  
  engine check: {'parent': 'parent CNC[C@H](O)c1ccc(O)c(O)c1.O=C(O)C(F)(F)F != oracle parent CNC[C@H](O)c1ccc(O)c(O)c1', 'counterions': "counterions {} != expected {'TFA': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `OC(=O)C(F)(F)F.c1cc([C@H](CNC)O)cc(O)c1O`
- `c122` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000295.  
  engine check: {'parent': 'parent CN1C(=O)[C@@H](Cc2ccc(O)cc2)NC(=O)CNC(=O)[C@H](Cc2ccc3ccccc3c2)NC(=O)[C@H](CCCN= != oracle parent CN1C(=O)[C@@H](Cc2ccc(O)cc2)NC(=O)CNC(=O)[C@H](Cc2ccc3ccccc3c2)NC(=O)[C@H](CCCN=', 'metal': "metal None != expected ('Lu', 177)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `C(NCc1ccc(C(=O)NCCC[C@H]2N(C([C@@H](Cc3ccc(cc3)O)NC(CNC([C@H](Cc3ccc4c(cccc4)c3)NC(=O)[C@@H](NC2=O)CCCN=C(N)N)=O)=O)=O)C)cc1)(=O)CN1CCN(CC(=O)[O-])CCN(CCN(CC(=O)[O-])CC1)CC([O-])=O.[177Lu+3]`
- `c133` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000300.  
  engine check: {'rejection': 'expected a rejection (UNSUPPORTED_METAL) but the structure was accepted'}  
  submitted: `COC1=C(C=C2C(=C1)CC(C2=O)CC3CCN(CC3)CC4=CC=CC=C4)OC.[Y+3]`
- `c191` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000333.  
  engine check: {'parent': 'parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2ccc(NC(N)=O)cc2)NC(=O)[C@H](C != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2ccc(NC(N)=O)cc2)NC(=O)[C@H](C', 'metal': "metal None != expected ('Ac', 225)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `O=C1N[C@H](C(=O)N[C@H](Cc2ccc(O)cc2)C(N)=O)CSSC[C@@H](NC(=O)[C@H](Cc2ccc(cc2)Cl)NC(CN2CCN(CC([O-])=O)CCN(CCN(CC2)CC([O-])=O)CC(=O)[O-])=O)C(N[C@H](C(=O)N[C@H](Cc2ccc(cc2)NC(=O)N)C(=O)N[C@H](C(N[C@H]1[C@H](O)C)=O)CCCCN)Cc1ccc(cc1)NC([C@@H]1CC(NC(N1)=O)=O)=O)=O.[225Ac+3]`
- `c220` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000355.  
  engine check: {'parent': 'parent O=C([O-])CN1CCN(CC(=O)[O-])CCN(CC(=O)NCC2CCC(C(=O)N[C@@H](Cc3ccc4ccccc4c3)C(=O)N != oracle parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)[C@H](Cc1ccc2ccccc2c1)NC(=O)C1CCC(CNC(=O)C', 'metal': "metal None != expected ('Ac', 225)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `c12ccc(cc1cccc2)C[C@H](NC(C1CCC(CNC(CN2CCN(CC(=O)[O-])CCN(CCN(CC(=O)[O-])CC2)CC(=O)[O-])=O)CC1)=O)C(NCCCC[C@@H](C(O)=O)NC(=O)N[C@@H](CCC(=O)O)C(O)=O)=O.[225Ac+3]`

## Teacher-forced (engine decides each case on the label-correct registry)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 14/14 = 1.000 [0.785, 1.000] | >= 0.95 |
| Duplicate recall | 14/26 = 0.538 [0.355, 0.712] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 10 | 0 |
| Invalid rejected with a reason | 11/13 = 0.846 [0.578, 0.957] | 100% |
| Overall decision accuracy | 56/91 = 0.615 [0.513, 0.709] | report |

| Group | Cases | Correct |
|---|---|---|
| duplicate | 14 | 14 |
| invalid | 13 | 11 |
| isotope | 5 | 0 |
| labelled | 8 | 0 |
| labelled-duplicate | 6 | 0 |
| near-miss | 15 | 15 |
| new | 6 | 6 |
| salt | 8 | 0 |
| salt-duplicate | 6 | 0 |
| stereo | 10 | 10 |

Stereo cases by kind: R/S: 0 merged of 10.

Failures: 35 (first 15 shown).
- `c003` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000209.  
  engine check: {'rejection': 'expected a rejection (UNSUPPORTED_METAL) but the structure was accepted'}  
  submitted: `CC(C)(C)C#C/C=C/CN(C)CC1=CC=CC2=CC=CC=C21.[Cu+2]`
- `c032` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000224.  
  engine check: {'parent': 'parent CC(=O)O.CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1 != oracle parent CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1', 'counterions': "counterions {} != expected {'ACETATE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
- `c044` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000225.  
  engine check: {'parent': 'parent CNCCC(Oc1ccc(C(F)(F)F)cc1)c1ccccc1.Cl != oracle parent CNCCC(Oc1ccc(C(F)(F)F)cc1)c1ccccc1', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `Cl.c1c(cccc1)C(Oc1ccc(C(F)(F)F)cc1)CCNC`
- `c051` (labelled-duplicate): expected DUPLICATE, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000227.  
  engine check: {'parent': 'parent N#C[C@@H]1CC(F)(Cl)CN1C(=O)CNC(=O)c1ccnc2ccc(OCCCN3CCN(C(=O)CN4CCN(CC(=O)[O-])CC != oracle parent N#C[C@@H]1CC(F)(Cl)CN1C(=O)CNC(=O)c1ccnc2ccc(OCCCN3CCN(C(=O)CN4CCN(CC(=O)O)CCN(C', 'metal': "metal None != expected ('Lu', 177)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `c1cc2nccc(c2cc1OCCCN1CCN(C(=O)CN2CCN(CCN(CC([O-])=O)CCN(CC(=O)[O-])CC2)CC([O-])=O)CC1)C(NCC(N1[C@H](C#N)CC(C1)(F)Cl)=O)=O.[177Lu+3]`
- `c058` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000230.  
  engine check: {'parent': 'parent C[C@@H](O)[C@H](NC(=O)[C@@H]1CSSC[C@H](NC(=O)[C@@H](Cc2ccccc2)NC(=O)CN2CCN(CC(=O != oracle parent C[C@@H](O)[C@H](NC(=O)[C@@H]1CSSC[C@H](NC(=O)[C@@H](Cc2ccccc2)NC(=O)CN2CCN(CC(=O', 'metal': "metal None != expected ('Ac', 225)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `c1ccccc1C[C@@H](NC(CN1CCN(CCN(CCN(CC1)CC([O-])=O)CC(=O)[O-])CC([O-])=O)=O)C(N[C@@H]1C(N[C@@H](Cc2ccc(O)cc2)C(=O)N[C@@H](C(N[C@@H](CCCCN)C(=O)N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC1)C(=O)N[C@H](C(=O)O)[C@@H](C)O)=O)Cc1c[nH]c2ccccc21)=O)=O.[225Ac+3]`
- `c064` (isotope): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. It is a stereoisomer of RZ-000114, so it is registered as a new parent flagged as a stereo relative of RZ-000114.  
  engine check: {'parent': 'parent O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])c[13cH]1)C(Cl)Cl != oracle parent O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])cc1)C(Cl)Cl', 'isotopes': "isotopes {} != expected {('C', 13): 1}", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])c[13cH]1)C(Cl)Cl`
- `c067` (labelled-duplicate): expected DUPLICATE, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000234.  
  engine check: {'parent': 'parent N#C[C@@H]1CC(F)(Cl)CN1C(=O)CNC(=O)c1ccnc2ccc(OCCCN3CCN(C(=O)CN4CCN(CC(=O)[O-])CC != oracle parent N#C[C@@H]1CC(F)(Cl)CN1C(=O)CNC(=O)c1ccnc2ccc(OCCCN3CCN(C(=O)CN4CCN(CC(=O)O)CCN(C', 'metal': "metal None != expected ('Lu', 177)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `C(NCC(N1CC(C[C@H]1C#N)(F)Cl)=O)(c1ccnc2ccc(cc21)OCCCN1CCN(CC1)C(CN1CCN(CC(=O)[O-])CCN(CC([O-])=O)CCN(CC(=O)[O-])CC1)=O)=O.[177Lu+3]`
- `c068` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000234.  
  engine check: {'parent': 'parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc', 'metal': "metal None != expected ('Lu', 177)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[O-]C(CN1CCN(CC([O-])=O)CCN(CC(N[C@H](Cc2ccccc2)C(=O)N[C@@H]2CSSC[C@H](NC([C@@H](NC([C@H](CCCCN)NC([C@@H](Cc3c[nH]c4ccccc43)NC(=O)[C@@H](NC2=O)Cc2ccc(O)cc2)=O)=O)[C@H](O)C)=O)C(=O)N[C@H](CO)[C@H](O)C)=O)CCN(CC1)CC(=O)[O-])=O.[177Lu+3]`
- `c074` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000235.  
  engine check: {'parent': 'parent O=C([O-])CN1CCN(CC(=O)[O-])CCN(CC(=O)O)CCN(CC(=O)[O-])CC1.[Lu+3] != oracle parent O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC1', 'metal': "metal None != expected ('Lu', None)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[O-]C(CN1CCN(CCN(CCN(CC1)CC(=O)O)CC([O-])=O)CC(=O)[O-])=O.[Lu+3]`
- `c075` (isotope): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000235.  
  engine check: {'parent': 'parent [2H][C@@]1(C(=O)O)N2C(=O)[C@@H](NC(=O)[C@H](N)c3ccc(O)cc3)[C@H]2SC1(C)C != oracle parent CC1(C)S[C@@H]2[C@H](NC(=O)[C@H](N)c3ccc(O)cc3)C(=O)N2[C@H]1C(=O)O', 'isotopes': "isotopes {} != expected {('H', 2): 1}", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[2H][C@@]1(C(=O)O)N2C(=O)[C@@H](NC(=O)[C@H](N)c3ccc(O)cc3)[C@H]2SC1(C)C`
- `c082` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000238.  
  engine check: {'parent': 'parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2ccc(NC(N)=O)cc2)NC(=O)[C@H](C != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2ccc(NC(N)=O)cc2)NC(=O)[C@H](C', 'metal': "metal None != expected ('Lu', None)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[C@@H]1(NC([C@@H](NC([C@@H](CSSC[C@H](NC(=O)[C@H]([C@H](O)C)NC(=O)[C@@H](NC1=O)CCCCN)C(=O)N[C@H](Cc1ccc(cc1)O)C(N)=O)NC([C@H](Cc1ccc(cc1)Cl)NC(=O)CN1CCN(CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC1)CC(=O)[O-])=O)=O)Cc1ccc(NC(=O)[C@@H]2CC(NC(=O)N2)=O)cc1)=O)Cc1ccc(NC(N)=O)cc1.[Lu+3]`
- `c108` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000248.  
  engine check: {'parent': 'parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc', 'metal': "metal None != expected ('Lu', 177)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `N1C([C@H]([C@@H](C)O)NC(=O)[C@H](CCCCN)NC(=O)[C@H](NC([C@@H](NC([C@H](CSSC[C@H]1C(N[C@H](CO)[C@H](O)C)=O)NC(=O)[C@H](NC(CN1CCN(CC([O-])=O)CCN(CC(=O)[O-])CCN(CC([O-])=O)CC1)=O)Cc1ccccc1)=O)Cc1ccc(cc1)O)=O)Cc1c2c([nH]c1)cccc2)=O.[177Lu+3]`
- `c111` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000249.  
  engine check: {'parent': 'parent CNC[C@H](O)c1ccc(O)c(O)c1.O=C(O)C(F)(F)F != oracle parent CNC[C@H](O)c1ccc(O)c(O)c1', 'counterions': "counterions {} != expected {'TFA': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `OC(=O)C(F)(F)F.c1cc([C@H](CNC)O)cc(O)c1O`
- `c122` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000253.  
  engine check: {'parent': 'parent CN1C(=O)[C@@H](Cc2ccc(O)cc2)NC(=O)CNC(=O)[C@H](Cc2ccc3ccccc3c2)NC(=O)[C@H](CCCN= != oracle parent CN1C(=O)[C@@H](Cc2ccc(O)cc2)NC(=O)CNC(=O)[C@H](Cc2ccc3ccccc3c2)NC(=O)[C@H](CCCN=', 'metal': "metal None != expected ('Lu', 177)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `C(NCc1ccc(C(=O)NCCC[C@H]2N(C([C@@H](Cc3ccc(cc3)O)NC(CNC([C@H](Cc3ccc4c(cccc4)c3)NC(=O)[C@@H](NC2=O)CCCN=C(N)N)=O)=O)=O)C)cc1)(=O)CN1CCN(CC(=O)[O-])CCN(CCN(CC(=O)[O-])CC1)CC([O-])=O.[177Lu+3]`
- `c128` (salt-duplicate): expected DUPLICATE, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000254.  
  engine check: {'parent': 'parent CNCCC(Oc1ccc(C(F)(F)F)cc1)c1ccccc1.Cl != oracle parent CNCCC(Oc1ccc(C(F)(F)F)cc1)c1ccccc1', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `Cl.c1c(OC(CCNC)c2ccccc2)ccc(C(F)(F)F)c1`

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
