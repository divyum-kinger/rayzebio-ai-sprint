"""Mock similarity index, used until Ansh's fingerprint index is plugged in.

NOT a chemical fingerprint. It compares canonical SMILES text as sets of
character trigrams and scores them with the Tanimoto (Jaccard) formula
|A and B| / |A or B|. Identical parents score 1.0; otherwise the numbers only
roughly track structural similarity. It exists so the endpoint, ranking, index
syncing and latency can be built and tested now.
"""

import heapq
import threading
from collections.abc import Iterable

from app.chemistry.interface import Neighbour


def _trigrams(smiles: str) -> frozenset[str]:
    padded = f"^^{smiles}$"
    return frozenset(padded[i : i + 3] for i in range(len(padded) - 2))


def _tanimoto(a: frozenset[str], b: frozenset[str]) -> float:
    union = len(a | b)
    return len(a & b) / union if union else 0.0


class MockSimilarityIndex:
    version = "mock-trigram"

    def __init__(self) -> None:
        self._entries: dict[str, tuple[str, frozenset[str]]] = {}
        self._lock = threading.Lock()  # requests run in parallel threads

    def rebuild(self, entries: Iterable[tuple[str, str]]) -> None:
        fresh = {reg_id: (smiles, _trigrams(smiles)) for reg_id, smiles in entries}
        with self._lock:
            self._entries = fresh

    def add(self, registration_id: str, canonical_smiles: str) -> None:
        with self._lock:
            self._entries[registration_id] = (canonical_smiles, _trigrams(canonical_smiles))

    def search(self, canonical_smiles: str, top_k: int) -> list[Neighbour]:
        query = _trigrams(canonical_smiles)
        with self._lock:
            snapshot = list(self._entries.items())
        scored = ((_tanimoto(query, fp), reg_id, smiles) for reg_id, (smiles, fp) in snapshot)
        # Highest score first; equal scores ordered by registration_id ascending.
        best = heapq.nsmallest(top_k, scored, key=lambda s: (-s[0], s[1]))
        return [Neighbour(registration_id=r, canonical_smiles=s, tanimoto=round(t, 4)) for t, r, s in best]

    def __len__(self) -> int:
        return len(self._entries)
