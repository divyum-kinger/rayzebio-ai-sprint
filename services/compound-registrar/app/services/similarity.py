"""POST /search/similarity workflow: standardise the query, then search the index."""

from app.chemistry.interface import ChemistryEngine, SimilarityIndex
from app.schemas.results import SimilarityHit, SimilarityResult


class InvalidQueryStructure(Exception):
    """The query cannot be standardised (contract: 422 INVALID_STRUCTURE, similarity only)."""


class SimilarityService:
    def __init__(self, engine: ChemistryEngine, index: SimilarityIndex) -> None:
        self._engine = engine
        self._index = index

    def search(self, smiles: str, top_k: int) -> SimilarityResult:
        analysis = self._engine.analyse(smiles)
        if not analysis.valid or analysis.parent is None:
            raise InvalidQueryStructure("; ".join(e.message for e in analysis.errors))
        # Search on the standardised parent, so a salt or labelled query finds its parent.
        neighbours = self._index.search(analysis.parent.canonical_smiles, top_k)
        return SimilarityResult(
            hits=[
                SimilarityHit(
                    rank=rank,
                    registration_id=n.registration_id,
                    canonical_smiles=n.canonical_smiles,
                    tanimoto=n.tanimoto,
                )
                for rank, n in enumerate(neighbours, start=1)
            ]
        )
