"""Fetch the public reference registry (brief: at least 150 parent compounds) from PubChem.

Run once; the output CSV is committed, so everything downstream is offline and seeded.

    python data/compound-registrar/fetch_reference.py

Only public structures are used (PubChem PUG REST, by compound name). Each row keeps its
provenance: the query name, PubChem CID, retrieval date and source URL. A compound is
kept only if it can be a parent: RDKit parses it, it is one fragment, net neutral and
metal-free. Names that PubChem does not resolve, or that fail these checks, are reported
and skipped.
"""

import csv
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from rdkit import Chem, RDLogger

RDLogger.DisableLog("rdApp.*")

OUT = Path(__file__).with_name("reference_parents.csv")
PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{}/property/SMILES,MolecularFormula/JSON"
METALS = {"Li", "Na", "K", "Mg", "Ca", "Fe", "Cu", "Zn", "Co", "Ni", "Mn", "Ga", "In", "Lu", "Ac", "Y", "Tc", "Gd", "Pt", "Au", "Ag", "Bi", "Pb", "Al"}

# (class, PubChem name). Radiopharmaceutical targeting ligands and chelators first
# (brief: somatostatin analogues such as DOTATATE, PSMA ligands), then drug-like
# molecules, many with stereocentres so stereoisomer cases can be built from them.
NAMES: list[tuple[str, str]] = [
    *[("somatostatin_analogue", n) for n in [
        "dotatate", "edotreotide", "DOTANOC", "octreotide", "lanreotide", "pasireotide", "somatostatin",
        "vapreotide", "satoreotide tetraxetan", "satoreotide trizoxetan",
    ]],
    *[("psma_ligand", n) for n in [
        "vipivotide tetraxetan", "gozetotide", "zadavotide guraxetan", "piflufolastat", "flotufolastat",
        "2-PMPA", "PSMA-1007", "MIP-1095",
    ]],
    *[("chelator", n) for n in ["DOTA", "pentetic acid", "NOTA", "TETA", "edetic acid", "DOTAGA", "macropa"]],
    *[("rpt_other", n) for n in ["pentixafor", "FAPI-04", "FAPI-46", "iobenguane", "fluciclovine", "fludeoxyglucose"]],
    *[("drug", n) for n in [
        # stereocentres / E-Z (stereo cases)
        "ibuprofen", "naproxen", "ketoprofen", "flurbiprofen", "citalopram", "escitalopram", "fluoxetine", "sertraline",
        "paroxetine", "venlafaxine", "duloxetine", "omeprazole", "esomeprazole", "lansoprazole", "atorvastatin",
        "rosuvastatin", "simvastatin", "pravastatin", "lovastatin", "ezetimibe", "clopidogrel", "warfarin",
        "propranolol", "metoprolol", "atenolol", "carvedilol", "labetalol", "salbutamol", "salmeterol", "formoterol",
        "ephedrine", "pseudoephedrine", "amphetamine", "methylphenidate", "ketamine", "methadone", "tramadol",
        "morphine", "codeine", "oxycodone", "naloxone", "naltrexone", "buprenorphine", "fentanyl", "thalidomide",
        "lenalidomide", "pomalidomide", "levetiracetam", "pregabalin", "gabapentin", "baclofen", "levodopa",
        "carbidopa", "dopamine", "adrenaline", "noradrenaline", "captopril", "enalapril", "lisinopril", "ramipril",
        "perindopril", "valsartan", "losartan", "irbesartan", "telmisartan", "amlodipine", "nifedipine", "diltiazem",
        "verapamil", "sitagliptin", "metformin", "glipizide", "pioglitazone", "dapagliflozin", "empagliflozin",
        "canagliflozin", "oseltamivir", "zanamivir", "acyclovir", "ribavirin", "sofosbuvir", "tenofovir",
        "lamivudine", "zidovudine", "efavirenz", "darunavir", "ritonavir", "amoxicillin", "ampicillin",
        "penicillin G", "cefalexin", "ceftriaxone", "ciprofloxacin", "levofloxacin", "ofloxacin", "moxifloxacin",
        "azithromycin", "clarithromycin", "doxycycline", "tetracycline", "linezolid", "vancomycin", "chloramphenicol",
        "fluconazole", "voriconazole", "terbinafine", "imatinib", "gefitinib", "erlotinib", "lapatinib", "sorafenib",
        "sunitinib", "dasatinib", "nilotinib", "ibrutinib", "ruxolitinib", "tofacitinib", "palbociclib", "olaparib",
        "vemurafenib", "crizotinib", "osimertinib", "tamoxifen", "anastrozole", "letrozole", "bicalutamide",
        "enzalutamide", "abiraterone", "finasteride", "dutasteride", "methotrexate", "capecitabine", "gemcitabine",
        "fluorouracil", "cytarabine", "paclitaxel", "docetaxel", "irinotecan", "etoposide", "camptothecin",
        "prednisolone", "dexamethasone", "hydrocortisone", "budesonide", "fluticasone", "testosterone", "estradiol",
        "progesterone", "cholesterol", "ascorbic acid", "menthol", "camphor", "carvone", "limonene", "nicotine",
        "caffeine", "aspirin", "paracetamol", "diclofenac", "celecoxib", "indometacin", "loratadine", "cetirizine",
        "levocetirizine", "diphenhydramine", "ondansetron", "metoclopramide", "haloperidol", "risperidone",
        "olanzapine", "quetiapine", "aripiprazole", "clozapine", "diazepam", "lorazepam", "alprazolam", "zolpidem",
        "donepezil", "memantine", "rivastigmine", "sildenafil", "tadalafil", "montelukast", "sumatriptan",
        "rasagiline", "selegiline", "ranitidine", "famotidine", "allopurinol", "colchicine", "tranexamic acid",
        "apixaban", "rivaroxaban", "dabigatran", "ticagrelor", "lidocaine", "bupivacaine", "ropivacaine",
        "levobupivacaine", "artemisinin", "quinine", "quinidine", "chloroquine", "mefloquine",
    ]],
]


