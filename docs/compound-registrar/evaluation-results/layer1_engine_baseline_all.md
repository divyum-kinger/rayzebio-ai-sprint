# Layer 1: chemistry engine correctness (`baseline-naive-canonical-smiles`, split: all)

400 labelled cases plus 207 seed parents. No registry or backend is involved.
Oracle = PR #8's independent parent derivation (same team and library, so agreement shows consistency, not chemical truth).

## Results

| Measure | Result | Internal target |
|---|---|---|
| Invalid cases rejected with the expected reason code | 29/40 = 0.725 [0.572, 0.839] | 100% |
| Valid cases wrongly rejected | 0 of 360 | 0 |
| Components match labels, where labelled (counterions, metal, isotope, form type) | 0/155 = 0.000 [0.000, 0.024] | 100% |
| Parent equals oracle parent | 194/360 = 0.539 [0.487, 0.590] | report |
| Isotope cases: parent equals the unlabelled parent | 0/25 = 0.000 [0.000, 0.133] | 100% |
| Atom-order invariance (random redraws) | 2890/2890 = 1.000 [0.999, 1.000] | 100% |
| Parent is a fixed point of the engine | 578/578 = 1.000 [0.993, 1.000] | 100% |
| Stereo relatives kept as separate parents | 50/50 = 1.000 [0.929, 1.000] | 100% |
| Stereo relatives share a stereo_key | 39/50 = 0.780 [0.648, 0.872] | 100% |

## Pair precision and recall of "same parent"

| Reference | Items | Precision | Recall | Wrongly merged pairs | Wrongly split pairs |
|---|---|---|---|---|---|
| oracle | 567 | 1.0000 | 0.3318 | 0 | 286 |
| InChIKey | 567 | 1.0000 | 0.3287 | 0 | 290 |

Stereo cases by kind: {'E/Z': 4, 'R/S': 46}.
InChIKey review items (engine splits what InChI merges): 82.

## By group (all aspects correct)

| Group | Cases | Fully correct |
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
| stereo | 50 | 39 |

## Failures (487; up to 12 examples per aspect)

- **counterions** `c015` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `Cl.c1(/C(=C(\c2ccc(cc2)OCCN(C)C)c2ccccc2)CC)ccccc1`
- **counterions** `c019` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `OC(=O)CC(c1ccc(Cl)cc1)CN.Cl`
- **counterions** `c025` (salt): counterions {} != expected {'SODIUM': 1}  
  submitted: `OC([C@H](CCC(=O)O)NC(=O)N[C@H](C(=O)[O-])CCCCNC(c1ccc(nc1)F)=O)=O.[Na+]`
- **counterions** `c032` (salt): counterions {} != expected {'ACETATE': 1}  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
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
- **counterions** `c044` (salt): counterions {} != expected {'CHLORIDE': 1}  
  submitted: `Cl.c1c(cccc1)C(Oc1ccc(C(F)(F)F)cc1)CCNC`
- **counterions** `c048` (salt): counterions {} != expected {'ACETATE': 1}  
  submitted: `C([C@H](N[C@@H](C)C(=O)N1[C@H]2CCC[C@H]2C[C@H]1C(O)=O)C(OCC)=O)Cc1ccccc1.CC(=O)O`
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
- **form_type** `c032` (salt): form type BASE != expected SALT  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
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
- **isotopes** `c010` (isotope): isotopes {} != expected {('H', 2): 1}  
  submitted: `[2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12`
- **isotopes** `c022` (isotope): isotopes {} != expected {('C', 13): 1}  
  submitted: `CN(C)[13CH2]CC[C@@]1(c2ccc(F)cc2)OCc2cc(C#N)ccc21`
- **isotopes** `c064` (isotope): isotopes {} != expected {('C', 13): 1}  
  submitted: `O=C(N[C@H](CO)[C@H](O)c1ccc([N+](=O)[O-])c[13cH]1)C(Cl)Cl`
- **isotopes** `c073` (isotope): isotopes {} != expected {('N', 15): 1}  
  submitted: `N#CC[C@@H](C1CCCC1)[15n]1cc(-c2ncnc3[nH]ccc23)cn1`
- **isotopes** `c075` (isotope): isotopes {} != expected {('H', 2): 1}  
  submitted: `[2H][C@@]1(C(=O)O)N2C(=O)[C@@H](NC(=O)[C@H](N)c3ccc(O)cc3)[C@H]2SC1(C)C`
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
- **metal** `c027` (labelled): metal None != expected ('Lu', None)  
  submitted: `c1(C[C@H](C(=O)N[C@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@H](NC(N[C@H](C(=O)O)CCC(=O)O)=O)C(=O)O)C(=O)O)NC([C@H](NC(=O)CC[C@@H](N2CCN(CCN(CC([O-])=O)CCN(CC2)CC(=O)[O-])CC(=O)[O-])C(=O)O)Cc2cc(I)c(O)cc2)=O)ccccc1.[Lu+3]`
