"""RdkitSimilarityIndex: Morgan r2 / 2048 bits / chirality, Tanimoto, ranking rules and thread safety."""

import threading

import pytest

pytest.importorskip("rdkit")

from fastapi.testclient import TestClient  # noqa: E402
from rdkit import Chem, DataStructs  # noqa: E402
from rdkit.Chem import rdFingerprintGenerator  # noqa: E402

from app.chemistry.interface import SimilarityIndex  # noqa: E402
from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine  # noqa: E402
from app.chemistry.rdkit_engine.similarity import RdkitSimilarityIndex  # noqa: E402
from app.main import create_app  # noqa: E402
from tests.conftest import BASE, auth  # noqa: E402
from tests.test_register import ACETATE, E_TAMOXIFEN, F03, LU177_B, TFA  # noqa: E402

ALANINE_L = "C[C@H](N)C(=O)O"
ALANINE_D = "C[C@@H](N)C(=O)O"
ENTRIES = [
    ("RZ-000001", ALANINE_L),
    ("RZ-000002", ALANINE_D),
    ("RZ-000003", "CC(N)C(=O)O"),
    ("RZ-000004", "C[C@H](O)C(=O)O"),
    ("RZ-000005", "CCCCCCCCCC"),
    ("RZ-000006", "c1ccccc1O"),
]


@pytest.fixture
def index() -> RdkitSimilarityIndex:
    idx = RdkitSimilarityIndex()
    idx.rebuild(ENTRIES)
    return idx


def reference_scores(query: str, entries: list[tuple[str, str]]) -> dict[str, float]:
    """The same maths written out directly with RDKit, for comparison."""
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=True)
    qfp = gen.GetFingerprint(Chem.MolFromSmiles(query))
    return {i: DataStructs.TanimotoSimilarity(qfp, gen.GetFingerprint(Chem.MolFromSmiles(s))) for i, s in entries}


# ===== interface ==========================================================================================


def test_index_satisfies_the_protocol_and_names_its_configuration() -> None:
    idx: SimilarityIndex = RdkitSimilarityIndex()
    assert idx.version == "morgan-r2-2048-chiral-tanimoto"
    assert len(idx) == 0


def test_empty_index_and_non_positive_top_k_return_nothing(index: RdkitSimilarityIndex) -> None:
    assert RdkitSimilarityIndex().search("CCO", 10) == []
    assert index.search(ALANINE_L, 0) == [] and index.search(ALANINE_L, -3) == []


def test_len_counts_distinct_registration_ids(index: RdkitSimilarityIndex) -> None:
    assert len(index) == len(ENTRIES)
    index.add("RZ-000001", "CCO")  # same ID again replaces
    assert len(index) == len(ENTRIES)


# ===== scores and ranking ==============================================================================


def test_identical_parent_scores_exactly_one_and_ranks_first(index: RdkitSimilarityIndex) -> None:
    hits = index.search(ALANINE_L, 10)
    assert (hits[0].registration_id, hits[0].tanimoto) == ("RZ-000001", 1.0)


def test_chirality_separates_a_stereoisomer_from_its_parent(index: RdkitSimilarityIndex) -> None:
    """Approved configuration: the enantiomer is close but not 1.0, so the exact parent is never outranked by it."""
    by_id = {h.registration_id: h.tanimoto for h in index.search(ALANINE_D, 10)}
    assert by_id["RZ-000002"] == 1.0 and by_id["RZ-000001"] < 1.0
    assert index.search(ALANINE_D, 1)[0].registration_id == "RZ-000002"
    assert index.search(ALANINE_L, 1)[0].registration_id == "RZ-000001"


def test_e_and_z_are_separated_too() -> None:
    idx = RdkitSimilarityIndex()
    idx.rebuild([("RZ-000001", "C/C=C/C"), ("RZ-000002", r"C/C=C\C")])
    assert idx.search(r"C/C=C\C", 2)[0].registration_id == "RZ-000002"
    assert {h.registration_id: h.tanimoto for h in idx.search("C/C=C/C", 2)}["RZ-000002"] < 1.0


def test_scores_match_a_direct_rdkit_computation(index: RdkitSimilarityIndex) -> None:
    expected = reference_scores("C[C@H](O)C(=O)O", ENTRIES)
    for hit in index.search("C[C@H](O)C(=O)O", 10):
        assert hit.tanimoto == pytest.approx(expected[hit.registration_id], abs=5e-5)


