# Layer 1: chemistry engine correctness (`baseline-naive-canonical-smiles`, split: dev)

91 labelled cases plus 207 seed parents. No registry or backend is involved.
Oracle = PR #8's independent parent derivation (same team and library, so agreement shows consistency, not chemical truth).

## Results

| Measure | Result | Internal target |
|---|---|---|
| Invalid cases rejected with the expected reason code | 11/13 = 0.846 [0.578, 0.957] | 100% |
| Valid cases wrongly rejected | 0 of 78 | 0 |
| Components match labels, where labelled (counterions, metal, isotope, form type) | 0/33 = 0.000 [0.000, 0.104] | 100% |
| Parent equals oracle parent | 44/78 = 0.564 [0.454, 0.669] | report |
| Isotope cases: parent equals the unlabelled parent | 0/5 = 0.000 [0.000, 0.434] | 100% |
| Atom-order invariance (random redraws) | 1435/1435 = 1.000 [0.997, 1.000] | 100% |
| Parent is a fixed point of the engine | 287/287 = 1.000 [0.987, 1.000] | 100% |
| Stereo relatives kept as separate parents | 10/10 = 1.000 [0.722, 1.000] | 100% |
| Stereo relatives share a stereo_key | 9/10 = 0.900 [0.596, 0.982] | 100% |

## Pair precision and recall of "same parent"

| Reference | Items | Precision | Recall | Wrongly merged pairs | Wrongly split pairs |
|---|---|---|---|---|---|
| oracle | 285 | 1.0000 | 0.4130 | 0 | 27 |
| InChIKey | 285 | 1.0000 | 0.4130 | 0 | 27 |

Stereo cases by kind: {'R/S': 10}.
InChIKey review items (engine splits what InChI merges): 19.

## By group (all aspects correct)

| Group | Cases | Fully correct |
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
| stereo | 10 | 9 |

## Failures (102; up to 12 examples per aspect)

- **counterions** `c032` (salt): counterions {} != expected {'ACETATE': 1}  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
- **counterions** `c044` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `Cl.c1c(cccc1)C(Oc1ccc(C(F)(F)F)cc1)CCNC`
- **counterions** `c111` (salt): counterions {} != expected {'TFA': 1}  
  submitted: `OC(=O)C(F)(F)F.c1cc([C@H](CNC)O)cc(O)c1O`
- **counterions** `c128` (salt-duplicate): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `Cl.c1c(OC(CCNC)c2ccccc2)ccc(C(F)(F)F)c1`
- **counterions** `c171` (salt-duplicate): counterions {} != expected {'FORMATE': 1}  
  submitted: `OC=O.C1(C(CCCC1)=O)(N(C)C)c1ccccc1Cl`
- **counterions** `c178` (salt-duplicate): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `C[C@@]1(OC)C[C@@H](C)C([C@H](C)[C@H]([C@](C)(O)[C@@H](CC)OC(=O)[C@@H]([C@H]([C@H](C)[C@H]1O[C@@H]1O[C@H](C)C[C@H](N(C)C)[C@H]1O)O[C@@H]1O[C@@H](C)[C@H](O)[C@@](OC)(C)C1)C)O)=O.Cl`
- **counterions** `c252` (salt-duplicate): counterions {} != expected {'FORMATE': 1}  
  submitted: `c12[C@@]34[C@@]5([C@H](N(CC3)CC=C)Cc1ccc(c2O[C@H]4C(=O)CC5)O)O.OC=O`
- **counterions** `c270` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `Cl.O([C@H]1O[C@H](C[C@@H](N(C)C)[C@@H]1O)C)[C@@H]1[C@](C[C@H](C)C(=O)[C@@H](C)[C@@H]([C@@](C)(O)[C@@H](OC([C@H]([C@H](O[C@@H]2C[C@@]([C@@H]([C@H](O2)C)O)(OC)CC)[C@H]1C)C)=O)CC)O)(OC)C`
- **counterions** `c271` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `c1(C[C@H](C(=O)N)NC([C@@H]2CSSC[C@H](C(N[C@@H](Cc3ccc(cc3)NC([C@H]3NC(=O)NC(=O)C3)=O)C(N[C@@H](C(N[C@H](C(N[C@@H]([C@@H](C)O)C(N2)=O)=O)CCCCN)=O)Cc2ccc(cc2)NC(=O)N)=O)=O)NC([C@H](Cc2ccc(Cl)cc2)NC(=O)CN2CCN(CC(=O)O)CCN(CCN(CC(O)=O)CC2)CC(=O)O)=O)=O)ccc(cc1)O.Cl`
- **counterions** `c274` (salt): counterions {} != expected {'TFA': 1}  
  submitted: `[C@H](N)(CC(=O)N1CCn2c(C1)nnc2C(F)(F)F)Cc1c(c(C)c(F)c(c1)F)F.OC(=O)C(F)(F)F`
