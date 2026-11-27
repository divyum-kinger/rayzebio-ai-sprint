"""Generate the Compound Registrar evaluation data, reproducibly from a seed (brief: Team A scope 1-2).

Inputs : reference_parents.csv (public PubChem parents, from fetch_reference.py)
Outputs: reference.smi        registry seed: parents registered before the cases (>= 150)
         labelled.jsonl       400 labelled submissions, applied IN ORDER after the seed
         padded_10000.smi     10,000 structures for the similarity latency benchmark (--pad)

    python data/compound-registrar/generate.py --seed 20261127
    python data/compound-registrar/generate.py --seed 20261127 --pad 10000

Every expected decision follows the brief's table and docs/compound-registrar/radiometal-representation.md,
and is derived from registry state at that point in the sequence (a salt duplicate only appears after
that salt form was registered). Labels are built by construction, then cross-checked with an
independent RDKit standardiser (self_check); generation fails if any label is inconsistent.

Data boundary: public (PubChem) structures and synthetic variants of them only.
"""

import argparse
import csv
import hashlib
import json
import random
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog("rdApp.*")

HERE = Path(__file__).parent

# Case mix (400 total). Duplicates are a quarter so precision/recall are meaningful.
MIX = {
    "duplicate": 70,          # same parent, redrawn SMILES                     -> DUPLICATE
    "salt": 60,               # new counterion identity for a registered parent  -> NEW_SALT_FORM
    "salt-duplicate": 25,     # an already-registered salt, redrawn              -> DUPLICATE
    "labelled": 30,           # DOTA ligand + Lu-177 / Ac-225 / cold Lu          -> NEW_LABELLED_FORM
    "isotope": 25,            # ligand isotope label (13C, 15N, 2H)              -> NEW_LABELLED_FORM
    "labelled-duplicate": 15, # registered labelled form, other protonation      -> DUPLICATE
    "stereo": 50,             # other stereoisomer of a registered parent        -> NEW_PARENT (never merge)
    "near-miss": 60,          # one small structural change                      -> NEW_PARENT
    "new": 25,                # held-out public compound                         -> NEW_PARENT
    "invalid": 40,            # unparseable, bad valence, unsupported fragment   -> REJECTED
}
HELD_OUT = MIX["new"]

# Approved counterions (radiometal-representation.md rule 15), neutral drawings.
COUNTERIONS = {"TFA": "OC(=O)C(F)(F)F", "ACETATE": "CC(=O)O", "FORMATE": "OC=O", "CHLORIDE": "Cl"}
METAL_IONS = {("Lu", 177): "[177Lu+3]", ("Ac", 225): "[225Ac+3]", ("Lu", None): "[Lu+3]"}
DOTA_ARM = Chem.MolFromSmarts("[CH2]([NX3;R])C(=O)[OX2H1]")
ACID = Chem.MolFromSmarts("[CX3](=O)[OX2H1]")
BASIC_N = Chem.MolFromSmarts("[NX3;H2,H1,H0;!$(N-C=[O,S,N]);!$(N-S(=O)=O);!$(N-a);!$(N#*);!$(N=*)]")


def canon(mol: Chem.Mol) -> str:
    return Chem.MolToSmiles(mol)  # isomeric canonical SMILES


def parse(smiles: str) -> Chem.Mol | None:
    return Chem.MolFromSmiles(smiles)


def redraw(rng: random.Random, smiles: str) -> str:
    """Same molecule, different text: random atom order, stereo kept."""
    mol = parse(smiles)
    for _ in range(20):
        Chem.rdBase.SeedRandomNumberGenerator(rng.randrange(1 << 30))
        out = Chem.MolToSmiles(mol, doRandom=True, canonical=False)
        if out != smiles and canon(parse(out)) == canon(mol):
            return out
    return Chem.MolToSmiles(mol, canonical=False, rootedAtAtom=mol.GetNumAtoms() - 1)


def deprotonate(mol: Chem.Mol, atom_pairs: list[tuple[int, ...]]) -> Chem.Mol:
    rw = Chem.RWMol(mol)
    for match in atom_pairs:
        o = rw.GetAtomWithIdx(match[-1])
        o.SetFormalCharge(-1)
        o.SetNumExplicitHs(0)
        o.SetNoImplicit(True)
    Chem.SanitizeMol(rw)
    return rw.GetMol()


