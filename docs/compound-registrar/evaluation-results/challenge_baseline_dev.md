# Challenge set: engine-level (`baseline-naive-canonical-smiles`, split: dev)

101 items. Basis matters: independent = true by construction or from the brief; consistency = follows our own decisions (not independent); limitation = documented limit (expectation is the chemistry ideal).

| Basis | Items | Passed |
|---|---|---|
| consistency | 4 | 1/4 = 0.250 [0.046, 0.699] |
| independent | 93 | 78/93 = 0.839 [0.751, 0.900] |
| limitation | 4 | 0/4 = 0.000 [0.000, 0.490] |

| Basis | Family | Items | Passed |
|---|---|---|---|
| consistency | isotope_parent | 2 | 0 |
| consistency | isotope_position | 1 | 1 |
| consistency | isotope_with_metal | 1 | 0 |
| independent | approved_salt | 6 | 0 |
| independent | explicit_h | 5 | 5 |
| independent | ionic_salt | 2 | 0 |
| independent | kekule | 10 | 10 |
| independent | meso | 2 | 2 |
| independent | redraw | 29 | 29 |
| independent | stereo_double_bond | 2 | 2 |
| independent | stereo_enantiomer | 10 | 10 |
| independent | stereo_one_centre | 11 | 11 |
| independent | stereo_partly_specified | 9 | 9 |
| independent | unapproved_fragment | 7 | 0 |
| limitation | limit_resonance | 1 | 0 |
| limitation | limit_tautomer | 3 | 0 |

## Unexpected failures (independent expectations): 15

- `x319` (approved_salt): parent differs from the reference; counterions {} != {'ACETATE': 1}; form type BASE != SALT  
  Parent plus one approved counterion (ACETATE); brief rule 15.  
  submitted: `CC(=O)O.CN(C)CCCC1(C2=C(CO1)C=C(C=C2)C#N)C3=CC=C(C=C3)F`  
  reference: `CN(C)CCCC1(C2=C(CO1)C=C(C=C2)C#N)C3=CC=C(C=C3)F`
- `x325` (approved_salt): parent differs from the reference; counterions {} != {'ACETATE': 1}; form type BASE != SALT  
  Parent plus one approved counterion (ACETATE); brief rule 15.  
  submitted: `CC(=O)O.CCC(=O)N(C1CCN(CC1)CCC2=CC=CC=C2)C3=CC=CC=C3`  
  reference: `CCC(=O)N(C1CCN(CC1)CCC2=CC=CC=C2)C3=CC=CC=C3`
- `x327` (approved_salt): parent differs from the reference; counterions {} != {'CHLORIDE': 1}; form type BASE != SALT  
  Parent plus one approved counterion (CHLORIDE); brief rule 15.  
  submitted: `C1=CC=C(C=C1)CCCCOCCCCCCNCC(C2=CC(=C(C=C2)O)CO)O.Cl`  
  reference: `C1=CC=C(C=C1)CCCCOCCCCCCNCC(C2=CC(=C(C=C2)O)CO)O`
- `x331` (approved_salt): parent differs from the reference; counterions {} != {'TFA': 1}; form type BASE != SALT  
  Parent plus one approved counterion (TFA); brief rule 15.  
  submitted: `C1C(CC1(C(=O)O)N)F.OC(=O)C(F)(F)F`  
  reference: `C1C(CC1(C(=O)O)N)F`
- `x333` (approved_salt): parent differs from the reference; counterions {} != {'TFA': 1}; form type BASE != SALT  
  Parent plus one approved counterion (TFA); brief rule 15.  
  submitted: `OC(=O)C(F)(F)F.CN1C(=NC(=O)C(=O)N1)SCC2=C(N3[C@@H]([C@@H](C3=O)NC(=O)/C(=N\OC)/C4=CSC(=N4)N)SC2)C(=O)O`  
  reference: `CN1C(=NC(=O)C(=O)N1)SCC2=C(N3[C@@H]([C@@H](C3=O)NC(=O)/C(=N\OC)/C4=CSC(=N4)N)SC2)C(=O)O`
