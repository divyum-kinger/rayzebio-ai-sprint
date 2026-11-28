# Layer 1: chemistry engine correctness (`baseline-naive-canonical-smiles`, split: eval)

309 labelled cases plus 207 seed parents. No registry or backend is involved.
Oracle = PR #8's independent parent derivation (same team and library, so agreement shows consistency, not chemical truth).

## Results

| Measure | Result | Internal target |
|---|---|---|
| Invalid cases rejected with the expected reason code | 18/27 = 0.667 [0.478, 0.814] | 100% |
| Valid cases wrongly rejected | 0 of 282 | 0 |
| Components match labels, where labelled (counterions, metal, isotope, form type) | 0/122 = 0.000 [0.000, 0.031] | 100% |
| Parent equals oracle parent | 150/282 = 0.532 [0.474, 0.589] | report |
| Isotope cases: parent equals the unlabelled parent | 0/20 = 0.000 [0.000, 0.161] | 100% |
| Atom-order invariance (random redraws) | 2490/2490 = 1.000 [0.998, 1.000] | 100% |
| Parent is a fixed point of the engine | 498/498 = 1.000 [0.992, 1.000] | 100% |
| Stereo relatives kept as separate parents | 40/40 = 1.000 [0.912, 1.000] | 100% |
| Stereo relatives share a stereo_key | 30/40 = 0.750 [0.598, 0.858] | 100% |

## Pair precision and recall of "same parent"

| Reference | Items | Precision | Recall | Wrongly merged pairs | Wrongly split pairs |
|---|---|---|---|---|---|
| oracle | 489 | 1.0000 | 0.3258 | 0 | 180 |
| InChIKey | 489 | 1.0000 | 0.3210 | 0 | 184 |

Stereo cases by kind: {'E/Z': 4, 'R/S': 36}.
InChIKey review items (engine splits what InChI merges): 71.

## By group (all aspects correct)

| Group | Cases | Fully correct |
|---|---|---|
| duplicate | 56 | 56 |
| invalid | 27 | 18 |
| isotope | 20 | 0 |
| labelled | 22 | 0 |
| labelled-duplicate | 9 | 0 |
| near-miss | 45 | 45 |
| new | 19 | 19 |
| salt | 52 | 0 |
| salt-duplicate | 19 | 0 |
| stereo | 40 | 30 |

## Failures (385; up to 12 examples per aspect)

- **counterions** `c015` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `Cl.c1(/C(=C(\c2ccc(cc2)OCCN(C)C)c2ccccc2)CC)ccccc1`
- **counterions** `c019` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `OC(=O)CC(c1ccc(Cl)cc1)CN.Cl`
- **counterions** `c025` (salt): counterions {} != expected {'SODIUM': 1}  
  submitted: `OC([C@H](CCC(=O)O)NC(=O)N[C@H](C(=O)[O-])CCCCNC(c1ccc(nc1)F)=O)=O.[Na+]`
- **counterions** `c035` (salt-duplicate): counterions {} != expected {'ACETATE': 1}  
  submitted: `CC(=O)O.c1cccc(c1)CCC(C)NCC(O)c1ccc(O)c(c1)C(=O)N`
- **counterions** `c036` (salt): counterions {} != expected {'FORMATE': 1}  
  submitted: `OC=O.c1c(O)c(ccc1[C@H](CN)O)O`
- **counterions** `c038` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `O=C(c1sc(Nc2nc(C)nc(N3CCN(CCO)CC3)c2)nc1)Nc1c(cccc1C)Cl.Cl`
- **counterions** `c040` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `CC(C)([Si](F)(C(C)(C)C)c1ccc(cc1)C(NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N1CCN(CCN(CC(=O)O)CCN(CC(O)=O)CC1)CC(=O)O)C(=O)N[C@@H](C(=O)O)CCCCNC(CCC(=O)NCCC[C@H](C(O)=O)NC(CC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(O)=O)=O)=O)=O)C.Cl`
- **counterions** `c041` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `Cl.O=C([C@@H]1CCCN1C([C@H](CCCCN)N[C@@H](CCc1ccccc1)C(=O)O)=O)O`
- **counterions** `c043` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `c1(NC=O)cc(ccc1O)C(CNC(Cc1ccc(cc1)OC)C)O.Cl`
- **counterions** `c048` (salt): counterions {} != expected {'ACETATE': 1}  
  submitted: `C([C@H](N[C@@H](C)C(=O)N1[C@H]2CCC[C@H]2C[C@H]1C(O)=O)C(OCC)=O)Cc1ccccc1.CC(=O)O`
