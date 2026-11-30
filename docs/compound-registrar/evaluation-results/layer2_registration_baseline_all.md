# Layer 2: registration decisions (`baseline-naive-canonical-smiles`, split: all)

400 labelled cases in the split; the registry is cumulative (seed of 207 parents, cases applied in order).

## Free-running (engine decides, registry follows its own decisions)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 106/106 = 1.000 [0.965, 1.000] | >= 0.95 |
| Duplicate recall | 106/110 = 0.964 [0.910, 0.986] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 50 | 0 |
| Invalid rejected with a reason | 29/40 = 0.725 [0.572, 0.839] | 100% |
| Overall decision accuracy | 270/400 = 0.675 [0.628, 0.719] | report |
| Same submission twice, same ID | 371/371 = 1.000 [0.990, 1.000] | all |

| Group | Cases | Correct |
|---|---|---|
| duplicate | 70 | 68 |
| invalid | 40 | 29 |
| isotope | 25 | 0 |
| labelled | 30 | 0 |
| labelled-duplicate | 15 | 13 |
| near-miss | 60 | 60 |
| new | 25 | 25 |
| salt | 60 | 0 |
| salt-duplicate | 25 | 25 |
| stereo | 50 | 50 |

Stereo cases by kind: E/Z: 0 merged of 4, R/S: 0 merged of 46.

Failures: 130 (first 15 shown).
- `c003` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000209.  
  engine check: {'rejection': 'expected a rejection (UNSUPPORTED_METAL) but the structure was accepted'}  
  submitted: `CC(C)(C)C#C/C=C/CN(C)CC1=CC=CC2=CC=CC=C21.[Cu+2]`
