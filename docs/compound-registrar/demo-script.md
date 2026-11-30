# Compound Registrar: demo script

Team A, sprint demo, 15 minutes (brief: 2 min problem, 5 min live demo, 3 min results, 5 min questions). Every request below was run against the RDKit engine and gave the result shown.

## Before the demo (10 minutes)

From `services/compound-registrar/` in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
Remove-Item registrar.db -ErrorAction SilentlyContinue   # fresh registry, so IDs start at RZ-000001
# .env must contain REGISTRAR_JWT_SECRET (copy .env.example). The engine defaults to rdkit.
uvicorn app.main:app --port 8000
```

In a second terminal, make one token per role and keep them in a text file:

```powershell
python -m scripts.make_dev_token --role CHEMIST
python -m scripts.make_dev_token --role VIEWER
python -m scripts.make_dev_token --role REGISTRAR_ADMIN
```

Open http://127.0.0.1:8000/docs. Click **Authorize** and paste the CHEMIST token (without `Bearer`). Switch tokens with Authorize > Logout > paste another. Check the startup log shows `"engine": "rdkit-2025.09.2"`.

## 1. The problem (2 min)

- A radiopharmaceutical is a targeting molecule plus a chelator that holds an isotope. Swapping the isotope (Lu-177, Ac-225) turns the same ligand into a different product.
- The registrar answers, for every structure a chemist submits: **is it new, or already registered?** Two failures are expensive: testing one molecule under two IDs, and merging two different molecules (for example two stereoisomers) under one ID.
- Users: medicinal chemists (register), registrar admins (override), viewers (search and read). Platform backends call it over REST with a JWT.

## 2. Live demo (5 min)

Use DOTATATE, a public somatostatin analogue. All on `POST /register` unless stated.

| # | Story | Token | Body | Result |
|---|---|---|---|---|
| 1 | DOTATATE arrives as an acetate salt | CHEMIST | `ACETATE` | `NEW_PARENT` RZ-000001. Forms: BASE (derived) + SALT. Warning says the acetate was removed to derive the parent |
| 2 | Same salt, drawn differently | CHEMIST | `ACETATE_REDRAWN` | `DUPLICATE` RZ-000001, same form ID. "The submitted SMILES differs ... not used for identity" |
| 3 | TFA salt of the same peptide | CHEMIST | `TFA` | `NEW_SALT_FORM` under RZ-000001 |
| 4 | Lu-177 labelled DOTATATE | CHEMIST | `LU177_A` | `NEW_LABELLED_FORM` under RZ-000001 (metal Lu-177) |
| 5 | Lu-177, other protonation | CHEMIST | `LU177_B` | `DUPLICATE` of the Lu-177 form: protonation does not change identity |
| 6 | E-tamoxifen | CHEMIST | `E_TAMOXIFEN` | `NEW_PARENT` RZ-000002 |
| 7 | Z-tamoxifen (stereoisomer) | CHEMIST | `Z_TAMOXIFEN` | `NEW_PARENT` RZ-000003, **flagged stereo relative of RZ-000002**. Never merged |
| 8 | **Error case:** five-bond carbon | CHEMIST | `INVALID` | `REJECTED`, no ID: "Explicit valence for atom # 0 C, 5, is greater than permitted" |
| 9 | Similarity search | VIEWER | `POST /search/similarity` `{"smiles": Z_TAMOXIFEN, "top_k": 5}` | RZ-000003 1.0, RZ-000002 0.68, RZ-000001 0.09. The fingerprint is chirality-aware, so the E isomer ranks second, not tied |
| 10 | **Forbidden role:** viewer tries to register | VIEWER | `ACETATE` | **403** `FORBIDDEN` "Your role is not permitted to register." |
| 11 | Chemist tries an override | CHEMIST | `{"smiles": ACETATE_REDRAWN, "override": {"reason": "QA confirmed"}}` | **403** "Only REGISTRAR_ADMIN may override a duplicate decision." |
| 12 | Admin overrides the duplicate | REGISTRAR_ADMIN | same as 11 | `DUPLICATE` stands, same IDs, `override` echoed, audit entry written with the reason |
| 13 | Read it back | VIEWER | `GET /compounds/RZ-000001` | BASE, 2 SALT, LABELLED forms; C65H90N14O19S2, MW 1435.648 |

If time is short, do 1, 2, 3, 4, 7, 8 and 10.

Other error responses, if asked: no token gives 401 `UNAUTHORIZED`; `{"smiles": ""}` gives 422 `VALIDATION_ERROR`. Every response echoes `X-Request-ID` in `meta.request_id`.

### Request bodies

Paste the `smiles` value into `{"smiles": "..."}`. All are public structures (DOTATATE, tamoxifen).

```text
ACETATE
C[C@H]([C@H]1C(=O)N[C@@H](CSSC[C@@H](C(=O)N[C@H](C(=O)N[C@@H](C(=O)N[C@H](C(=O)N1)CCCCN)CC2=CNC3=CC=CC=C32)CC4=CC=C(C=C4)O)NC(=O)[C@@H](CC5=CC=CC=C5)NC(=O)CN6CCN(CCN(CCN(CC6)CC(=O)O)CC(=O)O)CC(=O)O)C(=O)N[C@@H]([C@@H](C)O)C(=O)O)O.CC(=O)O

