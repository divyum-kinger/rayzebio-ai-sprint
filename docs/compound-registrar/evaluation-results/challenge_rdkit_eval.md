# Challenge set: engine-level (`rdkit-2025.09.2`, split: eval)

301 items. Basis matters: independent = true by construction or from the brief; consistency = follows our own decisions (not independent); limitation = documented limit (expectation is the chemistry ideal).

| Basis | Items | Passed |
|---|---|---|
| consistency | 15 | 15/15 = 1.000 [0.796, 1.000] |
| independent | 280 | 280/280 = 1.000 [0.986, 1.000] |
| limitation | 6 | 1/6 = 0.167 [0.030, 0.564] |

| Basis | Family | Items | Passed |
|---|---|---|---|
| consistency | isotope_parent | 7 | 7 |
| consistency | isotope_position | 4 | 4 |
| consistency | isotope_with_salt | 1 | 1 |
| consistency | zwitterion | 3 | 3 |
| independent | approved_salt | 18 | 18 |
| independent | cis_trans_ring | 2 | 2 |
| independent | explicit_h | 15 | 15 |
| independent | ionic_salt | 3 | 3 |
| independent | kekule | 30 | 30 |
| independent | meso | 2 | 2 |
| independent | redraw | 91 | 91 |
| independent | stereo_double_bond | 6 | 6 |
| independent | stereo_enantiomer | 30 | 30 |
| independent | stereo_one_centre | 29 | 29 |
| independent | stereo_partly_specified | 31 | 31 |
| independent | unapproved_fragment | 23 | 23 |
| limitation | limit_covalent_metal | 1 | 0 |
| limitation | limit_isotope_stereo | 1 | 0 |
| limitation | limit_resonance | 2 | 1 |
| limitation | limit_tautomer | 2 | 0 |

## Unexpected failures (independent expectations): 0


## Consistency failures (our own decisions): 0


## Known limitations observed (documented, not counted as failures): 5

- `x385` (limit_tautomer): parents differ: Oc1ccccn1 vs O=c1cccc[nH]1  
  2-hydroxypyridine and 2-pyridone are tautomers of one compound; tautomers are not normalised (DECISIONS.md).  
  submitted: `Oc1ccccn1`  
  reference: `O=c1cccc[nH]1`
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
- `x401` (limit_resonance): parents differ: C[S+](C)[O-] vs CS(C)=O  
  Charge-separated and double-bond sulfoxide drawings are one compound; the Uncharger does not convert one into the other.  
  submitted: `C[S+](C)[O-]`  
  reference: `CS(C)=O`

