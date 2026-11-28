# Challenge set: engine-level (`baseline-naive-canonical-smiles`, split: all)

402 items. Basis matters: independent = true by construction or from the brief; consistency = follows our own decisions (not independent); limitation = documented limit (expectation is the chemistry ideal).

| Basis | Items | Passed |
|---|---|---|
| consistency | 19 | 2/19 = 0.105 [0.029, 0.314] |
| independent | 373 | 314/373 = 0.842 [0.801, 0.875] |
| limitation | 10 | 2/10 = 0.200 [0.057, 0.510] |

| Basis | Family | Items | Passed |
|---|---|---|---|
| consistency | isotope_parent | 9 | 0 |
| consistency | isotope_position | 5 | 2 |
| consistency | isotope_with_metal | 1 | 0 |
| consistency | isotope_with_salt | 1 | 0 |
| consistency | zwitterion | 3 | 0 |
| independent | approved_salt | 24 | 0 |
| independent | cis_trans_ring | 2 | 2 |
| independent | explicit_h | 20 | 20 |
| independent | ionic_salt | 5 | 0 |
| independent | kekule | 40 | 40 |
| independent | meso | 4 | 4 |
| independent | redraw | 120 | 120 |
| independent | stereo_double_bond | 8 | 8 |
| independent | stereo_enantiomer | 40 | 40 |
| independent | stereo_one_centre | 40 | 40 |
| independent | stereo_partly_specified | 40 | 40 |
| independent | unapproved_fragment | 30 | 0 |
| limitation | limit_covalent_metal | 1 | 0 |
| limitation | limit_isotope_stereo | 1 | 1 |
| limitation | limit_resonance | 3 | 1 |
| limitation | limit_tautomer | 5 | 0 |

## Unexpected failures (independent expectations): 59

- `x315` (approved_salt): parent differs from the reference; counterions {} != {'TFA': 1}; form type BASE != SALT  
  Parent plus one approved counterion (TFA); brief rule 15.  
  submitted: `OC(=O)C(F)(F)F.C1=CC(=CC(=C1)I)CN=C(N)N`  
  reference: `C1=CC(=CC(=C1)I)CN=C(N)N`
- `x316` (approved_salt): parent differs from the reference; counterions {} != {'CHLORIDE': 1}; form type BASE != SALT  
  Parent plus one approved counterion (CHLORIDE); brief rule 15.  
  submitted: `Cl.C[C@@H]1C[C@H]2[C@@H]3CCC4=CC(=O)C=C[C@@]4([C@]3([C@H](C[C@@]2([C@]1(C(=O)CO)O)C)O)F)C`  
  reference: `C[C@@H]1C[C@H]2[C@@H]3CCC4=CC(=O)C=C[C@@]4([C@]3([C@H](C[C@@]2([C@]1(C(=O)CO)O)C)O)F)C`
- `x317` (approved_salt): parent differs from the reference; counterions {} != {'TFA': 1}; form type BASE != SALT  
  Parent plus one approved counterion (TFA); brief rule 15.  
  submitted: `C[C@]12CC[C@H]3[C@H]([C@@H]1CC[C@@H]2O)CCC4=CC(=O)CC[C@]34C.OC(=O)C(F)(F)F`  
  reference: `C[C@]12CC[C@H]3[C@H]([C@@H]1CC[C@@H]2O)CCC4=CC(=O)CC[C@]34C`
- `x318` (approved_salt): parent differs from the reference; counterions {} != {'TFA': 1}; form type BASE != SALT  
  Parent plus one approved counterion (TFA); brief rule 15.  
  submitted: `C1C[C@H](N(C1)C(=O)[C@H](CCCCN)N[C@@H](CCC2=CC=CC=C2)C(=O)O)C(=O)O.OC(=O)C(F)(F)F`  
  reference: `C1C[C@H](N(C1)C(=O)[C@H](CCCCN)N[C@@H](CCC2=CC=CC=C2)C(=O)O)C(=O)O`
- `x319` (approved_salt): parent differs from the reference; counterions {} != {'ACETATE': 1}; form type BASE != SALT  
  Parent plus one approved counterion (ACETATE); brief rule 15.  
  submitted: `CC(=O)O.CN(C)CCCC1(C2=C(CO1)C=C(C=C2)C#N)C3=CC=C(C=C3)F`  
  reference: `CN(C)CCCC1(C2=C(CO1)C=C(C=C2)C#N)C3=CC=C(C=C3)F`
