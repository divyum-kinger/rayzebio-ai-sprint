# Challenge set: engine-level (`baseline-naive-canonical-smiles`, split: eval)

301 items. Basis matters: independent = true by construction or from the brief; consistency = follows our own decisions (not independent); limitation = documented limit (expectation is the chemistry ideal).

| Basis | Items | Passed |
|---|---|---|
| consistency | 15 | 1/15 = 0.067 [0.012, 0.298] |
| independent | 280 | 236/280 = 0.843 [0.796, 0.881] |
| limitation | 6 | 2/6 = 0.333 [0.097, 0.700] |

| Basis | Family | Items | Passed |
|---|---|---|---|
| consistency | isotope_parent | 7 | 0 |
| consistency | isotope_position | 4 | 1 |
| consistency | isotope_with_salt | 1 | 0 |
| consistency | zwitterion | 3 | 0 |
| independent | approved_salt | 18 | 0 |
| independent | cis_trans_ring | 2 | 2 |
| independent | explicit_h | 15 | 15 |
| independent | ionic_salt | 3 | 0 |
| independent | kekule | 30 | 30 |
| independent | meso | 2 | 2 |
| independent | redraw | 91 | 91 |
| independent | stereo_double_bond | 6 | 6 |
| independent | stereo_enantiomer | 30 | 30 |
| independent | stereo_one_centre | 29 | 29 |
| independent | stereo_partly_specified | 31 | 31 |
| independent | unapproved_fragment | 23 | 0 |
| limitation | limit_covalent_metal | 1 | 0 |
| limitation | limit_isotope_stereo | 1 | 1 |
| limitation | limit_resonance | 2 | 1 |
| limitation | limit_tautomer | 2 | 0 |

## Unexpected failures (independent expectations): 44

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
- `x320` (approved_salt): parent differs from the reference; counterions {} != {'CHLORIDE': 1}; form type BASE != SALT  
  Parent plus one approved counterion (CHLORIDE); brief rule 15.  
  submitted: `COC1=C(C=C2C(=C1)CC(C2=O)CC3CCN(CC3)CC4=CC=CC=C4)OC.Cl`  
  reference: `COC1=C(C=C2C(=C1)CC(C2=O)CC3CCN(CC3)CC4=CC=CC=C4)OC`
- `x321` (approved_salt): parent differs from the reference; counterions {} != {'ACETATE': 1}; form type BASE != SALT  
  Parent plus one approved counterion (ACETATE); brief rule 15.  
  submitted: `C1CC1C#C[C@]2(C3=C(C=CC(=C3)Cl)NC(=O)O2)C(F)(F)F.CC(=O)O`  
  reference: `C1CC1C#C[C@]2(C3=C(C=CC(=C3)Cl)NC(=O)O2)C(F)(F)F`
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
- `x345` (unapproved_fragment): accepted, expected a rejection (UNKNOWN_FRAGMENT)  
  ethanol is not an approved counterion (brief rule 15), so it must not be dropped silently.  
  submitted: `COC(=O)C(C1CCCCN1)C2=CC=CC=C2.CCO`
- `x391` (ionic_salt): parent differs from the reference; counterions {} != {'ACETATE': 1}; form type BASE != SALT  
  ethylamine acetate drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `CC[NH3+].CC(=O)[O-]`  
  reference: `CCN`
- `x393` (ionic_salt): parent differs from the reference; counterions {} != {'SODIUM': 1}; form type BASE != SALT  
  glycine sodium salt drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `NCC(=O)[O-].[Na+]`  
  reference: `NCC(=O)O`
- `x394` (ionic_salt): parent differs from the reference; counterions {} != {'FORMATE': 1}; form type BASE != SALT  
  ethylamine formate drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).  
  submitted: `CC[NH3+].[O-]C=O`  
  reference: `CCN`

## Consistency failures (our own decisions): 14

- `x369` (isotope_parent): parents differ: [13CH3]C(=O)Nc1ccc(O)cc1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (methyl) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `[13CH3]C(=O)Nc1ccc(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x370` (isotope_parent): parents differ: C[13C](=O)Nc1ccc(O)cc1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (carbonyl) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `C[13C](=O)Nc1ccc(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x372` (isotope_parent): parents differ: CC(=O)Nc1ccc(O)c[13cH]1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (ring_ortho_b) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `CC(=O)Nc1ccc(O)c[13cH]1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x374` (isotope_parent): parents differ: CC(=O)N[13c]1ccc(O)cc1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (ring_para) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `CC(=O)N[13c]1ccc(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x375` (isotope_parent): parents differ: CC(=O)[15NH]c1ccc(O)cc1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (amide_n15) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `CC(=O)[15NH]c1ccc(O)cc1`  
  reference: `CC(=O)Nc1ccc(O)cc1`
- `x376` (isotope_parent): parents differ: [2H]C([2H])([2H])C(=O)Nc1ccc(O)cc1 vs CC(=O)Nc1ccc(O)cc1  
  Labelled drawing (d3) has the unlabelled parent (radiometal-representation rule 2).  
  submitted: `[2H]C([2H])([2H])C(=O)Nc1ccc(O)cc1`  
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

## Known limitations observed (documented, not counted as failures): 4

- `x385` (limit_tautomer): parents differ: Oc1ccccn1 vs O=c1cccc[nH]1  
  2-hydroxypyridine and 2-pyridone are tautomers of one compound; tautomers are not normalised (DECISIONS.md).  
  submitted: `Oc1ccccn1`  
  reference: `O=c1cccc[nH]1`
- `x388` (limit_covalent_metal): parent differs from the reference; metal None != ('Lu', None); form type BASE != LABELLED  
  A covalently drawn Lu is rejected, not modelled (coordination is out of scope); ideally it would be read as a Lu complex.  
  submitted: `CC(=O)O[Lu]`  
  reference: `CC(=O)O`
- `x398` (limit_tautomer): parents differ: Oc1ccncc1 vs O=c1cc[nH]cc1  
  4-hydroxypyridine and 4-pyridone are tautomers; not normalised.  
  submitted: `Oc1ccncc1`  
  reference: `O=c1cc[nH]cc1`
- `x401` (limit_resonance): parents differ: C[S+](C)[O-] vs CS(C)=O  
  Charge-separated and double-bond sulfoxide drawings are one compound; the Uncharger does not convert one into the other.  
  submitted: `C[S+](C)[O-]`  
  reference: `CS(C)=O`