ACETATE_REDRAWN
C(CN1CCN(CC(O)=O)CCN(CC(O)=O)CCN(CC(=O)N[C@@H](C(=O)N[C@@H]2C(=O)N[C@@H](Cc3ccc(O)cc3)C(=O)N[C@H](Cc3c[nH]c4c3cccc4)C(=O)N[C@@H](CCCC[NH3+])C(=O)N[C@@H]([C@H](O)C)C(=O)N[C@H](C(N[C@H](C(O)=O)[C@@H](C)O)=O)CSSC2)Cc2ccccc2)CC1)(=O)O.[O-]C(C)=O

TFA
C[C@H]([C@H]1C(=O)N[C@@H](CSSC[C@@H](C(=O)N[C@H](C(=O)N[C@@H](C(=O)N[C@H](C(=O)N1)CCCCN)CC2=CNC3=CC=CC=C32)CC4=CC=C(C=C4)O)NC(=O)[C@@H](CC5=CC=CC=C5)NC(=O)CN6CCN(CCN(CCN(CC6)CC(=O)O)CC(=O)O)CC(=O)O)C(=O)N[C@@H]([C@@H](C)O)C(=O)O)O.OC(=O)C(F)(F)F

LU177_A
C[C@@H](O)[C@H](NC(=O)[C@@H]1CSSC[C@H](NC(=O)[C@@H](Cc2ccccc2)NC(=O)CN2CCN(CC(=O)[O-])CCN(CC(=O)[O-])CCN(CC(=O)[O-])CC2)C(=O)N[C@@H](Cc2ccc(O)cc2)C(=O)N[C@H](Cc2c[nH]c3ccccc23)C(=O)N[C@@H](CCCCN)C(=O)N[C@@H]([C@@H](C)O)C(=O)N1)C(=O)O.[177Lu+3]

LU177_B
[177Lu+3].C[C@@H](O)[C@H](NC(=O)[C@@H]1CSSC[C@H](NC(=O)[C@@H](Cc2ccccc2)NC(=O)CN2CCN(CC(=O)[O-])CCN(CC(=O)[O-])CCN(CC(=O)O)CC2)C(=O)N[C@@H](Cc2ccc(O)cc2)C(=O)N[C@H](Cc2c[nH]c3ccccc23)C(=O)N[C@@H](CCCCN)C(=O)N[C@@H]([C@@H](C)O)C(=O)N1)C(=O)[O-]

E_TAMOXIFEN
CC/C(=C(/C1=CC=CC=C1)\C2=CC=C(C=C2)OCCN(C)C)/C3=CC=CC=C3

Z_TAMOXIFEN
CC/C(=C(\c1ccccc1)c1ccc(OCCN(C)C)cc1)c1ccccc1