- `x320` (approved_salt): parent differs from the reference; counterions {} != {'CHLORIDE': 1}; form type BASE != SALT  
  Parent plus one approved counterion (CHLORIDE); brief rule 15.  
  submitted: `COC1=C(C=C2C(=C1)CC(C2=O)CC3CCN(CC3)CC4=CC=CC=C4)OC.Cl`  
  reference: `COC1=C(C=C2C(=C1)CC(C2=O)CC3CCN(CC3)CC4=CC=CC=C4)OC`
- `x339` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  tosylate is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `C1CC(CCC1CN)C(=O)O.Cc1ccc(S(=O)(=O)O)cc1`
- `x340` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  tosylate is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `CN1CCN(CC1)C2=NC3=C(C=CC(=C3)Cl)NC4=CC=CC=C42.Cc1ccc(S(=O)(=O)O)cc1`
- `x341` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  DMSO is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `C1=C(N=C(S1)N=C(N)N)CSCC/C(=N/S(=O)(=O)N)/N.CS(C)=O`
- `x342` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  mesylate is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `CC1=CN=C(C(=C1OC)C)CS(=O)C2=NC3=C(N2)C=C(C=C3)OC.CS(=O)(=O)O`
- `x343` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  mesylate is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `C1=CC(=CC=C1[C@@H]2[C@H](C(=O)N2C3=CC=C(C=C3)F)CC[C@@H](C4=CC=C(C=C4)F)O)O.CS(=O)(=O)O`
- `x344` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  ethanol is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `COC1=CC2=C(C=CN=C2C=C1)[C@@H]([C@H]3C[C@@H]4CCN3C[C@@H]4C=C)O.CCO`
- `x390` (ionic_salt): parent differs from the reference; counterions {} != {'CHLORIDE': 1}; form type BASE != SALT  
  methylamine hydrochloride drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `C[NH3+].[Cl-]`  
  reference: `CN`
- `x391` (ionic_salt): parent differs from the reference; counterions {} != {'ACETATE': 1}; form type BASE != SALT  
  ethylamine acetate drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `CC[NH3+].CC(=O)[O-]`  
  reference: `CCN`
- `x392` (ionic_salt): parent differs from the reference; counterions {} != {'TFA': 1}; form type BASE != SALT  
  ethylamine TFA drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `CC[NH3+].[O-]C(=O)C(F)(F)F`  
  reference: `CCN`
- `x393` (ionic_salt): parent differs from the reference; counterions {} != {'SODIUM': 1}; form type BASE != SALT  
  glycine sodium salt drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `NCC(=O)[O-].[Na+]`  
  reference: `NCC(=O)O`
- `x394` (ionic_salt): parent differs from the reference; counterions {} != {'FORMATE': 1}; form type BASE != SALT  
  ethylamine formate drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `CC[NH3+].[O-]C=O`  
  reference: `CCN`

## Consistency failures (our own decisions): 17

