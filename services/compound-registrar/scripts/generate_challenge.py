"""Generate the challenge set: harder, independently built cases for the engine (fixed seed).

The 400 labelled cases come from the same rules the engine follows, so a perfect score there is weak evidence. This
set is built differently: most items are produced by RDKit operations whose truth holds BY CONSTRUCTION (the same
molecule written another way, one stereocentre inverted, ...) and each is double-checked against the PR #8 oracle at
generation time. Every item states its basis, so nobody mistakes our own decisions for independent checks:

  independent   truth holds by construction or from the brief/chemistry, not from our engine's rules
  consistency   expected value follows OUR decisions (docs/compound-registrar/decisions.md #9-#13 on isotopes and stereo); checks that the engine
                does what we decided, not that the decision is right
  limitation    a documented limit; `expected` is what chemistry would ideally say, so a miss is a known limitation,
                reported separately and never counted as an unexpected failure

Relations (all engine-level, no registry): same_parent, different_parent_same_stereo_key, same_form,
different_form_same_parent, reject, components.

    python -m scripts.generate_challenge --out ../../data/compound-registrar/challenge.jsonl
"""

import argparse
import json
import random
import zlib
from collections import Counter
from pathlib import Path
from typing import Any

from rdkit import Chem, rdBase

from scripts.eval_common import CHALLENGE_SEED, REPO_ROOT, load_dataset, oracle_parent
from scripts.evaluate_engine import flat

MAX_LEN = 1500  # the engine rejects longer strings by design (2,000 characters); keep generated items below it
DEFAULT_OUT = REPO_ROOT / "data" / "compound-registrar" / "challenge.jsonl"