- **metal** `c042` (labelled): metal None != expected ('Lu', None)  
  submitted: `O=C(N1CCN(CCCN(C)c2ccc3nccc(c3c2)C(=O)NCC(N2[C@@H](CC(C2)(F)F)C#N)=O)CC1)CN1CCN(CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC1)CC([O-])=O.[Lu+3]`
- **metal** `c047` (labelled): metal None != expected ('Lu', 177)  
  submitted: `n1ccc(C(=O)NCC(=O)N2[C@@H](CC(Cl)(C2)F)C#N)c2c1ccc(OCCCN1CCN(CC1)C(=O)CN1CCN(CC([O-])=O)CCN(CC(=O)[O-])CCN(CC1)CC(=O)[O-])c2.[177Lu+3]`
- **metal** `c051` (labelled-duplicate): metal None != expected ('Lu', 177)  
  submitted: `c1cc2nccc(c2cc1OCCCN1CCN(C(=O)CN2CCN(CCN(CC([O-])=O)CCN(CC(=O)[O-])CC2)CC([O-])=O)CC1)C(NCC(N1[C@H](C#N)CC(C1)(F)Cl)=O)=O.[177Lu+3]`
- **metal** `c057` (labelled): metal None != expected ('Ac', 225)  
  submitted: `C1N(CCN([C@H](CCC(N[C@H](Cc2cc(c(cc2)O)I)C(N[C@@H](C(=O)N[C@H](CCCCNC(=O)CCCCCCC(=O)NCCCC[C@H](NC(=O)N[C@@H](CCC(O)=O)C(O)=O)C(O)=O)C(O)=O)Cc2ccccc2)=O)=O)C(=O)O)CCN(CCN(CC([O-])=O)C1)CC([O-])=O)CC(=O)[O-].[225Ac+3]`
- **metal** `c058` (labelled): metal None != expected ('Ac', 225)  
  submitted: `c1ccccc1C[C@@H](NC(CN1CCN(CCN(CCN(CC1)CC([O-])=O)CC(=O)[O-])CC([O-])=O)=O)C(N[C@@H]1C(N[C@@H](Cc2ccc(O)cc2)C(=O)N[C@@H](C(N[C@@H](CCCCN)C(=O)N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC1)C(=O)N[C@H](C(=O)O)[C@@H](C)O)=O)Cc1c[nH]c2ccccc21)=O)=O.[225Ac+3]`
- **metal** `c067` (labelled-duplicate): metal None != expected ('Lu', 177)  
  submitted: `C(NCC(N1CC(C[C@H]1C#N)(F)Cl)=O)(c1ccnc2ccc(cc21)OCCCN1CCN(CC1)C(CN1CCN(CC(=O)[O-])CCN(CC([O-])=O)CCN(CC(=O)[O-])CC1)=O)=O.[177Lu+3]`
- **metal** `c068` (labelled): metal None != expected ('Lu', 177)  
  submitted: `[O-]C(CN1CCN(CC([O-])=O)CCN(CC(N[C@H](Cc2ccccc2)C(=O)N[C@@H]2CSSC[C@H](NC([C@@H](NC([C@H](CCCCN)NC([C@@H](Cc3c[nH]c4ccccc43)NC(=O)[C@@H](NC2=O)Cc2ccc(O)cc2)=O)=O)[C@H](O)C)=O)C(=O)N[C@H](CO)[C@H](O)C)=O)CCN(CC1)CC(=O)[O-])=O.[177Lu+3]`
- **metal** `c070` (labelled): metal None != expected ('Lu', None)  
  submitted: `c1c2c(c[nH]c2ccc1)C[C@@H]1C(N[C@@H](CCCCN)C(N[C@@H]([C@H](O)C)C(N[C@@H](CSSC[C@@H](C(N[C@H](C(N1)=O)Cc1ccc(cc1)O)=O)NC(=O)[C@H](NC(=O)CN1CCN(CCN(CCN(CC1)CC([O-])=O)CC(=O)[O-])CC(=O)[O-])Cc1ccccc1)C(=O)N[C@@H]([C@H](O)C)C(=O)O)=O)=O)=O.[Lu+3]`
- **metal** `c071` (labelled): metal None != expected ('Ac', 225)  
  submitted: `c1cccc2c(c[nH]c21)C[C@@H]1C(=O)N[C@@H](CCCCN)C(N[C@@H]([C@@H](C)O)C(=O)N[C@@H](CSSC[C@H](C(=O)N[C@@H](Cc2ccc(O)cc2)C(=O)N1)NC([C@H](NC(CN1CCN(CCN(CC([O-])=O)CCN(CC([O-])=O)CC1)CC([O-])=O)=O)Cc1ccccc1)=O)C(N[C@H](CO)[C@H](O)C)=O)=O.[225Ac+3]`
- **metal** `c074` (labelled): metal None != expected ('Lu', None)  
  submitted: `[O-]C(CN1CCN(CCN(CCN(CC1)CC(=O)O)CC([O-])=O)CC(=O)[O-])=O.[Lu+3]`