- **counterions** `c052` (salt-duplicate): counterions {} != expected {'ACETATE': 1}  
  submitted: `O=C(c1cc(C(CNC(C)CCc2ccccc2)O)ccc1O)N.CC(=O)O`
- **counterions** `c060` (salt): counterions {} != expected {'TFA': 1}  
  submitted: `c1ccc(Cl)c(c1C)NC(=O)c1cnc(Nc2cc(N3CCN(CC3)CCO)nc(C)n2)s1.OC(=O)C(F)(F)F`
- **form_type** `c010` (isotope): form type BASE != expected LABELLED  
  submitted: `[2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12`
- **form_type** `c015` (salt): form type BASE != expected SALT  
  submitted: `Cl.c1(/C(=C(\c2ccc(cc2)OCCN(C)C)c2ccccc2)CC)ccccc1`
- **form_type** `c019` (salt): form type BASE != expected SALT  
  submitted: `OC(=O)CC(c1ccc(Cl)cc1)CN.Cl`
- **form_type** `c022` (isotope): form type BASE != expected LABELLED  
  submitted: `CN(C)[13CH2]CC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21`
- **form_type** `c025` (salt): form type BASE != expected SALT  
  submitted: `OC([C@H](CCC(=O)O)NC(=O)N[C@H](C(=O)[O-])CCCCNC(c1ccc(nc1)F)=O)=O.[Na+]`
- **form_type** `c027` (labelled): form type BASE != expected LABELLED  
  submitted: `c1(C[C@H](C(=O)N[C@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(=O)O)C(=O)O)NC([C@H](NC(=O)CC[C@@H](N2CCN(CCN(CC([O-])=O)CCN(CC2)CC(=O)[O-])CC(=O)[O-])C(=O)O)Cc2cc(I)c(O)cc2)=O)ccccc1.[Lu+3]`
- **form_type** `c035` (salt-duplicate): form type BASE != expected SALT  
  submitted: `CC(=O)O.c1cccc(c1)CCC(C)NCC(O)c1ccc(O)c(c1)C(=O)N`
- **form_type** `c036` (salt): form type BASE != expected SALT  
  submitted: `OC=O.c1c(O)c(ccc1[C@H](CN)O)O`
- **form_type** `c038` (salt): form type BASE != expected SALT  
  submitted: `O=C(c1sc(Nc2nc(C)nc(N3CCN(CCO)CC3)c2)nc1)Nc1c(cccc1C)Cl.Cl`
- **form_type** `c040` (salt): form type BASE != expected SALT  
  submitted: `CC(C)([Si](F)(C(C)(C)C)c1ccc(cc1)C(NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N1CCN(CCN(CC(=O)O)CCN(CC(O)=O)CC1)CC(=O)O)C(=O)N[C@@H](C(=O)O)CCCCNC(CCC(=O)NCCC[C@H](C(O)=O)NC(CC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(O)=O)=O)=O)=O)C.Cl`
- **form_type** `c041` (salt): form type BASE != expected SALT  
  submitted: `Cl.O=C([C@@H]1CCCN1C([C@H](CCCCN)N[C@@H](CCc1ccccc1)C(=O)O)=O)O`
- **form_type** `c042` (labelled): form type BASE != expected LABELLED  
  submitted: `O=C(N1CCN(CCCN(C)c2ccc3nccc(c3c2)C(=O)NCC(N2[C@@H](CC(C2)(F)F)C#N)=O)CC1)CN1CCN(CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC1)CC([O-])=O.[Lu+3]`
- **isotopes** `c010` (isotope): isotopes {} != expected {('H', 2): 1}  
  submitted: `[2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12`
- **isotopes** `c022` (isotope): isotopes {} != expected {('C', 13): 1}  
  submitted: `CN(C)[13CH2]CC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21`