def test_hits_are_sorted_descending_rounded_to_four_places_and_capped_at_one(index: RdkitSimilarityIndex) -> None:
    hits = index.search("CC(N)C(=O)O", 10)
    scores = [h.tanimoto for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(0.0 <= s <= 1.0 and s == round(s, 4) for s in scores)


def test_ties_are_ordered_by_registration_id() -> None:
    idx = RdkitSimilarityIndex()
    idx.rebuild([("RZ-000003", "CCO"), ("RZ-000001", "CCO"), ("RZ-000002", "CCO")])
    assert [h.registration_id for h in idx.search("CCO", 10)] == ["RZ-000001", "RZ-000002", "RZ-000003"]


def test_top_k_limits_and_returns_the_best(index: RdkitSimilarityIndex) -> None:
    everything = index.search(ALANINE_L, 10)
    assert len(everything) == len(ENTRIES)
    assert index.search(ALANINE_L, 2) == everything[:2]


def test_search_is_deterministic(index: RdkitSimilarityIndex) -> None:
    assert index.search("CCN", 5) == index.search("CCN", 5)


def test_neighbour_carries_the_stored_canonical_smiles(index: RdkitSimilarityIndex) -> None:
    assert {h.registration_id: h.canonical_smiles for h in index.search("CCO", 10)}["RZ-000005"] == "CCCCCCCCCC"


# ===== contents ==============================================================================================


def test_rebuild_replaces_the_contents(index: RdkitSimilarityIndex) -> None:
    index.rebuild([("RZ-000009", "CCO")])
    assert len(index) == 1 and [h.registration_id for h in index.search("CCO", 10)] == ["RZ-000009"]


def test_add_makes_a_parent_searchable_and_replacing_updates_it(index: RdkitSimilarityIndex) -> None:
    index.add("RZ-000010", "CCCC")
    assert index.search("CCCC", 1)[0].registration_id == "RZ-000010"
    index.add("RZ-000010", "c1ccccc1")
    assert index.search("c1ccccc1", 1)[0].registration_id == "RZ-000010"
    assert index.search("CCCC", 1)[0].tanimoto < 1.0  # RZ-000010 no longer holds butane


@pytest.mark.parametrize("bad", ["", "C(", "not a smiles", "[Xx]"])
def test_unparseable_smiles_raise_value_error(bad: str, index: RdkitSimilarityIndex) -> None:
    with pytest.raises(ValueError):
        index.search(bad, 5)
    with pytest.raises(ValueError):
        index.add("RZ-000011", bad)
    with pytest.raises(ValueError):
        index.rebuild([("RZ-000012", bad)])


def test_failed_rebuild_leaves_the_old_contents(index: RdkitSimilarityIndex) -> None:
    with pytest.raises(ValueError):
        index.rebuild([("RZ-000012", "CCO"), ("RZ-000013", "C(")])
    assert len(index) == len(ENTRIES)


def test_concurrent_adds_and_searches_stay_consistent() -> None:
    idx = RdkitSimilarityIndex()
    idx.rebuild(ENTRIES)
    errors: list[BaseException] = []

    def writer(start: int) -> None:
        try:
            for i in range(start, start + 40):
                idx.add(f"RZ-{i:06d}", "C" * (i % 12 + 1))
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    def reader() -> None:
        try:
            for _ in range(40):
                hits = idx.search("CCCC", 5)
                scores = [h.tanimoto for h in hits]
                assert scores == sorted(scores, reverse=True)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=writer, args=(100 + 100 * n,)) for n in range(4)] + [
        threading.Thread(target=reader) for _ in range(4)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert len(idx) == len(ENTRIES) + 4 * 40


# ===== inside the real API ===================================================================================


@pytest.fixture
def rdkit_client(settings) -> TestClient:
    return TestClient(create_app(settings=settings, engine=RdkitChemistryEngine(), index=RdkitSimilarityIndex()))


def register(client: TestClient, smiles: str) -> dict:
    response = client.post(f"{BASE}/register", json={"smiles": smiles}, headers=auth("CHEMIST"))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def search(client: TestClient, smiles: str, **extra):
    return client.post(f"{BASE}/search/similarity", json={"smiles": smiles, **extra}, headers=auth("VIEWER"))


def test_salt_and_labelled_queries_find_their_parent_first(rdkit_client: TestClient, assert_envelope, assert_matches_def) -> None:
    register(rdkit_client, ACETATE)  # RZ-000001 DOTATATE
    register(rdkit_client, E_TAMOXIFEN)  # RZ-000002 tamoxifen
    for query in (TFA, LU177_B):
        response = search(rdkit_client, query)
        body = response.json()
        assert response.status_code == 200
        assert_envelope(body)
        assert_matches_def(body["data"], "SimilarityResult")
        hits = body["data"]["hits"]
        assert hits[0]["registration_id"] == "RZ-000001" and hits[0]["tanimoto"] == 1.0
        assert hits[0]["canonical_smiles"] == F03["compound"]["canonical_smiles"]
        assert hits[1]["tanimoto"] < 1.0


def test_stereoisomer_registered_first_does_not_outrank_the_exact_parent(rdkit_client: TestClient) -> None:
    first = register(rdkit_client, ALANINE_L)
    second = register(rdkit_client, ALANINE_D)
    assert first["registration_id"] != second["registration_id"]
    hits = search(rdkit_client, ALANINE_D).json()["data"]["hits"]
    assert hits[0]["registration_id"] == second["registration_id"] and hits[0]["tanimoto"] == 1.0
    assert hits[1]["registration_id"] == first["registration_id"] and hits[1]["tanimoto"] < 1.0


def test_index_is_refilled_from_the_database_on_restart(settings) -> None:
    first = TestClient(create_app(settings=settings, engine=RdkitChemistryEngine(), index=RdkitSimilarityIndex()))
    register(first, ALANINE_L)
    restarted = TestClient(create_app(settings=settings, engine=RdkitChemistryEngine(), index=RdkitSimilarityIndex()))
    assert search(restarted, ALANINE_L).json()["data"]["hits"][0]["tanimoto"] == 1.0