- **counterions** `c329` (salt): counterions {} != expected {'ACETATE': 1}  
  submitted: `CC(=O)O.C1[C@@H]2N([C@@H](C[C@@H]2CCC1)C(=O)O)C(=O)[C@H](C)N[C@H](C(OCC)=O)CCC`
- **counterions** `c331` (salt): counterions {} != expected {'ACETATE': 1}  
  submitted: `CC(=O)O.c12cc(ccc1Nc1c(cccc1)C(=N2)N1CCN(C)CC1)Cl`
- **form_type** `c032` (salt): form type BASE != expected SALT  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
- **form_type** `c044` (salt): form type BASE != expected SALT  
  submitted: `Cl.c1c(cccc1)C(Oc1ccc(C(F)(F)F)cc1)CCNC`
- **form_type** `c051` (labelled-duplicate): form type BASE != expected LABELLED  
  submitted: `c1cc2nccc(c2cc1OCCCN1CCN(C(=O)CN2CCN(CCN(CC([O-])=O)CCN(CC(=O)[O-])CC2)CC([O-])=O)CC1)C(NCC(N1[C@H](C#N)CC(C1)(F)Cl)=O)=O.[177Lu+3]`
- **form_type** `c058` (labelled): form type BASE != expected LABELLED  
  submitted: `c1ccccc1C[C@@H](NC(CN1CCN(CCN(CCN(CC1)CC([O-])=O)CC(=O)[O-])CC([O-])=O)=O)C(N[C@@H]1C(N[C@@H](Cc2ccc(O)cc2)C(=O)N[C@@H](C(N[C@@H](CCCCN)C(=O)N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC1)C(=O)N[C@H](C(=O)O)[C@@H](C)O)=O)Cc1c[nH]c2ccccc21)=O)=O.[225Ac+3]`
- **form_type** `c064` (isotope): form type BASE != expected LABELLED  
  submitted: `O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])c[13cH]1)C(Cl)Cl`
- **form_type** `c067` (labelled-duplicate): form type BASE != expected LABELLED  
  submitted: `C(NCC(N1CC(C[C@H]1C#N)(F)Cl)=O)(c1ccnc2ccc(cc21)OCCCN1CCN(CC1)C(CN1CCN(CC(=O)[O-])CCN(CC([O-])=O)CCN(CC(=O)[O-])CC1)=O)=O.[177Lu+3]`
- **form_type** `c068` (labelled): form type BASE != expected LABELLED  
  submitted: `[O-]C(CN1CCN(CC([O-])=O)CCN(CC(N[C@H](Cc2ccccc2)C(=O)N[C@@H]2CSSC[C@H](NC([C@@H](NC([C@H](CCCCN)NC([C@@H](Cc3c[nH]c4ccccc43)NC(=O)[C@@H](NC2=O)Cc2ccc(O)cc2)=O)=O)[C@H](O)C)=O)C(=O)N[C@H](CO)[C@H](O)C)=O)CCN(CC1)CC(=O)[O-])=O.[177Lu+3]`
- **form_type** `c074` (labelled): form type BASE != expected LABELLED  
  submitted: `[O-]C(CN1CCN(CCN(CCN(CC1)CC(=O)O)CC([O-])=O)CC(=O)[O-])=O.[Lu+3]`
- **form_type** `c075` (isotope): form type BASE != expected LABELLED  
  submitted: `[2H][C@@]1(C(=O)O)N2C(=O)[C@@H](NC(=O)[C@H](N)c3ccc(O)cc3)[C@H]2SC1(C)C`