INVALID
C(C)(C)(C)(C)C
```

## 3. Results (3 min)

Source: `evaluation-report.md` (frozen Stage 3 evaluation) and a rerun of `scripts/evaluate.py` on the integrated service.

| Brief criterion (400 labelled cases) | Target | Result |
|---|---|---|
| Duplicate precision | >= 0.95 | 1.000 (110 TP, 0 FP) |
| Duplicate recall | >= 0.90 | 1.000 (0 FN) |
| Stereoisomers wrongly merged | 0 | 0 |
| Invalid structures rejected with a reason | 100% | 40 of 40 |
| Same submission twice, same ID | yes | yes (360 of 360) |
| Similarity p95 over 10,000 compounds | < 500 ms | 30.5 ms end to end |

The baseline (canonical SMILES of the whole drawing) fails every salt, labelled and isotope case.

**Say it plainly:** the perfect score is weak evidence on its own, because the labelled cases follow the same rules the engine implements. The honest findings come from the 402-item challenge set.

**One thing that did not work:**
- Tautomers are not merged: 2-hydroxypyridine and 2-pyridone register as two parents.
- Isotope-created stereo is lost: the two CHD(F)Cl enantiomers merge, because the parent drops isotopes.
- A covalently drawn Lu (`CC(=O)O[Lu]`) is rejected instead of being read as a complex.
- Some charge-separated drawings (sulfoxide, phosphine oxide) are not normalised.
- Tanimoto 1.0 is not identity: two exact-parent queries ranked second behind a structure with the same fingerprint.

## 4. Questions: crib sheet

| Likely question | Short answer |
|---|---|
| How do you decide duplicate vs new? | Engine derives the parent (strip approved counterions and the metal, remove isotope labels, neutralise, canonicalise, keep stereo) and the form components. The service compares parent, then form identity (metal, counterions, isotope labels) against the registry, in one transaction. Similarity never merges anything |
| Why are stereoisomers never merged? | Stereo is kept in the parent key. A stereo-insensitive key finds relatives, which are flagged (`stereo_relative_of`), not merged |
| How is the radiometal represented? | A separate charged ion with isotope notation (`[177Lu+3]`), no metal-chelator bonds, chelator arms deprotonated. Only Lu and Ac. Provisional (`radiometal-representation.md`) |
| Why does a salt create a BASE form? | Every parent has exactly one BASE. When the first submission is a salt, the BASE is derived from it, never invented |
| What does an admin override do? | Acknowledges a DUPLICATE with a mandatory reason and writes an OVERRIDE audit entry. It cannot create a second ID for one molecule. On any other decision it returns 422 and stores nothing. Pending lead confirmation |
| What is audited? | Every accepted registration and every override: who, role, when, decision, IDs, old value, new value, reason, request ID. Append-only, enforced by database triggers. A failed audit write rolls back the registration |
| How are IDs issued? | `RZ-NNNNNN` inside the registration transaction, so a failed registration uses no number. Never changed |
| Auth? | HS256 JWT with `sub`, `role`, `exp`. 401 missing or bad token, 403 wrong role, then 422 for a bad body. Roles enforced server-side on every endpoint |
| How do you know Docker works? | CI builds the image on every push, runs the one-command compose, checks 401/403/REJECTED, runs an RDKit smoke test, restarts the container and checks the index is rebuilt from the database |
| Why SQLite? | Enough for the sprint; behind a repository layer so it can be swapped. Single writer, fine at this load |
| How fast is search? | Exact Morgan (radius 2, 2048 bits, chirality on) Tanimoto scan in memory: p95 30.5 ms end to end over 10,000 |
| What would you do with another week? | Tautomer and charge-form normalisation reviewed with a chemist; chemist review of the labels; form-ID namespace agreed; Alembic migrations; shared database and a persistent index; store the engine version with each row |
| What is still open? | Form-ID namespace and serialisation (fixture parity only); lead confirmation of override and audit scope; platform JWT secret |

## Who covers what

The PM picks who answers, so both should be able to walk the whole flow.

| Part | Lead | Backup |
|---|---|---|
| Problem | Rohan | Ansh |
| Live demo | Rohan (Swagger) | Ansh |
| Results and what did not work | Ansh | Rohan |
| Chemistry questions | Ansh | Rohan |
| API, auth, audit, Docker questions | Rohan | Ansh |