- `x369` (isotope_parent): parents differ: [13CH3]C(=O)Nc1ccc(O)cc1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (methyl) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `[13CH3]C(=O)Nc1ccc(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x370` (isotope_parent): parents differ: C[13C](=O)Nc1ccc(O)cc1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (carbonyl) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `C[13C](=O)Nc1ccc(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x371` (isotope_parent): parents differ: CC(=O)Nc1ccc(O)c[13cH]1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (ring_ortho_a) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `CC(=O)Nc1[13cH]cc(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x372` (isotope_parent): parents differ: CC(=O)Nc1ccc(O)c[13cH]1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (ring_ortho_b) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `CC(=O)Nc1ccc(O)c[13cH]1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x373` (isotope_parent): parents differ: CC(=O)Nc1ccc(O)[13cH]c1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (ring_meta_a) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `CC(=O)Nc1c[13cH]c(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x374` (isotope_parent): parents differ: CC(=O)N[13c]1ccc(O)cc1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (ring_para) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `CC(=O)N[13c]1ccc(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x379` (isotope_position): parents differ  
  Ortho versus meta is a different position (decision #9).  
  submitted: `CC(=O)Nc1c[13cH]c(O)cc1`  
  reference: `CC(=O)Nc1[13cH]cc(O)cc1`
- `x380` (isotope_position): parents differ  
  Methyl versus ring carbon is a different position (decision #9).  
  submitted: `[13CH3]C(=O)Nc1ccc(O)cc1`  
  reference: `CC(=O)N[13c]1ccc(O)cc1`
- `x382` (isotope_position): parents differ  
  KNOWN COLLISION of decision #9: one D on each of two equivalent methyls equals two D on one. Listed so the collision is visible.  
  submitted: `[2H]CN(C[2H])C(=O)C`  
  reference: `[2H]C([2H])N(C)C(=O)C`
- `x383` (isotope_with_salt): parent differs from the reference; counterions {} != {'CHLORIDE': 1}; isotopes {} != {('C', 13): 1}; form type BASE != LABELLED  
  Labelled salt is LABELLED with counterions allowed (radiometal doc, open item 7).  
  submitted: `[13CH3]C(=O)Nc1ccc(O)cc1.Cl`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x384` (isotope_with_metal): parent differs from the reference; metal None != ('Lu', 177); isotopes {} != {('C', 13): 1}; form type BASE != LABELLED  
  Isotope label plus radiometal on one structure is LABELLED.  
  submitted: `[13CH3]C(=O)Nc1ccc(O)cc1.[177Lu+3]`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x395` (zwitterion): parents differ: [NH3+]CC(=O)[O-] vs NCC(=O)O  
  glycine: zwitterion and neutral drawing are one parent (Uncharger; DECISIONS.md still lists zwitterion handling as an open question).  
  submitted: `[NH3+]CC(=O)[O-]`  
  reference: `NCC(=O)O`
- `x396` (zwitterion): parents differ: C[C@H]([NH3+])C(=O)[O-] vs C[C@H](N)C(=O)O  
  alanine: zwitterion and neutral drawing are one parent (Uncharger; DECISIONS.md still lists zwitterion handling as an open question).  
  submitted: `C[C@H]([NH3+])C(=O)[O-]`  
  reference: `C[C@H](N)C(=O)O`
- `x397` (zwitterion): parents differ: [NH3+]CCC(=O)[O-] vs NCCC(=O)O  
  betaine-free amino acid: zwitterion and neutral drawing are one parent (Uncharger; DECISIONS.md still lists zwitterion handling as an open question).  
  submitted: `[NH3+]CCC(=O)[O-]`  
  reference: `NCCC(=O)O`

## Known limitations observed (documented, not counted as failures): 8

- `x385` (limit_tautomer): parents differ: Oc1ccccn1 vs O=c1cccc[nH]1  
  2-hydroxypyridine and 2-pyridone are tautomers of one compound; tautomers are not normalised (DECISIONS.md).  
  submitted: `Oc1ccccn1`  
  reference: `O=c1cccc[nH]1`
- `x386` (limit_tautomer): parents differ: C=C(C)O vs CC(C)=O  
  Enol and keto forms of acetone are tautomers; not normalised.  
  submitted: `OC(C)=C`  
  reference: `CC(C)=O`
- `x388` (limit_covalent_metal): parent differs from the reference; metal None != ('Lu', None); form type BASE != LABELLED  
  A covalently drawn Lu is rejected, not modelled (coordination is out of scope); ideally it would be read as a Lu complex.  
  submitted: `CC(=O)O[Lu]`  
  reference: `CC(=O)O`
- `x398` (limit_tautomer): parents differ: Oc1ccncc1 vs O=c1cc[nH]cc1  
  4-hydroxypyridine and 4-pyridone are tautomers; not normalised.  
  submitted: `Oc1ccncc1`  
  reference: `O=c1cc[nH]cc1`
- `x399` (limit_tautomer): parents differ: CC(=N)O vs CC(N)=O  
  Imidic acid and amide tautomers; not normalised.  
  submitted: `CC(O)=N`  
  reference: `CC(N)=O`
- `x400` (limit_tautomer): parents differ: Nc1nc(O)c2nc[nH]c2n1 vs Nc1nc2[nH]cnc2c(=O)[nH]1  
  Guanine enol and keto tautomers; not normalised.  
  submitted: `Nc1nc2[nH]cnc2c(O)n1`  
  reference: `Nc1nc2[nH]cnc2c(=O)[nH]1`
- `x401` (limit_resonance): parents differ: C[S+](C)[O-] vs CS(C)=O  
  Charge-separated and double-bond sulfoxide drawings are one compound; the Uncharger does not convert one into the other.  
  submitted: `C[S+](C)[O-]`  
  reference: `CS(C)=O`
- `x402` (limit_resonance): parents differ: C[P+](C)(C)[O-] vs CP(C)(C)=O  
  Phosphine oxide: charge-separated and double-bond drawings.  
  submitted: `C[P+](C)(C)[O-]`  
  reference: `CP(C)(C)=O`