- **isotopes** `c073` (isotope): isotopes {} != expected {('N', 15): 1}  
  submitted: `N#CC[C@@H](C1CCCC1)[15n]1cc(-c2ncnc3[nH]ccc23)cn1`
- **isotopes** `c137` (isotope): isotopes {} != expected {('N', 15): 1}  
  submitted: `C[15NH]CCC(Oc1ccc(C(F)(F)F)cc1)c1ccccc1`
- **isotopes** `c141` (isotope): isotopes {} != expected {('N', 15): 1}  
  submitted: `CNC(=O)c1ccc(N2C(=S)N(c3ccc(C#[15N])c(C(F)(F)F)c3)C(=O)C2(C)C)cc1F`
- **isotopes** `c153` (isotope): isotopes {} != expected {('H', 2): 1}  
  submitted: `[2H]c1nc(Nc2ccc(N3CCNCC3)cn2)nc2c1c(C)c(C(C)=O)c(=O)n2C1CCCC1`
- **isotopes** `c156` (isotope): isotopes {} != expected {('H', 2): 1}  
  submitted: `[2H]C(Cc1ccccc1C(C)(C)O)[C@H](SCC1(CC(=O)O)CC1)c1cccc(/C=C/c2ccc3ccc(Cl)cc3n2)c1`
- **isotopes** `c186` (isotope): isotopes {} != expected {('N', 15): 1}  
  submitted: `Cc1c(F)c(F)cc(C[C@@H](N)CC(=O)[15N]2CCn3c(nnc3C(F)(F)F)C2)c1F`
- **isotopes** `c194` (isotope): isotopes {} != expected {('N', 15): 1}  
  submitted: `CCOC(=O)[15N]1CCC(=C2c3ccc(Cl)cc3CCc3cccnc32)CC1`
- **isotopes** `c199` (isotope): isotopes {} != expected {('N', 15): 1}  
  submitted: `N[C@@H](CC(=O)[15N]1CCn2c(nnc2C(F)(F)F)C1)Cc1cc(F)c(F)cc1F`
- **isotopes** `c214` (isotope): isotopes {} != expected {('C', 13): 1}  
  submitted: `CN[C@H](CC(C)C)C(=O)N[C@H]1C(=O)N[C@@H](CC(N)=O)C(=O)N[C@H]2C(=O)N[C@H]3C(=O)N[C@H](C(=O)N[C@H](C(=O)O)c4cc(O)cc(O)c4-c4cc3ccc4O)[C@H](O)c3ccc([13c](Cl)c3)Oc3cc2cc(c3O[C@@H]2O[C@H](CO)[C@@H](O)[C@H](O)[C@H]2O[C@H]2C[C@](C)(N)[C@H](O)[C@H](C)O2)Oc2ccc(cc2Cl)[C@H]1O`
- **isotopes** `c224` (isotope): isotopes {} != expected {('C', 13): 1}  
  submitted: `C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2ccc(NC(N)=O)cc2)NC(=O)[13C@H](Cc2ccc(NC(=O)[C@@H]3CC(=O)NC(=O)N3)cc2)NC(=O)[C@H](NC(=O)[C@H](Cc2ccc(Cl)cc2)NC(=O)CN2CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC2)CSSC[C@@H](C(=O)N[C@H](Cc2ccc(O)cc2)C(N)=O)NC1=O`
- **metal** `c027` (labelled): metal None != expected ('Lu', None)  
  submitted: `c1(C[C@H](C(=O)N[C@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(=O)O)C(=O)O)NC([C@H](NC(=O)CC[C@@H](N2CCN(CCN(CC([O-])=O)CCN(CC2)CC(=O)[O-])CC(=O)[O-])C(=O)O)Cc2cc(I)c(O)cc2)=O)ccccc1.[Lu+3]`
- **metal** `c042` (labelled): metal None != expected ('Lu', None)  
  submitted: `O=C(N1CCN(CCCN(C)c2ccc3nccc(c3c2)C(=O)NCC(N2[C@@H](CC(C2)(F)F)C#N)=O)CC1)CN1CCN(CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC1)CC([O-])=O.[Lu+3]`