- **form_type** `c082` (labelled): form type BASE != expected LABELLED  
  submitted: `[C@@H]1(NC([C@@H](NC([C@@H](CSSC[C@H](NC(=O)[C@H]([C@H](O)C)NC(=O)[C@@H](NC1=O)CCCCN)C(=O)N[C@H](Cc1ccc(cc1)O)C(N)=O)NC([C@H](Cc1ccc(cc1)Cl)NC(=O)CN1CCN(CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC1)CC(=O)[O-])=O)=O)Cc1ccc(NC(=O)[C@@H]2CC(NC(=O)N2)=O)cc1)=O)Cc1ccc(NC(N)=O)cc1.[Lu+3]`
- **form_type** `c108` (labelled): form type BASE != expected LABELLED  
  submitted: `N1C([C@H]([C@@H](C)O)NC(=O)[C@H](CCCCN)NC(=O)[C@H](NC([C@@H](NC([C@H](CSSC[C@H]1C(N[C@H](CO)[C@H](O)C)=O)NC(=O)[C@H](NC(CN1CCN(CC([O-])=O)CCN(CC(=O)[O-])CCN(CC([O-])=O)CC1)=O)Cc1ccccc1)=O)Cc1ccc(cc1)O)=O)Cc1c2c([nH]c1)cccc2)=O.[177Lu+3]`
- **form_type** `c111` (salt): form type BASE != expected SALT  
  submitted: `OC(=O)C(F)(F)F.c1cc([C@H](CNC)O)cc(O)c1O`
- **isotopes** `c064` (isotope): isotopes {} != expected {('C', 13): 1}  
  submitted: `O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])c[13cH]1)C(Cl)Cl`
- **isotopes** `c075` (isotope): isotopes {} != expected {('H', 2): 1}  
  submitted: `[2H][C@@]1(C(=O)O)N2C(=O)[C@@H](NC(=O)[C@H](N)c3ccc(O)cc3)[C@H]2SC1(C)C`
- **isotopes** `c245` (isotope): isotopes {} != expected {('C', 13): 1}  
  submitted: `CC[C@H](C)C(=O)O[C@H]1C[C@H](O)[13CH]=C2C=C[C@H](C)[C@H](CC[C@@H](O)C[C@@H](O)CC(=O)O)[C@H]21`
- **isotopes** `c250` (isotope): isotopes {} != expected {('H', 2): 1}  
  submitted: `[2H]c1cc(NC(N)=O)ccc1C[C@H]1NC(=O)[C@H](Cc2ccc(NC(=O)[C@@H]3CC(=O)NC(=O)N3)cc2)NC(=O)[C@H](NC(=O)[C@H](Cc2ccc(Cl)cc2)NC(=O)CCC(C(=O)O)N2CCN(CC(=O)O)CCN(CC(=O)O)CC2)CSSC[C@@H](C(=O)N[C@H](Cc2ccc(O)cc2)C(N)=O)NC(=O)[C@H]([C@@H](C)O)NC(=O)[C@H](CCCCN)NC1=O`
- **isotopes** `c302` (isotope): isotopes {} != expected {('C', 13): 1}  
  submitted: `N#C[C@@H]1CC(F)(F)CN1C(=O)CNC(=O)c1ccnc2ccc(OCC[13CH2]N3CCN(C(=O)CN4CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC4)CC3)cc12`
- **metal** `c051` (labelled-duplicate): metal None != expected ('Lu', 177)  
  submitted: `c1cc2nccc(c2cc1OCCCN1CCN(C(=O)CN2CCN(CCN(CC([O-])=O)CCN(CC(=O)[O-])CC2)CC([O-])=O)CC1)C(NCC(N1[C@H](C#N)CC(C1)(F)Cl)=O)=O.[177Lu+3]`
- **metal** `c058` (labelled): metal None != expected ('Ac', 225)  
  submitted: `c1ccccc1C[C@@H](NC(CN1CCN(CCN(CCN(CC1)CC([O-])=O)CC(=O)[O-])CC([O-])=O)=O)C(N[C@@H]1C(N[C@@H](Cc2ccc(O)cc2)C(=O)N[C@@H](C(N[C@@H](CCCCN)C(=O)N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC1)C(=O)N[C@H](C(=O)O)[C@@H](C)O)=O)Cc1c[nH]c2ccccc21)=O)=O.[225Ac+3]`