class Builder:
    def __init__(self, seed: int, seeds: list[str]) -> None:
        self.rng = random.Random(seed)
        self.seeds = [s for s in seeds if len(s) <= MAX_LEN]
        self.items: list[dict[str, Any]] = []
        self.dropped: Counter[str] = Counter()

    def add(self, family: str, basis: str, smiles: str, expected: dict[str, Any], rationale: str, verify: bool = True) -> None:
        if len(smiles) > MAX_LEN:
            self.dropped[f"{family}: too long"] += 1
            return
        if verify and not self._holds(smiles, expected):
            self.dropped[f"{family}: failed the oracle check at generation"] += 1
            return
        n = len(self.items) + 1
        item_id = f"x{n:03d}"
        split = "dev" if zlib.crc32(item_id.encode()) % 4 == 0 else "eval"
        self.items.append({"id": item_id, "family": family, "basis": basis, "split": split, "smiles": smiles, "expected": expected, "rationale": rationale})

    @staticmethod
    def _holds(smiles: str, expected: dict[str, Any]) -> bool:
        """Generation-time sanity check with the independent oracle (construction must really hold)."""
        kind = expected["kind"]
        mine, ref = oracle_parent(smiles), oracle_parent(expected["ref"]) if "ref" in expected else None
        if kind == "same_parent":
            return mine is not None and mine == ref
        if kind == "different_parent_same_stereo_key":
            return mine is not None and ref is not None and mine != ref and flat(mine) == flat(ref)
        return True

    def pick(self, n: int, max_heavy: int | None = None) -> list[str]:
        pool = [s for s in self.seeds if max_heavy is None or Chem.MolFromSmiles(s).GetNumHeavyAtoms() <= max_heavy]
        return self.rng.sample(pool, min(n, len(pool)))

    def shuffled(self, mol: Chem.Mol) -> str:
        """Random atom order from OUR seeded generator (RDKit's own doRandom was not reproducible within one process)."""
        order = list(range(mol.GetNumAtoms()))
        self.rng.shuffle(order)
        return Chem.MolToSmiles(Chem.RenumberAtoms(mol, order), canonical=False)

    # ----- independent families --------------------------------------------------------------

    def redraws(self) -> None:
        for ref in self.pick(60):
            mol = Chem.MolFromSmiles(ref)
            for _ in range(2):
                self.add("redraw", "independent", self.shuffled(mol), {"kind": "same_parent", "ref": ref}, "Same molecule, random atom order.")

    def kekule(self) -> None:
        for ref in self.pick(40):
            mol = Chem.Mol(Chem.MolFromSmiles(ref))
            Chem.Kekulize(mol, clearAromaticFlags=True)
            self.add("kekule", "independent", Chem.MolToSmiles(mol, kekuleSmiles=True, canonical=False), {"kind": "same_parent", "ref": ref}, "Same molecule written in Kekule form.")

    def explicit_h(self) -> None:
        for ref in self.pick(20, max_heavy=30):
            mol = Chem.AddHs(Chem.MolFromSmiles(ref))
            self.add("explicit_h", "independent", Chem.MolToSmiles(mol, canonical=False), {"kind": "same_parent", "ref": ref}, "Same molecule with every hydrogen written as an atom.")

    def stereo(self) -> None:
        chiral_seeds = [s for s in self.seeds if len(Chem.FindMolChiralCenters(Chem.MolFromSmiles(s), includeUnassigned=False, useLegacyImplementation=False)) >= 2]
        for ref in self.rng.sample(chiral_seeds, min(40, len(chiral_seeds))):
            mol = Chem.MolFromSmiles(ref)
            centres = [i for i, _ in Chem.FindMolChiralCenters(mol, includeUnassigned=False, useLegacyImplementation=False)]
            one = Chem.Mol(mol)
            one.GetAtomWithIdx(self.rng.choice(centres)).InvertChirality()
            self.add("stereo_one_centre", "independent", Chem.MolToSmiles(one), {"kind": "different_parent_same_stereo_key", "ref": ref}, "One stereocentre inverted (diastereomer): different parent, same constitution.")
            every = Chem.Mol(mol)
            for i in centres:
                every.GetAtomWithIdx(i).InvertChirality()
            self.add("stereo_enantiomer", "independent", Chem.MolToSmiles(every), {"kind": "different_parent_same_stereo_key", "ref": ref}, "Every stereocentre inverted (enantiomer).")
            partly = Chem.Mol(mol)
            partly.GetAtomWithIdx(self.rng.choice(centres)).SetChiralTag(Chem.ChiralType.CHI_UNSPECIFIED)
            self.add("stereo_partly_specified", "independent", Chem.MolToSmiles(partly), {"kind": "different_parent_same_stereo_key", "ref": ref}, "One centre left unspecified: a separate parent (decision #13), same stereo_key.")
        e_z_seeds = [s for s in self.seeds if any(b.GetStereo() in (Chem.BondStereo.STEREOE, Chem.BondStereo.STEREOZ) for b in Chem.MolFromSmiles(s).GetBonds())]
        for ref in self.rng.sample(e_z_seeds, min(10, len(e_z_seeds))):
            mol = Chem.MolFromSmiles(ref)
            bond = next(b for b in mol.GetBonds() if b.GetStereo() in (Chem.BondStereo.STEREOE, Chem.BondStereo.STEREOZ))
            bond.SetStereo(Chem.BondStereo.STEREOZ if bond.GetStereo() == Chem.BondStereo.STEREOE else Chem.BondStereo.STEREOE)
            self.add("stereo_double_bond", "independent", Chem.MolToSmiles(mol), {"kind": "different_parent_same_stereo_key", "ref": ref}, "One double bond flipped E to Z (or Z to E).")

    def stereo_handwritten(self) -> None:
        tartaric = {"LL": "O[C@H]([C@@H](O)C(=O)O)C(=O)O", "DD": "O[C@@H]([C@H](O)C(=O)O)C(=O)O", "meso": "O[C@H]([C@H](O)C(=O)O)C(=O)O"}
        self.add("meso", "independent", "O[C@@H]([C@@H](O)C(=O)O)C(=O)O", {"kind": "same_parent", "ref": tartaric["meso"]}, "Tartaric acid: the two drawings of the meso form are one compound.", verify=False)
        for name, smi in (("LL", tartaric["LL"]), ("DD", tartaric["DD"])):
            self.add("meso", "independent", smi, {"kind": "different_parent_same_stereo_key", "ref": tartaric["meso"]}, f"Tartaric acid {name} is not the meso form.", verify=False)
        self.add("meso", "independent", tartaric["DD"], {"kind": "different_parent_same_stereo_key", "ref": tartaric["LL"]}, "Tartaric acid enantiomers are different parents.", verify=False)
        cis, trans = "C[C@H]1CC[C@@H](C)CC1", "C[C@H]1CC[C@H](C)CC1"
        self.add("cis_trans_ring", "independent", trans, {"kind": "different_parent_same_stereo_key", "ref": cis}, "cis- and trans-1,4-dimethylcyclohexane are different compounds.", verify=False)
        self.add("cis_trans_ring", "independent", "C[C@@H]1CC[C@H](C)CC1", {"kind": "same_parent", "ref": cis}, "cis-1,4-dimethylcyclohexane written two ways.", verify=False)

    def salts(self) -> None:
        approved = {"CHLORIDE": "Cl", "ACETATE": "CC(=O)O", "TFA": "OC(=O)C(F)(F)F", "FORMATE": "OC=O"}
        for ref in self.pick(24):
            code, frag = self.rng.choice(sorted(approved.items()))
            drawing = f"{frag}.{ref}" if self.rng.random() < 0.5 else f"{ref}.{frag}"
            self.add("approved_salt", "independent", drawing, {"kind": "components", "ref": ref, "counterions": {code: 1}, "form_type": "SALT"}, f"Parent plus one approved counterion ({code}); brief rule 15.", verify=False)
        for ref in self.pick(30):
            name, frag = self.rng.choice([("mesylate", "CS(=O)(=O)O"), ("tosylate", "Cc1ccc(S(=O)(=O)O)cc1"), ("water", "O"), ("ethanol", "CCO"), ("DMSO", "CS(C)=O")])
            self.add("unapproved_fragment", "independent", f"{ref}.{frag}", {"kind": "reject", "code": "UNKNOWN_FRAGMENT"}, f"{name} is not an approved counterion (brief rule 15), so it must not be dropped silently.", verify=False)

    # ----- consistency families (our own decisions) -------------------------------------------------

    def isotopes(self) -> None:
        base = "CC(=O)Nc1ccc(O)cc1"
        plain = {"kind": "same_parent", "ref": base}
        positions = {"methyl": "[13CH3]C(=O)Nc1ccc(O)cc1", "carbonyl": "C[13C](=O)Nc1ccc(O)cc1", "ring_ortho_a": "CC(=O)Nc1[13cH]cc(O)cc1", "ring_ortho_b": "CC(=O)Nc1ccc(O)c[13cH]1", "ring_meta_a": "CC(=O)Nc1c[13cH]c(O)cc1", "ring_para": "CC(=O)N[13c]1ccc(O)cc1", "amide_n15": "CC(=O)[15NH]c1ccc(O)cc1", "d3": "[2H]C([2H])([2H])C(=O)Nc1ccc(O)cc1", "oh_d": "CC(=O)Nc1ccc(O[2H])cc1"}
        for name, smi in positions.items():
            self.add("isotope_parent", "consistency", smi, plain, f"Labelled drawing ({name}) has the unlabelled parent (radiometal-representation rule 2).", verify=False)
        self.add("isotope_position", "consistency", positions["ring_ortho_b"], {"kind": "same_form", "ref": positions["ring_ortho_a"]}, "Two ortho carbons are one symmetric site (decision #9).", verify=False)
        self.add("isotope_position", "consistency", positions["ring_meta_a"], {"kind": "different_form_same_parent", "ref": positions["ring_ortho_a"]}, "Ortho versus meta is a different position (decision #9).", verify=False)
        self.add("isotope_position", "consistency", positions["methyl"], {"kind": "different_form_same_parent", "ref": positions["ring_para"]}, "Methyl versus ring carbon is a different position (decision #9).", verify=False)
        self.add("isotope_position", "consistency", "CN([13CH3])C(=O)C", {"kind": "same_form", "ref": "[13CH3]N(C)C(=O)C"}, "Either N-methyl of dimethylacetamide is one symmetric site (decision #9).", verify=False)
        self.add("isotope_position", "consistency", "[2H]CN(C[2H])C(=O)C", {"kind": "same_form", "ref": "[2H]C([2H])N(C)C(=O)C"}, "KNOWN COLLISION of decision #9: one D on each of two equivalent methyls equals two D on one. Listed so the collision is visible.", verify=False)
        self.add("isotope_with_salt", "consistency", positions["methyl"] + ".Cl", {"kind": "components", "ref": base, "counterions": {"CHLORIDE": 1}, "isotopes": {"C13": 1}, "form_type": "LABELLED"}, "Labelled salt is LABELLED with counterions allowed (radiometal doc, open item 7).", verify=False)
        self.add("isotope_with_metal", "consistency", positions["methyl"] + ".[177Lu+3]", {"kind": "components", "ref": base, "metal": ["Lu", 177], "isotopes": {"C13": 1}, "form_type": "LABELLED"}, "Isotope label plus radiometal on one structure is LABELLED.", verify=False)

    # ----- documented limitations (expected = what chemistry would ideally say) -----------------------

    def limitations(self) -> None:
        self.add("limit_tautomer", "limitation", "Oc1ccccn1", {"kind": "same_parent", "ref": "O=c1cccc[nH]1"}, "2-hydroxypyridine and 2-pyridone are tautomers of one compound; tautomers are not normalised (DECISIONS.md).", verify=False)
        self.add("limit_tautomer", "limitation", "OC(C)=C", {"kind": "same_parent", "ref": "CC(C)=O"}, "Enol and keto forms of acetone are tautomers; not normalised.", verify=False)
        self.add("limit_isotope_stereo", "limitation", "[2H][C@H](F)Cl", {"kind": "different_parent_same_stereo_key", "ref": "[2H][C@@H](F)Cl"}, "The two CHD(F)Cl enantiomers differ only by isotope; the parent drops isotopes and their stereo (decision #9 limit).", verify=False)
        self.add("limit_covalent_metal", "limitation", "CC(=O)O[Lu]", {"kind": "components", "ref": "CC(=O)O", "metal": ["Lu", None], "form_type": "LABELLED"}, "A covalently drawn Lu is rejected, not modelled (coordination is out of scope); ideally it would be read as a Lu complex.", verify=False)
        self.add("limit_resonance", "limitation", "CC[N](=O)=O", {"kind": "same_parent", "ref": "CC[N+](=O)[O-]"}, "Pentavalent nitro and charge-separated nitro are one group; RDKit refuses the pentavalent drawing.", verify=False)

    def more_edge_cases(self) -> None:
        """Added before the freeze: ionic salt drawings, zwitterions and further documented limits."""
        for name, drawing, ref, code in (
            ("methylamine hydrochloride", "C[NH3+].[Cl-]", "CN", "CHLORIDE"),
            ("ethylamine acetate", "CC[NH3+].CC(=O)[O-]", "CCN", "ACETATE"),
            ("ethylamine TFA", "CC[NH3+].[O-]C(=O)C(F)(F)F", "CCN", "TFA"),
            ("glycine sodium salt", "NCC(=O)[O-].[Na+]", "NCC(=O)O", "SODIUM"),
            ("ethylamine formate", "CC[NH3+].[O-]C=O", "CCN", "FORMATE"),
        ):
            self.add("ionic_salt", "independent", drawing, {"kind": "components", "ref": ref, "counterions": {code: 1}, "form_type": "SALT"}, f"{name} drawn as ions; same parent and approved counterion as the neutral drawing (brief rule 15).", verify=False)
        for name, zwitterion, neutral in (("glycine", "[NH3+]CC(=O)[O-]", "NCC(=O)O"), ("alanine", "C[C@H]([NH3+])C(=O)[O-]", "C[C@H](N)C(=O)O"), ("betaine-free amino acid", "[NH3+]CCC(=O)[O-]", "NCCC(=O)O")):
            self.add("zwitterion", "consistency", zwitterion, {"kind": "same_parent", "ref": neutral}, f"{name}: zwitterion and neutral drawing are one parent (Uncharger; DECISIONS.md still lists zwitterion handling as an open question).", verify=False)
        for family, ideal, drawing, ref, why in (
            ("limit_tautomer", "same_parent", "Oc1ccncc1", "O=c1cc[nH]cc1", "4-hydroxypyridine and 4-pyridone are tautomers; not normalised."),
            ("limit_tautomer", "same_parent", "CC(O)=N", "CC(N)=O", "Imidic acid and amide tautomers; not normalised."),
            ("limit_tautomer", "same_parent", "Nc1nc2[nH]cnc2c(O)n1", "Nc1nc2[nH]cnc2c(=O)[nH]1", "Guanine enol and keto tautomers; not normalised."),
            ("limit_resonance", "same_parent", "C[S+](C)[O-]", "CS(C)=O", "Charge-separated and double-bond sulfoxide drawings are one compound; the Uncharger does not convert one into the other."),
            ("limit_resonance", "same_parent", "C[P+](C)(C)[O-]", "CP(C)(C)=O", "Phosphine oxide: charge-separated and double-bond drawings."),
        ):
            self.add(family, "limitation", drawing, {"kind": ideal, "ref": ref}, why, verify=False)

    def build(self) -> list[dict[str, Any]]:
        for step in (self.redraws, self.kekule, self.explicit_h, self.stereo, self.stereo_handwritten, self.salts, self.isotopes, self.limitations, self.more_edge_cases):
            step()
        return self.items


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=CHALLENGE_SEED)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args()
    dataset = load_dataset(args.data_dir)
    with rdBase.BlockLogs():
        builder = Builder(args.seed, dataset.seed)
        items = builder.build()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8", newline="\n")
    print(f"seed={args.seed} items={len(items)} -> {args.out}")
    print("  by basis:", dict(Counter(i["basis"] for i in items)))
    print("  by family:", dict(sorted(Counter(i["family"] for i in items).items())))
    print("  split:", dict(Counter(i["split"] for i in items)))
    if builder.dropped:
        print("  dropped at generation:", dict(builder.dropped))


if __name__ == "__main__":
    main()