@dataclass
class Registry:
    """What is registered so far: parent key -> set of form identities."""

    forms: dict[str, set[tuple]] = field(default_factory=dict)

    def add_parent(self, key: str) -> None:
        self.forms.setdefault(key, set()).add(("BASE",))

    def has(self, key: str, identity: tuple) -> bool:
        return identity in self.forms.get(key, set())


class Generator:
    def __init__(self, seed: int, parents: list[dict]) -> None:
        self.rng = random.Random(seed)
        self.reg = Registry()
        drugs = [p for p in parents if p["compound_class"] == "drug"]
        held = set(self.rng.sample(range(len(drugs)), HELD_OUT))
        self.held_out = [d for i, d in enumerate(drugs) if i in held]
        self.seed_parents = [p for p in parents if p not in self.held_out]
        self.parent_smiles: dict[str, str] = {}  # parent key -> a drawing of it
        self.names: dict[str, str] = {}
        for p in self.seed_parents:
            key = canon(parse(p["smiles"]))
            self.reg.add_parent(key)
            self.parent_smiles[key] = p["smiles"]
            self.names[key] = p["name"]
        self.salts: list[tuple[str, tuple]] = []      # registered (parent key, counterion identity)
        self.labelled_forms: list[tuple[str, tuple]] = []   # registered (parent key, metal identity)
        self.cases: list[dict] = []

    # ----- helpers ----------------------------------------------------------------------

    def registered(self) -> list[str]:
        return sorted(self.reg.forms)

    def pick(self, keys: list[str]) -> str:
        return keys[self.rng.randrange(len(keys))]

    def emit(self, group: str, smiles: str, decision: str, rationale: str, parent: str | None, **extra) -> None:
        case_id = f"c{len(self.cases) + 1:03d}"
        split = "dev" if int(hashlib.sha1(case_id.encode()).hexdigest(), 16) % 4 == 0 else "eval"
        self.cases.append(
            {
                "id": case_id,
                "group": group,
                "smiles": smiles,
                "expected_decision": decision,
                "rationale": rationale,
                "parent": self.names.get(parent, parent) if parent else None,
                "split": split,
                **extra,
            }
        )

    # ----- case builders: each returns True if it produced a case -----------------------

    def duplicate(self) -> bool:
        key = self.pick(self.registered())
        self.emit("duplicate", redraw(self.rng, self.parent_smiles[key]), "DUPLICATE",
                  "Same parent written with a different atom order.", key)
        return True

    def salt_parts(self, key: str, code: str, count: int) -> list[str]:
        """Fragments of a salt drawing. Acid salts (TFA, acetate, formate, HCl) need a basic N;
        a sodium salt needs `count` carboxylic acids, drawn as carboxylates with [Na+] ions."""
        if code == "SODIUM":
            mol = parse(self.parent_smiles[key])
            acids = list(mol.GetSubstructMatches(ACID))[:count]
            return [redraw(self.rng, canon(deprotonate(mol, acids)))] + ["[Na+]"] * count
        return [redraw(self.rng, self.parent_smiles[key])] + [COUNTERIONS[code]] * count

    def salt(self) -> bool:
        for _ in range(50):
            key = self.pick(self.registered())
            mol = parse(self.parent_smiles[key])
            n_acid = len(mol.GetSubstructMatches(ACID))
            n_base = len(mol.GetSubstructMatches(BASIC_N))
            if n_base:
                code = self.rng.choice(sorted(COUNTERIONS))
                count = 2 if n_base >= 2 and self.rng.random() < 0.3 else 1  # x2 only with two basic sites
            elif n_acid:
                code = "SODIUM"
                count = 2 if n_acid >= 2 and self.rng.random() < 0.2 else 1
            else:
                continue  # neither basic nor acidic: no plausible salt
            identity = ("SALT", ((code, count),))
            if self.reg.has(key, identity):
                continue
            parts = self.salt_parts(key, code, count)
            if self.rng.random() < 0.5:
                parts = parts[1:] + parts[:1]  # counterion written first
            self.reg.forms[key].add(identity)
            self.salts.append((key, identity))
            self.emit("salt", ".".join(parts), "NEW_SALT_FORM",
                      f"Registered parent as a new {code} x{count} salt form.", key, counterions={code: count})
            return True
        return False

    def salt_duplicate(self) -> bool:
        if not self.salts:
            return False
        key, identity = self.salts[self.rng.randrange(len(self.salts))]
        (code, count), = identity[1]
        parts = self.salt_parts(key, code, count)
        self.rng.shuffle(parts)
        self.emit("salt-duplicate", ".".join(parts), "DUPLICATE",
                  f"The {code} x{count} salt form is already registered; redrawn.", key, counterions={code: count})
        return True

    def dota_parents(self) -> list[str]:
        return [k for k in self.registered() if len(parse(self.parent_smiles[k]).GetSubstructMatches(DOTA_ARM)) >= 3
                and self.names.get(k) not in {"NOTA"}]

    def labelled_drawing(self, key: str, arms: list[tuple[int, ...]], metal: tuple) -> str:
        mol = deprotonate(parse(self.parent_smiles[key]), arms)
        return f"{redraw(self.rng, canon(mol))}.{METAL_IONS[metal]}"

    def labelled(self) -> bool:
        candidates = self.dota_parents()
        self.rng.shuffle(candidates)
        for key in candidates:
            for metal in self.rng.sample(sorted(METAL_IONS, key=str), len(METAL_IONS)):
                identity = ("LABELLED", metal)
                if self.reg.has(key, identity):
                    continue
                arms = list(parse(self.parent_smiles[key]).GetSubstructMatches(DOTA_ARM))[:3]
                smiles = self.labelled_drawing(key, arms, metal)
                self.reg.forms[key].add(identity)
                self.labelled_forms.append((key, identity))
                label = f"{metal[0]}-{metal[1]}" if metal[1] else f"cold {metal[0]} (natural)"
                self.emit("labelled", smiles, "NEW_LABELLED_FORM",
                          f"Ligand-chelator with {label}; three chelator arms deprotonated, metal as a separate ion.",
                          key, metal={"element": metal[0], "mass_number": metal[1]})
                return True
        return False

    def labelled_duplicate(self) -> bool:
        if not self.labelled_forms:
            return False
        key, identity = self.labelled_forms[self.rng.randrange(len(self.labelled_forms))]
        mol = parse(self.parent_smiles[key])
        acids = list(mol.GetSubstructMatches(ACID))
        arms = list(mol.GetSubstructMatches(DOTA_ARM))
        # Like fixture T3: a different set of three carboxylates deprotonated when possible.
        chosen = self.rng.sample(acids, 3) if len(acids) > 3 else arms[:3]
        smiles = self.labelled_drawing(key, chosen, identity[1])
        self.emit("labelled-duplicate", smiles, "DUPLICATE",
                  "Already-registered labelled form drawn with different protonation (cf. fixture T3).", key,
                  metal={"element": identity[1][0], "mass_number": identity[1][1]})
        return True

    def isotope(self) -> bool:
        for _ in range(50):
            key = self.pick(self.registered())
            mol = Chem.RWMol(parse(self.parent_smiles[key]))
            kind = self.rng.choice(["13C", "15N", "2H"])
            if kind == "2H":
                sites = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "C" and a.GetTotalNumHs() >= 1]
            else:
                sym = "C" if kind == "13C" else "N"
                sites = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == sym]
            if not sites:
                continue
            idx = self.rng.choice(sites)
            if kind == "2H":
                atom = mol.GetAtomWithIdx(idx)
                d = mol.AddAtom(Chem.Atom(1))
                mol.GetAtomWithIdx(d).SetIsotope(2)
                mol.AddBond(idx, d, Chem.BondType.SINGLE)
                atom.SetNumExplicitHs(max(0, atom.GetNumExplicitHs() - 1))
            else:
                mol.GetAtomWithIdx(idx).SetIsotope(int(kind[:-1]))
            try:
                Chem.SanitizeMol(mol)
            except Exception:
                continue
            labelled = Chem.RemoveHs(mol, implicitOnly=False, updateExplicitCount=True, sanitize=True) if kind != "2H" else mol
            identity = ("LABELLED", "isotope", canon(labelled))
            if self.reg.has(key, identity):
                continue
            smiles = canon(labelled)
            if parse(smiles) is None:
                continue
            self.reg.forms[key].add(identity)
            self.emit("isotope", smiles, "NEW_LABELLED_FORM",
                      f"Registered parent with one {kind} label on the ligand.", key, isotope=kind)
            return True
        return False

    def stereo(self) -> bool:
        for _ in range(100):
            key = self.pick(self.registered())
            mol = parse(self.parent_smiles[key])
            centres = [a.GetIdx() for a in mol.GetAtoms()
                       if a.GetChiralTag() in (Chem.ChiralType.CHI_TETRAHEDRAL_CW, Chem.ChiralType.CHI_TETRAHEDRAL_CCW)]
            bonds = [b.GetIdx() for b in mol.GetBonds() if b.GetStereo() in (Chem.BondStereo.STEREOE, Chem.BondStereo.STEREOZ)]
            if not centres and not bonds:
                continue
            rw = Chem.RWMol(mol)
            mode = self.rng.choice(["one", "all"] if centres else ["ez"])
            if mode == "one":
                rw.GetAtomWithIdx(self.rng.choice(centres)).InvertChirality()
                what = "one stereocentre inverted"
            elif mode == "all":
                for i in centres:
                    rw.GetAtomWithIdx(i).InvertChirality()
                what = "all stereocentres inverted (enantiomer)" if not bonds else "all stereocentres inverted"
            else:
                b = rw.GetBondWithIdx(self.rng.choice(bonds))
                b.SetStereo(Chem.BondStereo.STEREOZ if b.GetStereo() == Chem.BondStereo.STEREOE else Chem.BondStereo.STEREOE)
                what = "E/Z of one double bond flipped"
            new = canon(rw.GetMol())
            if parse(new) is None:
                continue
            new = canon(parse(new))
            if new == key or new in self.reg.forms:  # meso compound, or already registered
                continue
            self.reg.add_parent(new)
            self.parent_smiles[new] = new
            self.names[new] = f"stereoisomer of {self.names.get(key, key)}"
            salt = self.rng.random() < 0.2 and parse(new).HasSubstructMatch(BASIC_N)
            smiles = f"{redraw(self.rng, new)}.Cl" if salt else redraw(self.rng, new)
            if salt:
                self.reg.forms[new].add(("SALT", (("CHLORIDE", 1),)))
            self.emit("stereo", smiles, "NEW_PARENT",
                      f"Stereoisomer of a registered parent ({what}){' submitted as HCl salt' if salt else ''}; "
                      "must never be merged; flagged as stereo relative.", key)
            return True
        return False

    NEAR_MISS = [
        ("[c;H1:1]>>[c:1]C", "methyl added to an aromatic CH"),
        ("[F:1]>>[Cl:1]", "fluorine replaced by chlorine"),
        ("[Cl:1]>>[F:1]", "chlorine replaced by fluorine"),
        ("[CH3:1][O:2]>>[CH2:1]([CH3])[O:2]", "methoxy extended to ethoxy"),
        ("[NX3;H1;!$(N-C=O):1]>>[N:1]C", "secondary amine N-methylated"),
        ("[OX2H1;$(O-c):1]>>[O:1]C", "phenol O-methylated"),
        ("[c:1][OX2H1]>>[c:1]", "phenolic OH removed"),
        ("[CH3:1][CX4:2]>>[CH2:1]([CH3])[C:2]", "one carbon added to a methyl"),
    ]

    def near_miss(self) -> bool:
        for _ in range(100):
            key = self.pick(self.registered())
            smarts, what = self.rng.choice(self.NEAR_MISS)
            rxn = AllChem.ReactionFromSmarts(smarts)
            products = rxn.RunReactants((parse(self.parent_smiles[key]),))
            if not products:
                continue
            product = products[self.rng.randrange(len(products))][0]
            try:
                Chem.SanitizeMol(product)
            except Exception:
                continue
            new = canon(product)
            if parse(new) is None:
                continue
            new = canon(parse(new))
            if new in self.reg.forms:
                continue
            self.reg.add_parent(new)
            self.parent_smiles[new] = new
            self.names[new] = f"near-miss of {self.names.get(key, key)}"
            self.emit("near-miss", redraw(self.rng, new), "NEW_PARENT",
                      f"Looks like a registered parent but {what}; a different molecule.", key)
            return True
        return False

    def new(self) -> bool:
        if not self.held_out:
            return False
        p = self.held_out.pop(0)
        key = canon(parse(p["smiles"]))
        if key in self.reg.forms:
            return False
        self.reg.add_parent(key)
        self.parent_smiles[key] = p["smiles"]
        self.names[key] = p["name"]
        self.emit("new", p["smiles"], "NEW_PARENT", f"Public compound ({p['name']}) not in the registry.", key)
        return True

    def invalid(self) -> bool:
        key = self.pick(self.registered())
        base = self.parent_smiles[key]
        kind = self.rng.choice(["syntax-paren", "syntax-ring", "syntax-element", "valence", "metal", "fragment"])
        if kind == "syntax-paren" and "(" in base:
            i = self.rng.choice([i for i, ch in enumerate(base) if ch == ")"])
            smiles, why = base[:i] + base[i + 1:], "unbalanced parentheses"
        elif kind == "syntax-ring" and any(ch.isdigit() for ch in base):
            digits = [i for i, ch in enumerate(base) if ch.isdigit() and base[i - 1] not in "[@+-H"]
            if not digits:
                return False
            i = self.rng.choice(digits)
            smiles, why = base[:i] + base[i + 1:], "unclosed ring bond"
        elif kind == "syntax-element":
            smiles, why = base + "[Xq]", "unknown element symbol"
        elif kind == "valence":
            mol = Chem.RWMol(parse(base))
            sites = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "C" and a.GetTotalNumHs() == 0 and a.GetDegree() == 4]
            if not sites:
                sites = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "C" and a.GetTotalNumHs() == 0 and not a.GetIsAromatic()]
            if not sites:
                return False
            c = mol.AddAtom(Chem.Atom(6))
            mol.AddBond(self.rng.choice(sites), c, Chem.BondType.SINGLE)
            smiles, why = Chem.MolToSmiles(mol), "carbon with five bonds (bad valence)"
        elif kind == "metal":
            ion = self.rng.choice(["[Cu+2]", "[Ga+3]", "[Y+3]", "[In+3]"])
            smiles, why = f"{base}.{ion}", f"unsupported metal {ion} (only Lu and Ac are supported)"
            self.emit("invalid", smiles, "REJECTED", why, key, reason_code="UNSUPPORTED_METAL")
            return True
        elif kind == "fragment":
            frag = self.rng.choice(["CCO", "c1ccccc1", "OS(=O)(=O)C", "CCN(CC)CC"])
            smiles, why = f"{base}.{frag}", f"unknown fragment {frag} (not an approved counterion)"
            self.emit("invalid", smiles, "REJECTED", why, key, reason_code="UNKNOWN_FRAGMENT")
            return True
        else:
            return False
        if parse(smiles) is not None:  # must really be unparseable or unsanitisable
            return False
        self.emit("invalid", smiles, "REJECTED", why, key)
        return True

    # ----- driver -----------------------------------------------------------------------

    def run(self) -> list[dict]:
        builders = {
            "duplicate": self.duplicate, "salt": self.salt, "salt-duplicate": self.salt_duplicate,
            "labelled": self.labelled, "isotope": self.isotope, "labelled-duplicate": self.labelled_duplicate,
            "stereo": self.stereo, "near-miss": self.near_miss, "new": self.new, "invalid": self.invalid,
        }
        queue = [g for g, n in MIX.items() for _ in range(n)]
        self.rng.shuffle(queue)
        deferred = 0
        while queue:
            group = queue.pop(0)
            if builders[group]():
                deferred = 0
                continue
            queue.append(group)  # not possible yet (e.g. no salt registered): try later
            deferred += 1
            if deferred > len(queue) * 3:
                raise SystemExit(f"cannot build remaining cases: {Counter(queue)}")
        return self.cases