- **metal** `c082` (labelled): metal None != expected ('Lu', None)  
  submitted: `[C@@H]1(NC([C@@H](NC([C@@H](CSSC[C@H](NC(=O)[C@H]([C@H](O)C)NC(=O)[C@@H](NC1=O)CCCCN)C(=O)N[C@H](Cc1ccc(cc1)O)C(N)=O)NC([C@H](Cc1ccc(cc1)Cl)NC(=O)CN1CCN(CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC1)CC(=O)[O-])=O)=O)Cc1ccc(NC(=O)[C@@H]2CC(NC(=O)N2)=O)cc1)=O)Cc1ccc(NC(N)=O)cc1.[Lu+3]`
- **parent** `c010` (isotope): parent [2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12 != oracle parent CC(=O)CC(c1ccccc1)c1c(O)c2ccccc2oc1=O  
  submitted: `[2H]c1cccc2c(O)c(C(CC(C)=O)c3ccccc3)c(=O)oc12`
- **parent** `c015` (salt): parent CC/C(=C(\c1ccccc1)c1ccc(OCCN(C)C)cc1)c1ccccc1.Cl != oracle parent CC/C(=C(\c1ccccc1)c1ccc(OCCN(C)C)cc1)c1ccccc1  
  submitted: `Cl.c1(/C(=C(\c2ccc(cc2)OCCN(C)C)c2ccccc2)CC)ccccc1`
- **parent** `c017` (stereo): parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc != oracle parent C[C@@H](O)[C@@H]1NC(=O)[C@H](CCCCN)NC(=O)[C@@H](Cc2c[nH]c3ccccc23)NC(=O)[C@H](Cc  
  submitted: `C(CCCN)[C@@H]1NC(=O)[C@@H](Cc2c3c([nH]c2)cccc3)NC(=O)[C@H](Cc2ccc(cc2)O)NC(=O)[C@@H](CSSC[C@H](NC([C@H]([C@H](O)C)NC1=O)=O)C(N[C@@H]([C@H](O)C)CO)=O)NC([C@H](NC(=O)CN1CCN(CCN(CCN(CC(O)=O)CC1)CC(O)=O)CC(=O)O)Cc1ccccc1)=O.Cl`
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
- **parent** `c032` (salt): parent CC(=O)O.CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1 != oracle parent CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1  
  submitted: `c1cccc(CCC(NCC(O)c2cc(C(N)=O)c(O)cc2)C)c1.CC(=O)O`
- **parent** `c035` (salt-duplicate): parent CC(=O)O.CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1 != oracle parent CC(CCc1ccccc1)NCC(O)c1ccc(O)c(C(N)=O)c1  
  submitted: `CC(=O)O.c1cccc(c1)CCC(C)NCC(O)c1ccc(O)c(c1)C(=O)N`
- **parent** `c036` (salt): parent NC[C@H](O)c1ccc(O)c(O)c1.O=CO != oracle parent NC[C@H](O)c1ccc(O)c(O)c1  
  submitted: `OC=O.c1c(O)c(ccc1[C@H](CN)O)O`
- **parent** `c038` (salt): parent Cc1nc(Nc2ncc(C(=O)Nc3c(C)cccc3Cl)s2)cc(N2CCN(CCO)CC2)n1.Cl != oracle parent Cc1nc(Nc2ncc(C(=O)Nc3c(C)cccc3Cl)s2)cc(N2CCN(CCO)CC2)n1  
  submitted: `O=C(c1sc(Nc2nc(C)nc(N3CCN(CCO)CC3)c2)nc1)Nc1c(cccc1C)Cl.Cl`
- **rejection** `c003` (invalid): expected a rejection (UNSUPPORTED_METAL) but the structure was accepted  
  submitted: `CC(C)(C)C#C/C=C/CN(C)CC1=CC=CC2=CC=CC=C21.[Cu+2]`
- **rejection** `c018` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `C1COCCOCCN(CCOCCOCCN1CC2=NC(=CC=C2)C(=O)O)CC3=NC(=CC=C3)C(=O)O.CCO`
- **rejection** `c023` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `CNCCC(C1=CC=CC=C1)OC2=CC=C(C=C2)C(F)(F)F.CCO`
- **rejection** `c034` (invalid): expected a rejection (UNKNOWN_FRAGMENT) but the structure was accepted  
  submitted: `C[C@H]([C@H]1C(=O)N[C@@H](CSSC[C@@H](C(=O)N[C@H](C(=O)N[C@@H](C(=O)N[C@H](C(=O)N1)CCCCN)CC2=CNC3=CC=CC=C32)CC4=CC=CC5=CC=CC=C54)NC(=O)[C@@H](CC6=CC=CC=C6)NC(=O)CN7CCN(CCN(CCN(CC7)CC(=O)O)CC(=O)O)CC(=O)O)C(=O)N[C@H](CO)[C@@H](C)O)O.OS(=O)(=O)C`
- **rejection** `c133` (invalid): expected a rejection (UNSUPPORTED_METAL) but the structure was accepted  
  submitted: `COC1=C(C=C2C(=C1)CC(C2=O)CC3CCN(CC3)CC4=CC=CC=C4)OC.[Y+3]`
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

Failures by aspect: counterions 85, form_type 155, isotopes 25, metal 45, parent 166, rejection 11.