- `x338` (approved_salt): parent differs from the reference; counterions {} != {'ACETATE': 1}; form type BASE != SALT  
  Parent plus one approved counterion (ACETATE); brief rule 15.  
  submitted: `CC(=O)O.CC(=O)OC1=CC=CC=C1C(=O)O`  
  reference: `CC(=O)OC1=CC=CC=C1C(=O)O`
- `x344` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  ethanol is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `COC1=CC2=C(C=CN=C2C=C1)[C@@H]([C@H]3C[C@@H]4CCN3C[C@@H]4C=C)O.CCO`
- `x346` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  DMSO is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `C1=CC(=C(C=C1C[C@@H](C(=O)O)N)O)O.CS(C)=O`
- `x350` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  DMSO is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `C1=CC(=C(C=C1CCN)O)O.CS(C)=O`
- `x352` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  ethanol is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `C[C@]12CCC(=O)C=C1CC[C@@H]3[C@@H]2[C@H](C[C@]4([C@H]3CC[C@@]4(C(=O)CO)O)C)O.CCO`
- `x359` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  ethanol is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `CC(=O)CC(C1=CC=CC=C1)C2=C(C3=CC=CC=C3OC2=O)O.CCO`
- `x365` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  tosylate is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `C(CN(CC(=O)O)CC(=O)O)N(CCN(CC(=O)O)CC(=O)O)CC(=O)O.Cc1ccc(S(=O)(=O)O)cc1`
- `x390` (ionic_salt): parent differs from the reference; counterions {} != {'CHLORIDE': 1}; form type BASE != SALT  
  methylamine hydrochloride drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `C[NH3+].[Cl-]`  
  reference: `CN`
- `x392` (ionic_salt): parent differs from the reference; counterions {} != {'TFA': 1}; form type BASE != SALT  
  ethylamine TFA drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `CC[NH3+].[O-]C(=O)C(F)(F)F`  
  reference: `CCN`

## Consistency failures (our own decisions): 3

- `x371` (isotope_parent): parents differ: CC(=O)Nc1ccc(O)c[13cH]1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (ring_ortho_a) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `CC(=O)Nc1[13cH]cc(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x373` (isotope_parent): parents differ: CC(=O)Nc1ccc(O)[13cH]c1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (ring_meta_a) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `CC(=O)Nc1c[13cH]c(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x384` (isotope_with_metal): parent differs from the reference; metal None != ('Lu', 177); isotopes {} != {('C', 13): 1}; form type BASE != LABELLED  
  Isotope label plus radiometal on one structure is LABELLED.  
  submitted: `[13CH3]C(=O)Nc1ccc(O)cc1.[177Lu+3]`  
  reference: `CC(=O)Nc1ccc(O)cc1`

## Known limitations observed (documented, not counted as failures): 4

- `x386` (limit_tautomer): parents differ: C=C(C)O vs CC(C)=O  
  Enol and keto forms of acetone are tautomers; not normalised.  
  submitted: `OC(C)=C`  
  reference: `CC(C)=O`
- `x399` (limit_tautomer): parents differ: CC(=N)O vs CC(N)=O  
  Imidic acid and amide tautomers; not normalised.  
  submitted: `CC(O)=N`  
  reference: `CC(N)=O`
- `x400` (limit_tautomer): parents differ: Nc1nc(O)c2nc[nH]c2n1 vs Nc1nc2[nH]cnc2c(=O)[nH]1  
  Guanine enol and keto tautomers; not normalised.  
  submitted: `Nc1nc2[nH]cnc2c(O)n1`  
  reference: `Nc1nc2[nH]cnc2c(=O)[nH]1`
- `x402` (limit_resonance): parents differ: C[P+](C)(C)[O-] vs CP(C)(C)=O  
  Phosphine oxide: charge-separated and double-bond drawings.  
  submitted: `C[P+](C)(C)[O-]`  
  reference: `CP(C)(C)=O`