# ----- independent cross-check -------------------------------------------------------------

_UNCHARGER = rdMolStandardize.Uncharger()


def parent_key(smiles: str) -> str | None:
    """Independent parent derivation: drop ions and counterions, strip isotopes, neutralise."""
    mol = parse(smiles)
    if mol is None:
        return None
    frags = sorted(Chem.GetMolFrags(mol, asMols=True), key=lambda m: m.GetNumHeavyAtoms(), reverse=True)
    main = Chem.RWMol(frags[0])
    for atom in main.GetAtoms():
        atom.SetIsotope(0)
    main = Chem.RemoveHs(main.GetMol())
    return canon(_UNCHARGER.uncharge(main))


def self_check(cases: list[dict], seed_smiles: list[str]) -> None:
    known = {parent_key(s) for s in seed_smiles}
    problems = []
    for c in cases:
        key = parent_key(c["smiles"])
        d = c["expected_decision"]
        if d == "REJECTED":
            if key is not None and c.get("reason_code") is None:
                problems.append((c["id"], "REJECTED but parses, and has no fragment reason"))
            continue
        if key is None:
            problems.append((c["id"], "does not parse"))
        elif d == "NEW_PARENT" and key in known:
            problems.append((c["id"], "NEW_PARENT but parent already known"))
        elif d != "NEW_PARENT" and key not in known:
            problems.append((c["id"], f"{d} but parent unknown"))
        known.add(key)
    if problems:
        for p in problems[:20]:
            sys.stderr.write(f"  {p}\n")
        raise SystemExit(f"self-check failed: {len(problems)} inconsistent labels")