- `c010` (isotope): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000215.  
  engine check: {'parent': 'parent [2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12 != oracle parent CC(=O)CC(c1ccccc1)c1c(O)c2ccccc2oc1=O', 'isotopes': "isotopes {} != expected {('H', 2): 1}", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12`
- `c015` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000220.  
  engine check: {'parent': 'parent CC/C(=C(\\c1ccccc1)c1ccc(OCCN(C)C)cc1)c1ccccc1.Cl != oracle parent CC/C(=C(\\c1ccccc1)c1ccc(OCCN(C)C)cc1)c1ccccc1', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `Cl.c1(/C(=C(\c2ccc(cc2)OCCN(C)C)c2ccccc2)CC)ccccc1`
- `c018` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000223.  
  engine check: {'rejection': 'expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted'}  
  submitted: `C1COCCOCCN(CCOCCOCCN1CC2=NC(=CC=C2)C(=O)O)CC3=NC(=CC=C3)C(=O)O.CCO`
- `c019` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000224.  
  engine check: {'parent': 'parent Cl.NCC(CC(=O)O)c1ccc(Cl)cc1 != oracle parent NCC(CC(=O)O)c1ccc(Cl)cc1', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `OC(=O)CC(c1ccc(Cl)cc1)CN.Cl`
- `c022` (isotope): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. It is a stereoisomer of RZ-000033, RZ-000034, so it is registered as a new parent flagged as a stereo relative of RZ-00  
  engine check: {'parent': 'parent CN(C)[13CH2]CC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21 != oracle parent CN(C)CCC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21', 'isotopes': "isotopes {} != expected {('C', 13): 1}", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `CN(C)[13CH2]CC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21`
- `c023` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000227.  
  engine check: {'rejection': 'expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted'}  
  submitted: `CNCCC(C1=CC=CC=C1)OC2=CC=C(C=C2)C(F)(F)F.CCO`
- `c025` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000228.  
  engine check: {'parent': 'parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)c1ccc(F)nc1)C(=O)[O-])C(=O)O.[Na+] != oracle parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)c1ccc(F)nc1)C(=O)O)C(=O)O', 'counterions': "counterions {} != expected {'SODIUM': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `OC([C@H](CCC(=O)O)NC(=O)N[C@H](C(=O)[O-])CCCCNC(c1ccc(nc1)F)=O)=O.[Na+]`
- `c027` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000229.  
  engine check: {'parent': 'parent O=C([O-])CN1CCN(CC(=O)[O-])CCN([C@H](CCC(=O)N[C@H](Cc2ccc(O)c(I)c2)C(=O)N[C@H](C != oracle parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@@H](NC(=O)[C@@H](Cc1ccc', 'metal': "metal None != expected ('Lu', None)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `c1(C[C@H](C(=O)N[C@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(=O)O)C(=O)O)NC([C@H](NC(=O)CC[C@@H](N2CCN(CCN(CC([O-])=O)CCN(CC2)CC(=O)[O-])CC(=O)[O-])C(=O)O)Cc2cc(I)c(O)cc2)=O)ccccc1.[Lu+3]`
- `c032` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000233.  
  engine check: {'parent': 'parent CC(=O)O.CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1 != oracle parent CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1', 'counterions': "counterions {} != expected {'ACETATE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
- `c034` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000234.  
  engine check: {'rejection': 'expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted'}  
  submitted: `C[C@H]([C@H]1C(=O)N[C@@H](CSSC[C@@H](C(=O)N[C@H](C(=O)N[C@@H](C(=O)N[C@H](C(=O)N1)CCCCN)CC2=CNC3=CC=CC=C32)CC4=CC=CC5=CC=CC=C54)NC(=O)[C@@H](CC6=CC=CC=C6)NC(=O)CN7CCN(CCN(CCN(CC7)CC(=O)O)CC(=O)O)CC(=O)O)C(=O)N[C@H](CO)[C@@H](C)O)O.OS(=O)(=O)C`
- `c036` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000235.  
  engine check: {'parent': 'parent NC[C@H](O)c1ccc(O)c(O)c1.O=CO != oracle parent NC[C@H](O)c1ccc(O)c(O)c1', 'counterions': "counterions {} != expected {'FORMATE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `OC=O.c1c(O)c(ccc1[C@H](CN)O)O`
- `c038` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000236.  
  engine check: {'parent': 'parent Cc1nc(Nc2ncc(C(=O)Nc3c(C)cccc3Cl)s2)cc(N2CCN(CCO)CC2)n1.Cl != oracle parent Cc1nc(Nc2ncc(C(=O)Nc3c(C)cccc3Cl)s2)cc(N2CCN(CCO)CC2)n1', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `O=C(c1sc(Nc2nc(C)nc(N3CCN(CCO)CC3)c2)nc1)Nc1c(cccc1C)Cl.Cl`
- `c040` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000238.  
  engine check: {'parent': 'parent CC(C)(C)[Si](F)(c1ccc(C(=O)NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N2CCN(CC(=O)O)CCN(CC(= != oracle parent CC(C)(C)[Si](F)(c1ccc(C(=O)NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N2CCN(CC(=O)O)CCN(CC(=', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `CC(C)([Si](F)(C(C)(C)C)c1ccc(cc1)C(NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N1CCN(CCN(CC(=O)O)CCN(CC(O)=O)CC1)CC(=O)O)C(=O)N[C@@H](C(=O)O)CCCCNC(CCC(=O)NCCC[C@H](C(O)=O)NC(CC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(O)=O)=O)=O)=O)C.Cl`
- `c041` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000239.  
  engine check: {'parent': 'parent Cl.NCCCC[C@H](N[C@@H](CCc1ccccc1)C(=O)O)C(=O)N1CCC[C@H]1C(=O)O != oracle parent NCCCC[C@H](N[C@@H](CCc1ccccc1)C(=O)O)C(=O)N1CCC[C@H]1C(=O)O', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `Cl.O=C([C@@H]1CCCN1C([C@H](CCCCN)N[C@@H](CCc1ccccc1)C(=O)O)=O)O`

## Teacher-forced (engine decides each case on the label-correct registry)

| Measure | Result [95% Wilson] | Target |
|---|---|---|
| Duplicate precision | 70/70 = 1.000 [0.948, 1.000] | >= 0.95 |
| Duplicate recall | 70/110 = 0.636 [0.543, 0.720] | >= 0.90 |
| Stereoisomers wrongly merged | 0 of 50 | 0 |
| Invalid rejected with a reason | 29/40 = 0.725 [0.572, 0.839] | 100% |
| Overall decision accuracy | 234/400 = 0.585 [0.536, 0.632] | report |

| Group | Cases | Correct |
|---|---|---|
| duplicate | 70 | 70 |
| invalid | 40 | 29 |
| isotope | 25 | 0 |
| labelled | 30 | 0 |
| labelled-duplicate | 15 | 0 |
| near-miss | 60 | 60 |
| new | 25 | 25 |
| salt | 60 | 0 |
| salt-duplicate | 25 | 0 |
| stereo | 50 | 50 |

Stereo cases by kind: E/Z: 0 merged of 4, R/S: 0 merged of 46.

Failures: 166 (first 15 shown).
- `c003` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000209.  
  engine check: {'rejection': 'expected a rejection (UNSUPPORTED_METAL) but the structure was accepted'}  
  submitted: `CC(C)(C)C#C/C=C/CN(C)CC1=CC=CC2=CC=CC=C21.[Cu+2]`