- **metal** `c067` (labelled-duplicate): metal None != expected ('Lu', 177)  
  submitted: `C(NCC(N1CC(C[C@H]1C#N)(F)Cl)=O)(c1ccnc2ccc(cc21)OCCCN1CCN(CC1)C(CN1CCN(CC(=O)[O-])CCN(CC([O-])=O)CCN(CC(=O)[O-])CC1)=O)=O.[177Lu+3]`
- **metal** `c068` (labelled): metal None != expected ('Lu', 177)  
  submitted: `[O-]C(CN1CCN(CC([O-])=O)CCN(CC(N[C@H](Cc2ccccc2)C(=O)N[C@@H]2CSSC[C@H](NC([C@@H](NC([C@H](CCCCN)NC([C@@H](Cc3c[nH]c4ccccc43)NC(=O)[C@@H](NC2=O)Cc2ccc(O)cc2)=O)=O)[C@H](O)C)=O)C(=O)N[C@H](CO)[C@H](O)C)=O)CCN(CC1)CC(=O)[O-])=O.[177Lu+3]`
- **metal** `c074` (labelled): metal None != expected ('Lu', None)  
  submitted: `[O-]C(CN1CCN(CCN(CCN(CC1)CC(=O)O)CC([O-])=O)CC(=O)[O-])=O.[Lu+3]`
- **metal** `c082` (labelled): metal None != expected ('Lu', None)  
  submitted: `[C@@H]1(NC([C@@H](NC([C@@H](CSSC[C@H](NC(=O)[C@H]([C@H](O)C)NC(=O)[C@@H](NC1=O)CCCCN)C(=O)N[C@H](Cc1ccc(cc1)O)C(N)=O)NC([C@H](Cc1ccc(cc1)Cl)NC(=O)CN1CCN(CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC1)CC(=O)[O-])=O)=O)Cc1ccc(NC(=O)[C@@H]2CC(NC(=O)N2)=O)cc1)=O)Cc1ccc(NC(N)=O)cc1.[Lu+3]`
- **metal** `c108` (labelled): metal None != expected ('Lu', 177)  
  submitted: `N1C([C@H]([C@@H](C)O)NC(=O)[C@H](CCCCN)NC(=O)[C@H](NC([C@@H](NC([C@H](CSSC[C@H]1C(N[C@H](CO)[C@H](O)C)=O)NC(=O)[C@H](NC(CN1CCN(CC([O-])=O)CCN(CC(=O)[O-])CCN(CC([O-])=O)CC1)=O)Cc1ccccc1)=O)Cc1ccc(cc1)O)=O)Cc1c2c([nH]c1)cccc2)=O.[177Lu+3]`
- **metal** `c122` (labelled): metal None != expected ('Lu', 177)  
  submitted: `C(NCc1ccc(C(=O)NCCC[C@H]2N(C([C@@H](Cc3ccc(cc3)O)NC(CNC([C@H](Cc3ccc4c(cccc4)c3)NC(=O)[C@@H](NC2=O)CCCN=C(N)N)=O)=O)=O)C)cc1)(=O)CN1CCN(CC(=O)[O-])CCN(CCN(CC(=O)[O-])CC1)CC([O-])=O.[177Lu+3]`
- **metal** `c168` (labelled-duplicate): metal None != expected ('Lu', 177)  
  submitted: `FC1(CN(C(=O)CNC(c2c3c(ccc(OCCCN4CCN(CC4)C(CN4CCN(CCN(CC(=O)[O-])CCN(CC4)CC(=O)[O-])CC([O-])=O)=O)c3)ncc2)=O)[C@H](C#N)C1)Cl.[177Lu+3]`
- **metal** `c189` (labelled-duplicate): metal None != expected ('Ac', 225)  
  submitted: `[nH]1cc(C[C@H]2NC(=O)[C@@H](NC(=O)[C@H](NC(=O)[C@@H](Cc3ccccc3)NC(=O)CN3CCN(CC([O-])=O)CCN(CC([O-])=O)CCN(CC([O-])=O)CC3)CSSC[C@@H](C(=O)N[C@H](CO)[C@@H](C)O)NC(=O)[C@@H](NC(=O)[C@@H](NC2=O)CCCCN)[C@H](O)C)Cc2ccc(O)cc2)c2ccccc21.[225Ac+3]`
