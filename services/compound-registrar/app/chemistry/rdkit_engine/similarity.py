"""RdkitSimilarityIndex: Morgan fingerprints and Tanimoto similarity over registered parents.

Configuration (approved 2026-11-28): Morgan radius 2, 2048 bits, includeChirality=True, Tanimoto.
Chirality is on so that a stereoisomer scores below 1.0 against its mirror image; the stereo-blind
default tied a parent with its stereoisomer at 1.0. Similarity only ranks candidates and never
merges anything.

Search is an exact scan over every fingerprint (BulkTanimotoSimilarity), which is fast enough for
10,000 entries. Interface rules: highest Tanimoto first, ties by registration_id, scores rounded to
4 decimals and never above 1.0, safe to call from several threads. Ordering uses the rounded score,
so two hits that show the same number are ordered by registration_id.

An unparseable SMILES is a programming error (the API only passes canonical parents), so it raises
ValueError rather than returning a result.
"""

import heapq
import threading
from collections.abc import Iterable

from rdkit import DataStructs, rdBase
from rdkit import Chem
from rdkit.Chem import rdFingerprintGenerator

from app.chemistry.interface import Neighbour

RADIUS = 2
FP_SIZE = 2048
INCLUDE_CHIRALITY = True


class RdkitSimilarityIndex:
    version = f"morgan-r{RADIUS}-{FP_SIZE}-chiral-tanimoto"

    def __init__(self) -> None:
        self._generator = rdFingerprintGenerator.GetMorganGenerator(
            radius=RADIUS, fpSize=FP_SIZE, includeChirality=INCLUDE_CHIRALITY
        )
        self._ids: list[str] = []
        self._smiles: list[str] = []
        self._fps: list[DataStructs.ExplicitBitVect] = []
        self._position: dict[str, int] = {}
        self._lock = threading.Lock()  # requests run in parallel threads

    def _fingerprint(self, smiles: str) -> DataStructs.ExplicitBitVect:
        with rdBase.BlockLogs():
            mol = Chem.MolFromSmiles(smiles)
        if mol is None or mol.GetNumAtoms() == 0:
            raise ValueError("the similarity index received a SMILES that RDKit cannot parse")
        return self._generator.GetFingerprint(mol)

    def rebuild(self, entries: Iterable[tuple[str, str]]) -> None:
        ids: list[str] = []
        smiles: list[str] = []
        fps: list[DataStructs.ExplicitBitVect] = []
        position: dict[str, int] = {}
        for registration_id, canonical in entries:
            fp = self._fingerprint(canonical)
            if registration_id in position:  # the last entry for an ID wins, as in the mock index
                at = position[registration_id]
                smiles[at], fps[at] = canonical, fp
                continue
            position[registration_id] = len(ids)
            ids.append(registration_id)
            smiles.append(canonical)
            fps.append(fp)
        with self._lock:
            self._ids, self._smiles, self._fps, self._position = ids, smiles, fps, position

    def add(self, registration_id: str, canonical_smiles: str) -> None:
        fp = self._fingerprint(canonical_smiles)
        with self._lock:
            at = self._position.get(registration_id)
            if at is None:
                self._position[registration_id] = len(self._ids)
                self._ids.append(registration_id)
                self._smiles.append(canonical_smiles)
                self._fps.append(fp)
            else:
                self._smiles[at], self._fps[at] = canonical_smiles, fp

    def search(self, canonical_smiles: str, top_k: int) -> list[Neighbour]:
        query = self._fingerprint(canonical_smiles)
        with self._lock:
            ids, smiles, fps = list(self._ids), list(self._smiles), list(self._fps)  # snapshot, scored outside the lock
        if top_k <= 0 or not fps:
            return []
        scores = DataStructs.BulkTanimotoSimilarity(query, fps)
        rounded = [min(1.0, round(score, 4)) for score in scores]
        best = heapq.nsmallest(top_k, range(len(ids)), key=lambda i: (-rounded[i], ids[i]))
        return [Neighbour(registration_id=ids[i], canonical_smiles=smiles[i], tanimoto=rounded[i]) for i in best]

    def __len__(self) -> int:
        return len(self._ids)