- `c010` (isotope): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000214.  
  engine check: {'parent': 'parent [2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12 != oracle parent CC(=O)CC(c1ccccc1)c1c(O)c2ccccc2oc1=O', 'isotopes': "isotopes {} != expected {('H', 2): 1}", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `[2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12`
- `c015` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000218.  
  engine check: {'parent': 'parent CC/C(=C(\\c1ccccc1)c1ccc(OCCN(C)C)cc1)c1ccccc1.Cl != oracle parent CC/C(=C(\\c1ccccc1)c1ccc(OCCN(C)C)cc1)c1ccccc1', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `Cl.c1(/C(=C(\c2ccc(cc2)OCCN(C)C)c2ccccc2)CC)ccccc1`
- `c018` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000220.  
  engine check: {'rejection': 'expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted'}  
  submitted: `C1COCCOCCN(CCOCCOCCN1CC2=NC(=CC=C2)C(=O)O)CC3=NC(=CC=C3)C(=O)O.CCO`
- `c019` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000220.  
  engine check: {'parent': 'parent Cl.NCC(CC(=O)O)c1ccc(Cl)cc1 != oracle parent NCC(CC(=O)O)c1ccc(Cl)cc1', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `OC(=O)CC(c1ccc(Cl)cc1)CN.Cl`
- `c022` (isotope): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. It is a stereoisomer of RZ-000033, RZ-000034, so it is registered as a new parent flagged as a stereo relative of RZ-00  
  engine check: {'parent': 'parent CN(C)[13CH2]CC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21 != oracle parent CN(C)CCC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21', 'isotopes': "isotopes {} != expected {('C', 13): 1}", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `CN(C)[13CH2]CC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21`
- `c023` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000221.  
  engine check: {'rejection': 'expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted'}  
  submitted: `CNCCC(C1=CC=CC=C1)OC2=CC=C(C=C2)C(F)(F)F.CCO`
- `c025` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000221.  
  engine check: {'parent': 'parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)c1ccc(F)nc1)C(=O)[O-])C(=O)O.[Na+] != oracle parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)c1ccc(F)nc1)C(=O)O)C(=O)O', 'counterions': "counterions {} != expected {'SODIUM': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `OC([C@H](CCC(=O)O)NC(=O)N[C@H](C(=O)[O-])CCCCNC(c1ccc(nc1)F)=O)=O.[Na+]`
- `c027` (labelled): expected NEW_LABELLED_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000221.  
  engine check: {'parent': 'parent O=C([O-])CN1CCN(CC(=O)[O-])CCN([C@H](CCC(=O)N[C@H](Cc2ccc(O)c(I)c2)C(=O)N[C@H](C != oracle parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@@H](NC(=O)[C@@H](Cc1ccc', 'metal': "metal None != expected ('Lu', None)", 'form_type': 'form type BASE != expected LABELLED'}  
  submitted: `c1(C[C@H](C(=O)N[C@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(=O)O)C(=O)O)NC([C@H](NC(=O)CC[C@@H](N2CCN(CCN(CC([O-])=O)CCN(CC2)CC(=O)[O-])CC(=O)[O-])C(=O)O)Cc2cc(I)c(O)cc2)=O)ccccc1.[Lu+3]`
- `c032` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000224.  
  engine check: {'parent': 'parent CC(=O)O.CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1 != oracle parent CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1', 'counterions': "counterions {} != expected {'ACETATE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
- `c034` (invalid): expected REJECTED, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000224.  
  engine check: {'rejection': 'expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted'}  
  submitted: `C[C@H]([C@H]1C(=O)N[C@@H](CSSC[C@@H](C(=O)N[C@H](C(=O)N[C@@H](C(=O)N[C@H](C(=O)N1)CCCCN)CC2=CNC3=CC=CC=C32)CC4=CC=CC5=CC=CC=C54)NC(=O)[C@@H](CC6=CC=CC=C6)NC(=O)CN7CCN(CCN(CCN(CC7)CC(=O)O)CC(=O)O)CC(=O)O)C(=O)N[C@H](CO)[C@@H](C)O)O.OS(=O)(=O)C`
- `c035` (salt-duplicate): expected DUPLICATE, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000224.  
  engine check: {'parent': 'parent CC(=O)O.CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1 != oracle parent CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1', 'counterions': "counterions {} != expected {'ACETATE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `CC(=O)O.c1cccc(c1)CCC(C)NCC(O)c1ccc(O)c(c1)C(=O)N`
- `c036` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000224.  
  engine check: {'parent': 'parent NC[C@H](O)c1ccc(O)c(O)c1.O=CO != oracle parent NC[C@H](O)c1ccc(O)c(O)c1', 'counterions': "counterions {} != expected {'FORMATE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `OC=O.c1c(O)c(ccc1[C@H](CN)O)O`
- `c038` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000224.  
  engine check: {'parent': 'parent Cc1nc(Nc2ncc(C(=O)Nc3c(C)cccc3Cl)s2)cc(N2CCN(CCO)CC2)n1.Cl != oracle parent Cc1nc(Nc2ncc(C(=O)Nc3c(C)cccc3Cl)s2)cc(N2CCN(CCO)CC2)n1', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `O=C(c1sc(Nc2nc(C)nc(N3CCN(CCO)CC3)c2)nc1)Nc1c(cccc1C)Cl.Cl`
- `c040` (salt): expected NEW_SALT_FORM, got NEW_PARENT. Reason: No registered parent has this structure. Registered as new parent RZ-000225.  
  engine check: {'parent': 'parent CC(C)(C)[Si](F)(c1ccc(C(=O)NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N2CCN(CC(=O)O)CCN(CC(= != oracle parent CC(C)(C)[Si](F)(c1ccc(C(=O)NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N2CCN(CC(=O)O)CCN(CC(=', 'counterions': "counterions {} != expected {'CHLORIDE': 1}", 'form_type': 'form type BASE != expected SALT'}  
  submitted: `CC(C)([Si](F)(C(C)(C)C)c1ccc(cc1)C(NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N1CCN(CCN(CC(=O)O)CCN(CC(O)=O)CC1)CC(=O)O)C(=O)N[C@@H](C(=O)O)CCCCNC(CCC(=O)NCCC[C@H](C(O)=O)NC(CC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(O)=O)=O)=O)=O)C.Cl`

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
