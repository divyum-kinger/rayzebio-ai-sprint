# Challenge set: engine-level (`rdkit-2025.09.2`, split: all)

402 items. Basis matters: independent = true by construction or from the brief; consistency = follows our own decisions (not independent); limitation = documented limit (expectation is the chemistry ideal).

| Basis | Items | Passed |
|---|---|---|
| consistency | 19 | 19/19 = 1.000 [0.832, 1.000] |
| independent | 373 | 373/373 = 1.000 [0.990, 1.000] |
| limitation | 10 | 1/10 = 0.100 [0.018, 0.404] |

| Basis | Family | Items | Passed |
|---|---|---|---|
| consistency | isotope_parent | 9 | 9 |
| consistency | isotope_position | 5 | 5 |
| consistency | isotope_with_metal | 1 | 1 |
| consistency | isotope_with_salt | 1 | 1 |
| consistency | zwitterion | 3 | 3 |
| independent | approved_salt | 24 | 24 |
| independent | cis_trans_ring | 2 | 2 |
| independent | explicit_h | 20 | 20 |
| independent | ionic_salt | 5 | 5 |
| independent | kekule | 40 | 40 |
| independent | meso | 4 | 4 |
| independent | redraw | 120 | 120 |
| independent | stereo_double_bond | 8 | 8 |
| independent | stereo_enantiomer | 40 | 40 |
| independent | stereo_one_centre | 40 | 40 |
| independent | stereo_partly_specified | 40 | 40 |
| independent | unapproved_fragment | 30 | 30 |
| limitation | limit_covalent_metal | 1 | 0 |
| limitation | limit_isotope_stereo | 1 | 0 |
| limitation | limit_resonance | 3 | 1 |
| limitation | limit_tautomer | 5 | 0 |

## Unexpected failures (independent expectations): 0


## Consistency failures (our own decisions): 0


## Known limitations observed (documented, not counted as failures): 9

- `x385` (limit_tautomer): parents differ: Oc1ccccn1 vs O=c1cccc[nH]1  
  2-hydroxypyridine and 2-pyridone are tautomers of one compound; tautomers are not normalised (DECISIONS.md).  
  submitted: `Oc1ccccn1`  
  reference: `O=c1cccc[nH]1`
- `x386` (limit_tautomer): parents differ: C=C(C)O vs CC(C)=O  
  Enol and keto forms of acetone are tautomers; not normalised.  
  submitted: `OC(C)=C`  
  reference: `CC(C)=O`
- `x387` (limit_isotope_stereo): parents are identical (merged)  
  The two CHD(F)Cl enantiomers differ only by isotope; the parent drops isotopes and their stereo (decision #9 limit).  
  submitted: `[2H][C@H](F)Cl`  
  reference: `[2H][C@@H](F)Cl`
- `x388` (limit_covalent_metal): rejected (INVALID_STRUCTURE): Lu is bonded to other atoms in this fragment; coordination is not modelled, so a metal must be written as a se  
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

