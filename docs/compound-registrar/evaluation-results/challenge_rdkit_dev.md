# Challenge set: engine-level (`rdkit-2025.09.2`, split: dev)

101 items. Basis matters: independent = true by construction or from the brief; consistency = follows our own decisions (not independent); limitation = documented limit (expectation is the chemistry ideal).

| Basis | Items | Passed |
|---|---|---|
| consistency | 4 | 4/4 = 1.000 [0.510, 1.000] |
| independent | 93 | 93/93 = 1.000 [0.960, 1.000] |
| limitation | 4 | 0/4 = 0.000 [0.000, 0.490] |

| Basis | Family | Items | Passed |
|---|---|---|---|
| consistency | isotope_parent | 2 | 2 |
| consistency | isotope_position | 1 | 1 |
| consistency | isotope_with_metal | 1 | 1 |
| independent | approved_salt | 6 | 6 |
| independent | explicit_h | 5 | 5 |
| independent | ionic_salt | 2 | 2 |
| independent | kekule | 10 | 10 |
| independent | meso | 2 | 2 |
| independent | redraw | 29 | 29 |
| independent | stereo_double_bond | 2 | 2 |
| independent | stereo_enantiomer | 10 | 10 |
| independent | stereo_one_centre | 11 | 11 |
| independent | stereo_partly_specified | 9 | 9 |
| independent | unapproved_fragment | 7 | 7 |
| limitation | limit_resonance | 1 | 0 |
| limitation | limit_tautomer | 3 | 0 |

## Unexpected failures (independent expectations): 0


## Consistency failures (our own decisions): 0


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