def fetch(name: str) -> dict | None:
    url = PUG.format(urllib.parse.quote(name))
    request = urllib.request.Request(url, headers={"User-Agent": "rdkit-reference-fetcher/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)["PropertyTable"]["Properties"][0]
    except (urllib.error.HTTPError, urllib.error.URLError, KeyError, IndexError, TimeoutError):
        return None


def usable_parent(smiles: str) -> tuple[bool, str]:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return False, "RDKit cannot parse"
    if len(Chem.GetMolFrags(mol)) != 1:
        return False, "more than one fragment (salt or mixture)"
    if Chem.GetFormalCharge(mol) != 0:
        return False, "not net neutral"
    if any(a.GetSymbol() in METALS for a in mol.GetAtoms()):
        return False, "contains a metal"
    if any(a.GetIsotope() for a in mol.GetAtoms()):
        return False, "isotope-labelled (a parent is unlabelled)"
    if mol.GetNumHeavyAtoms() < 3:
        return False, "too small"
    return True, ""


def main() -> None:
    today = dt.date.today().isoformat()
    rows, seen_cids, seen_smiles, skipped = [], set(), set(), []
    for cls, name in NAMES:
        record = fetch(name)
        time.sleep(0.25)  # PubChem asks for at most 5 requests per second
        if record is None:
            skipped.append((name, "not found on PubChem"))
            continue
        smiles = record.get("SMILES") or record.get("IsomericSMILES")
        ok, why = usable_parent(smiles) if smiles else (False, "no SMILES")
        canonical = Chem.MolToSmiles(Chem.MolFromSmiles(smiles)) if ok else None
        if ok and (record["CID"] in seen_cids or canonical in seen_smiles):
            ok, why = False, "same compound as an earlier name"
        if not ok:
            skipped.append((name, why))
            continue
        seen_cids.add(record["CID"])
        seen_smiles.add(canonical)
        rows.append(
            {
                "name": name,
                "compound_class": cls,
                "pubchem_cid": record["CID"],
                "smiles": smiles,
                "molecular_formula": record.get("MolecularFormula", ""),
                "source": "PubChem PUG REST",
                "source_url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{record['CID']}",
                "retrieved": today,
            }
        )

    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    sys.stderr.write(f"kept {len(rows)} parents -> {OUT}\n")
    for name, why in skipped:
        sys.stderr.write(f"  skipped {name}: {why}\n")


if __name__ == "__main__":
    main()