- **metal** `c047` (labelled): metal None != expected ('Lu', 177)  
  submitted: `n1ccc(C(=O)NCC(=O)N2[C@@H](CC(Cl)(C2)F)C#N)c2c1ccc(OCCCN1CCN(CC1)C(=O)CN1CCN(CC([O-])=O)CCN(CC(=O)[O-])CCN(CC1)CC(=O)[O-])c2.[177Lu+3]`
- **metal** `c057` (labelled): metal None != expected ('Ac', 225)  
  submitted: `C1N(CCN([C@H](CCC(N[C@H](Cc2cc(c(cc2)O)I)C(N[C@@H](C(=O)N[C@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@H](NC(=O)N[C@@H](CCC(O)=O)C(O)=O)C(O)=O)C(O)=O)Cc2ccccc2)=O)=O)C(=O)O)CCN(CCN(CC([O-])=O)C1)CC([O-])=O)CC(=O)[O-].[225Ac+3]`
- **metal** `c070` (labelled): metal None != expected ('Lu', None)  
  submitted: `c1c2c(c[nH]c2ccc1)C[C@@H]1C(N[C@@H](CCCCN)C(N[C@@H]([C@H](O)C)C(N[C@@H](CSSC[C@@H](C(N[C@H](C(N1)=O)Cc1ccc(cc1)O)=O)NC(=O)[C@H](NC(=O)CN1CCN(CCN(CCN(CC1)CC([O-])=O)CC(=O)[O-])CC(=O)[O-])Cc1ccccc1)C(=O)N[C@@H]([C@H](O)C)C(=O)O)=O)=O)=O.[Lu+3]`
- **metal** `c071` (labelled): metal None != expected ('Ac', 225)  
  submitted: `c1cccc2c(c[nH]c21)C[C@@H]1C(=O)N[C@@H](CCCCN)C(N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC[C@H](C(=O)N[C@@H](Cc2ccc(O)cc2)C(=O)N1)NC([C@H](NC(CN1CCN(CCN(CC([O-])=O)CCN(CC([O-])=O)CC1)CC([O-])=O)=O)Cc1ccccc1)=O)C(N[C@H](CO)[C@H](O)C)=O)=O.[225Ac+3]`
- **metal** `c086` (labelled): metal None != expected ('Lu', None)  
  submitted: `C1CN(CCN(CCN(CCN1CC([O-])=O)CC([O-])=O)CC(=O)NCC1CCC(C(=O)N[C@H](Cc2cc3ccccc3cc2)C(NCCCC[C@H](NC(N[C@@H](CCC(=O)O)C(O)=O)=O)C(O)=O)=O)CC1)CC(=O)[O-].[Lu+3]`
- **metal** `c090` (labelled-duplicate): metal None != expected ('Ac', 225)  
  submitted: `C1CN(CC([O-])=O)CCN(CC([O-])=O)CCN(CCN1CC([O-])=O)CC(=O)N[C@@H](C(N[C@@H]1CSSC[C@H](NC(=O)[C@@H](NC([C@H](CCCCN)NC(=O)[C@H](NC(=O)[C@H](Cc2ccc(O)cc2)NC1=O)Cc1c2c(cccc2)[nH]c1)=O)[C@H](O)C)C(N[C@@H]([C@H](O)C)CO)=O)=O)Cc1ccccc1.[225Ac+3]`
- **metal** `c102` (labelled-duplicate): metal None != expected ('Lu', None)  
  submitted: `O=C([O-])CN1CCN(CCN(CC(=O)[O-])CCN(CC([O-])=O)CC1)CC(=O)N1CCN(CCCN(C)c2cc3c(cc2)nccc3C(=O)NCC(=O)N2CC(F)(C[C@H]2C#N)F)CC1.[Lu+3]`
- **metal** `c116` (labelled): metal None != expected ('Lu', 177)  
  submitted: `O[C@H](C)[C@@H](C(=O)O)NC([C@H]1NC([C@@H](NC([C@@H](NC(=O)[C@@H](Cc2c3ccccc3[nH]c2)NC(=O)[C@@H](NC(=O)[C@H](CSSC1)NC(=O)[C@H](NC(CN1CCN(CCN(CC([O-])=O)CCN(CC1)CC(=O)[O-])CC(=O)[O-])=O)Cc1ccccc1)Cc1ccc(O)cc1)CCCCN)=O)[C@@H](C)O)=O)=O.[177Lu+3]`