- **metal** `c191` (labelled): metal None != expected ('Ac', 225)  
  submitted: `O=C1N[C@H](C(=O)N[C@H](Cc2ccc(O)cc2)C(N)=O)CSSC[C@@H](NC(=O)[C@H](Cc2ccc(cc2)Cl)NC(CN2CCN(CC([O-])=O)CCN(CCN(CC2)CC([O-])=O)CC(=O)[O-])=O)C(N[C@H](C(=O)N[C@H](Cc2ccc(cc2)NC(=O)N)C(=O)N[C@H](C(N[C@H]1[C@H](O)C)=O)CCCCN)Cc1ccc(cc1)NC([C@@H]1CC(NC(N1)=O)=O)=O)=O.[225Ac+3]`
- **metal** `c220` (labelled): metal None != expected ('Ac', 225)  
  submitted: `c12ccc(cc1cccc2)C[C@H](NC(C1CCC(CNC(CN2CCN(CC(=O)[O-])CCN(CCN(CC(=O)[O-])CC2)CC(=O)[O-])=O)CC1)=O)C(NCCCC[C@@H](C(O)=O)NC(=O)N[C@@H](CCC(=O)O)C(O)=O)=O.[225Ac+3]`
- **parent** `c017` (stereo): parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc  
  submitted: `C(CCCN)[C@@H]1NC(=O)[C@@H](Cc2c3c([nH]c2)cccc3)NC(=O)[C@H](Cc2ccc(cc2)O)NC(=O)[C@@H](CSSC[C@H](NC([C@H]([C@H](O)C)NC1=O)=O)C(N[C@@H]([C@H](O)C)CO)=O)NC([C@H](NC(=O)CN1CCN(CCN(CCN(CC(O)=O)CC1)CC(O)=O)CC(=O)O)Cc1ccccc1)=O.Cl`
- **parent** `c032` (salt): parent CC(=O)O.CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1 != oracle parent CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
- **parent** `c044` (salt): parent CNCCC(Oc1ccc(C(F)(F)F)cc1)c1ccccc1.Cl != oracle parent CNCCC(Oc1ccc(C(F)(F)F)cc1)c1ccccc1  
  submitted: `Cl.c1c(cccc1)C(Oc1ccc(C(F)(F)F)cc1)CCNC`
- **parent** `c051` (labelled-duplicate): parent N#C[C@@H]1CC(F)(Cl)CN1C(=O)CNC(=O)c1ccnc2ccc(OCCCN3CCN(C(=O)CN4CCN(CC(=O)[O-])CC != oracle parent N#C[C@@H]1CC(F)(Cl)CN1C(=O)CNC(=O)c1ccnc2ccc(OCCCN3CCN(C(=O)CN4CCN(CC(=O)O)CCN(C  
  submitted: `c1cc2nccc(c2cc1OCCCN1CCN(C(=O)CN2CCN(CCN(CC([O-])=O)CCN(CC(=O)[O-])CC2)CC([O-])=O)CC1)C(NCC(N1[C@H](C#N)CC(C1)(F)Cl)=O)=O.[177Lu+3]`