# ----- padding for the latency benchmark ---------------------------------------------------

def pad(rng: random.Random, seed_smiles: list[str], total: int) -> list[str]:
    """Registry parents plus synthetic analogues (repeated near-miss edits) up to `total`, all unique."""
    rxns = [AllChem.ReactionFromSmarts(s) for s, _ in Generator.NEAR_MISS]
    out = list(dict.fromkeys(canon(parse(s)) for s in seed_smiles))
    seen = set(out)
    frontier = list(out)
    while len(out) < total:
        mol = parse(rng.choice(frontier))
        products = rng.choice(rxns).RunReactants((mol,))
        if not products:
            continue
        p = products[rng.randrange(len(products))][0]
        try:
            Chem.SanitizeMol(p)
        except Exception:
            continue
        s = canon(p)
        if s in seen or parse(s) is None or p.GetNumHeavyAtoms() > 150:
            continue
        seen.add(s)
        out.append(s)
        frontier.append(s)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=20261127)
    parser.add_argument("--pad", type=int, help="also write padded_<N>.smi with N structures")
    args = parser.parse_args()

    with (HERE / "reference_parents.csv").open(encoding="utf-8") as fh:
        parents = list(csv.DictReader(fh))
    gen = Generator(args.seed, parents)
    cases = gen.run()
    seed_smiles = [p["smiles"] for p in gen.seed_parents]
    self_check(cases, seed_smiles)

    header = f"# registry seed: {len(seed_smiles)} public parents (PubChem), seed {args.seed}; one SMILES per line\n"
    (HERE / "reference.smi").write_text(header + "\n".join(seed_smiles) + "\n", encoding="utf-8")
    with (HERE / "labelled.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for c in cases:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"seed={args.seed} registry={len(seed_smiles)} cases={len(cases)}")
    for group, n in sorted(Counter(c["group"] for c in cases).items()):
        print(f"  {group:20s} {n}")
    print("  decisions:", dict(sorted(Counter(c["expected_decision"] for c in cases).items())))
    print("  split:", dict(sorted(Counter(c["split"] for c in cases).items())))

    if args.pad:
        smiles = pad(random.Random(args.seed), seed_smiles, args.pad)
        (HERE / f"padded_{args.pad}.smi").write_text("\n".join(smiles) + "\n", encoding="utf-8")
        print(f"padded_{args.pad}.smi: {len(smiles)} unique structures")


if __name__ == "__main__":
    main()