- **metal** `c136` (labelled): metal None != expected ('Lu', 177)  
  submitted: `c1c2c(ccc1OCCCN1CCN(C(CN3CCN(CC(=O)[O-])CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC3)=O)CC1)nccc2C(=O)NCC(=O)N1CC(F)(C[C@@H]1C#N)F.[177Lu+3]`
- **metal** `c145` (labelled-duplicate): metal None != expected ('Lu', None)  
  submitted: `C1CN(CCN([C@@H](C(=O)[O-])CCC(N[C@H](Cc2ccc(c(c2)I)O)C(=O)N[C@H](Cc2ccccc2)C(=O)N[C@H](CCCCNC(=O)CCCCCCC(NCCCC[C@@H](C(=O)[O-])NC(N[C@@H](CCC(=O)O)C(=O)O)=O)=O)C(=O)O)=O)CCN(CCN1CC(O)=O)CC(O)=O)CC([O-])=O.[Lu+3]`
- **parent** `c010` (isotope): parent [2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12 != oracle parent CC(=O)CC(c1ccccc1)c1c(O)c2ccccc2oc1=O  
  submitted: `[2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12`
- **parent** `c015` (salt): parent CC/C(=C(\c1ccccc1)c1ccc(OCCN(C)C)cc1)c1ccccc1.Cl != oracle parent CC/C(=C(\c1ccccc1)c1ccc(OCCN(C)C)cc1)c1ccccc1  
  submitted: `Cl.c1(/C(=C(\c2ccc(cc2)OCCN(C)C)c2ccccc2)CC)ccccc1`
- **parent** `c019` (salt): parent Cl.NCC(CC(=O)O)c1ccc(Cl)cc1 != oracle parent NCC(CC(=O)O)c1ccc(Cl)cc1  
  submitted: `OC(=O)CC(c1ccc(Cl)cc1)CN.Cl`
- **parent** `c021` (stereo): parent C=C[C@@H]1CN2CC[C@@H]1C[C@H]2[C@H](O)c1ccnc2ccc(OC)cc12.Cl != oracle parent C=C[C@@H]1CN2CC[C@@H]1C[C@H]2[C@H](O)c1ccnc2ccc(OC)cc12  
  submitted: `c1nc2c(cc(cc2)OC)c(c1)[C@H]([C@H]1N2C[C@H]([C@H](CC2)C1)C=C)O.Cl`
- **parent** `c022` (isotope): parent CN(C)[13CH2]CC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21 != oracle parent CN(C)CCC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21  
  submitted: `CN(C)[13CH2]CC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21`
- **parent** `c025` (salt): parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)c1ccc(F)nc1)C(=O)[O-])C(=O)O.[Na+] != oracle parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)c1ccc(F)nc1)C(=O)O)C(=O)O  
  submitted: `OC([C@H](CCC(=O)O)NC(=O)N[C@H](C(=O)[O-])CCCCNC(c1ccc(nc1)F)=O)=O.[Na+]`