- **parent** `c058` (labelled): parent C[C@@H](O)[C@H](NC(=O)[C@@H]1CSSC[C@H](NC(=O)[C@@H](Cc2ccccc2)NC(=O)CN2CCN(CC(=O != oracle parent C[C@@H](O)[C@H](NC(=O)[C@@H]1CSSC[C@H](NC(=O)[C@@H](Cc2ccccc2)NC(=O)CN2CCN(CC(=O  
  submitted: `c1ccccc1C[C@@H](NC(CN1CCN(CCN(CCN(CC1)CC([O-])=O)CC(=O)[O-])CC([O-])=O)=O)C(N[C@@H]1C(N[C@@H](Cc2ccc(O)cc2)C(=O)N[C@@H](C(N[C@@H](CCCCN)C(=O)N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC1)C(=O)N[C@H](C(=O)O)[C@@H](C)O)=O)Cc1c[nH]c2ccccc21)=O)=O.[225Ac+3]`
- **parent** `c064` (isotope): parent O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])c[13cH]1)C(Cl)Cl != oracle parent O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])cc1)C(Cl)Cl  
  submitted: `O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])c[13cH]1)C(Cl)Cl`
- **parent** `c067` (labelled-duplicate): parent N#C[C@@H]1CC(F)(Cl)CN1C(=O)CNC(=O)c1ccnc2ccc(OCCCN3CCN(C(=O)CN4CCN(CC(=O)[O-])CC != oracle parent N#C[C@@H]1CC(F)(Cl)CN1C(=O)CNC(=O)c1ccnc2ccc(OCCCN3CCN(C(=O)CN4CCN(CC(=O)O)CCN(C  
  submitted: `C(NCC(N1CC(C[C@H]1C#N)(F)Cl)=O)(c1ccnc2ccc(cc21)OCCCN1CCN(CC1)C(CN1CCN(CC(=O)[O-])CCN(CC([O-])=O)CCN(CC(=O)[O-])CC1)=O)=O.[177Lu+3]`
- **parent** `c068` (labelled): parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc  
  submitted: `[O-]C(CN1CCN(CC([O-])=O)CCN(CC(N[C@H](Cc2ccccc2)C(=O)N[C@@H]2CSSC[C@H](NC([C@@H](NC([C@H](CCCCN)NC([C@@H](Cc3c[nH]c4ccccc43)NC(=O)[C@@H](NC2=O)Cc2ccc(O)cc2)=O)=O)[C@H](O)C)=O)C(=O)N[C@H](CO)[C@H](O)C)=O)CCN(CC1)CC(=O)[O-])=O.[177Lu+3]`
- **parent** `c074` (labelled): parent O=C([O-])CN1CCN(CC(=O)[O-])CCN(CC(=O)O)CCN(CC(=O)[O-])CC1.[Lu+3] != oracle parent O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC1  
  submitted: `[O-]C(CN1CCN(CCN(CCN(CC1)CC(=O)O)CC([O-])=O)CC(=O)[O-])=O.[Lu+3]`
- **parent** `c075` (isotope): parent [2H][C@@]1(C(=O)O)N2C(=O)[C@@H](NC(=O)[C@H](N)c3ccc(O)cc3)[C@H]2SC1(C)C != oracle parent CC1(C)S[C@@H]2[C@H](NC(=O)[C@H](N)c3ccc(O)cc3)C(=O)N2[C@H]1C(=O)O  
  submitted: `[2H][C@@]1(C(=O)O)N2C(=O)[C@@H](NC(=O)[C@H](N)c3ccc(O)cc3)[C@H]2SC1(C)C`
- **parent** `c082` (labelled): parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2ccc(NC(N)=O)cc2)NC(=O)[C@H](C != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2ccc(NC(N)=O)cc2)NC(=O)[C@H](C  
  submitted: `[C@@H]1(NC([C@@H](NC([C@@H](CSSC[C@H](NC(=O)[C@H]([C@H](O)C)NC(=O)[C@@H](NC1=O)CCCCN)C(=O)N[C@H](Cc1ccc(cc1)O)C(N)=O)NC([C@H](Cc1ccc(cc1)Cl)NC(=O)CN1CCN(CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC1)CC(=O)[O-])=O)=O)Cc1ccc(NC(=O)[C@@H]2CC(NC(=O)N2)=O)cc1)=O)Cc1ccc(NC(N)=O)cc1.[Lu+3]`
- **parent** `c108` (labelled): parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc  
  submitted: `N1C([C@H]([C@@H](C)O)NC(=O)[C@H](CCCCN)NC(=O)[C@H](NC([C@@H](NC([C@H](CSSC[C@H]1C(N[C@H](CO)[C@H](O)C)=O)NC(=O)[C@H](NC(CN1CCN(CC([O-])=O)CCN(CC(=O)[O-])CCN(CC([O-])=O)CC1)=O)Cc1ccccc1)=O)Cc1ccc(cc1)O)=O)Cc1c2c([nH]c1)cccc2)=O.[177Lu+3]`
- **rejection** `c003` (invalid): expected a rejection (UNSUPPORTED_METAL) but the structure was accepted  
  submitted: `CC(C)(C)C#C/C=C/CN(C)CC1=CC=CC2=CC=CC=C21.[Cu+2]`
- **rejection** `c133` (invalid): expected a rejection (UNSUPPORTED_METAL) but the structure was accepted  
  submitted: `COC1=C(C=C2C(=C1)CC(C2=O)CC3CCN(CC3)CC4=CC=CC=C4)OC.[Y+3]`

Failures by aspect: counterions 14, form_type 33, isotopes 5, metal 14, parent 34, rejection 2.