- **parent** `c027` (labelled): parent O=C([O-])CN1CCN(CC(=O)[O-])CCN([C@H](CCC(=O)N[C@H](Cc2ccc(O)c(I)c2)C(=O)N[C@H](C != oracle parent O=C(O)CC[C@H](NC(=O)N[C@@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@@H](NC(=O)[C@@H](Cc1ccc  
  submitted: `c1(C[C@H](C(=O)N[C@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(=O)O)C(=O)O)NC([C@H](NC(=O)CC[C@@H](N2CCN(CCN(CC([O-])=O)CCN(CC2)CC(=O)[O-])CC(=O)[O-])C(=O)O)Cc2cc(I)c(O)cc2)=O)ccccc1.[Lu+3]`
- **parent** `c035` (salt-duplicate): parent CC(=O)O.CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1 != oracle parent CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1  
  submitted: `CC(=O)O.c1cccc(c1)CCC(C)NCC(O)c1ccc(O)c(c1)C(=O)N`
- **parent** `c036` (salt): parent NC[C@H](O)c1ccc(O)c(O)c1.O=CO != oracle parent NC[C@H](O)c1ccc(O)c(O)c1  
  submitted: `OC=O.c1c(O)c(ccc1[C@H](CN)O)O`
- **parent** `c038` (salt): parent Cc1nc(Nc2ncc(C(=O)Nc3c(C)cccc3Cl)s2)cc(N2CCN(CCO)CC2)n1.Cl != oracle parent Cc1nc(Nc2ncc(C(=O)Nc3c(C)cccc3Cl)s2)cc(N2CCN(CCO)CC2)n1  
  submitted: `O=C(c1sc(Nc2nc(C)nc(N3CCN(CCO)CC3)c2)nc1)Nc1c(cccc1C)Cl.Cl`
- **parent** `c040` (salt): parent CC(C)(C)[Si](F)(c1ccc(C(=O)NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N2CCN(CC(=O)O)CCN(CC(= != oracle parent CC(C)(C)[Si](F)(c1ccc(C(=O)NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N2CCN(CC(=O)O)CCN(CC(=  
  submitted: `CC(C)([Si](F)(C(C)(C)C)c1ccc(cc1)C(NC[C@@H](NC(=O)CC[C@@H](C(=O)O)N1CCN(CCN(CC(=O)O)CCN(CC(O)=O)CC1)CC(=O)O)C(=O)N[C@@H](C(=O)O)CCCCNC(CCC(=O)NCCC[C@H](C(O)=O)NC(CC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(O)=O)=O)=O)=O)C.Cl`
- **parent** `c041` (salt): parent Cl.NCCCC[C@H](N[C@@H](CCc1ccccc1)C(=O)O)C(=O)N1CCC[C@H]1C(=O)O != oracle parent NCCCC[C@H](N[C@@H](CCc1ccccc1)C(=O)O)C(=O)N1CCC[C@H]1C(=O)O  
  submitted: `Cl.O=C([C@@H]1CCCN1C([C@H](CCCCN)N[C@@H](CCc1ccccc1)C(=O)O)=O)O`
- **rejection** `c018` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `C1COCCOCCN(CCOCCOCCN1CC2=NC(=CC=C2)C(=O)O)CC3=NC(=CC=C3)C(=O)O.CCO`
- **rejection** `c023` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `CNCCC(C1=CC=CC=C1)OC2=CC=C(C=C2)C(F)(F)F.CCO`
- **rejection** `c034` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `C[C@H]([C@H]1C(=O)N[C@@H](CSSC[C@@H](C(=O)N[C@H](C(=O)N[C@@H](C(=O)N[C@H](C(=O)N1)CCCCN)CC2=CNC3=CC=CC=C32)CC4=CC=CC5=CC=CC=C54)NC(=O)[C@@H](CC6=CC=CC=C6)NC(=O)CN7CCN(CCN(CCN(CC7)CC(=O)O)CC(=O)O)CC(=O)O)C(=O)N[C@H](CO)[C@@H](C)O)O.OS(=O)(=O)C`
- **rejection** `c236` (invalid): expected a rejection (UNSUPPORTED_METAL) but the structure was accepted  
  submitted: `CC1=C(N2[C@@H]([C@@H](C2=O)NC(=O)[C@@H](C3=CC=CC=C3)N)SC1)C(=O)O.[In+3]`
- **rejection** `c338` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `Cc1cccc(C(C)(C)O)c1CC[C@@H](SCC1(CC(=O)O)CC1)c1cccc(/C=C/c2ccc3ccc(Cl)cc3n2)c1.OS(=O)(=O)C`
- **rejection** `c343` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `CCCN1CCCC[C@H]1C(=O)NC2=C(C=CC=C2C)C.OS(=O)(=O)C`
- **rejection** `c376` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `CN1CCN(C2=Nc3cc(F)ccc3Nc3ccccc32)CC1.CCN(CC)CC`
- **rejection** `c393` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `CCC(CC)O[C@@H]1C=C(C[C@@H]([C@H]1NC(=O)C)N)C(=O)OCC.CCN(CC)CC`
- **rejection** `c397` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `CCCCc1nc2c(C)cc(-c3nc4ccccc4n3C)cc2n1Cc1ccc(-c2ccccc2C(=O)O)cc1.CCN(CC)CC`

Failures by aspect: counterions 71, form_type 122, isotopes 20, metal 31, parent 132, rejection 9.
