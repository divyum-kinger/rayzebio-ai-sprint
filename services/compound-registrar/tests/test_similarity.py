"""POST /search/similarity, the mock index, index syncing and latency."""

import random
import statistics
import time
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.chemistry.mock_similarity import MockSimilarityIndex
from app.db import repository as repo
from app.main import create_app
from tests.conftest import BASE, auth
from tests.test_register import ACETATE, E_TAMOXIFEN, F03, INVALID, LU177_B, TFA, register

URL = f"{BASE}/search/similarity"
DOTATATE_PARENT = F03["compound"]["canonical_smiles"]


def search(client: TestClient, smiles: str, role: str = "VIEWER", **extra: Any):
    return client.post(URL, json={"smiles": smiles, **extra}, headers=auth(role))


@pytest.fixture
def registry(client: TestClient) -> None:
    register(client, ACETATE)  # RZ-000001 DOTATATE
    register(client, E_TAMOXIFEN)  # RZ-000002 tamoxifen


# ----- Endpoint ------------------------------------------------------------------------------


def test_salt_query_finds_its_parent_first(client: TestClient, registry: None, assert_envelope, assert_matches_def) -> None:
    response = search(client, TFA)  # TFA salt of DOTATATE, a form never registered

    assert response.status_code == 200
    body = response.json()
    assert_envelope(body)
    assert_matches_def(body["data"], "SimilarityResult")
    hits = body["data"]["hits"]
    assert [h["registration_id"] for h in hits] == ["RZ-000001", "RZ-000002"]
    assert hits[0] == {"rank": 1, "registration_id": "RZ-000001", "canonical_smiles": DOTATATE_PARENT, "tanimoto": 1.0}
    assert hits[1]["rank"] == 2 and hits[1]["tanimoto"] < 1.0


def test_labelled_query_also_finds_parent(client: TestClient, registry: None) -> None:
    assert search(client, LU177_B).json()["data"]["hits"][0]["registration_id"] == "RZ-000001"


def test_top_k_limits_hits(client: TestClient, registry: None) -> None:
    assert len(search(client, TFA, top_k=1).json()["data"]["hits"]) == 1


def test_empty_registry_gives_no_hits(client: TestClient) -> None:
    response = search(client, TFA)
    assert response.status_code == 200 and response.json()["data"]["hits"] == []


@pytest.mark.parametrize("query", [INVALID, "CCO"], ids=["bad-valence", "unknown-to-mock"])
def test_unusable_query_is_422_invalid_structure(client: TestClient, query: str, assert_envelope) -> None:
    response = search(client, query)

    assert response.status_code == 422
    assert_envelope(response.json())
    assert response.json()["error"]["code"] == "INVALID_STRUCTURE"


@pytest.mark.parametrize("top_k", [0, 101, "5", 2.5])
def test_bad_top_k_is_422_validation_error(client: TestClient, top_k: Any) -> None:
    response = search(client, TFA, top_k=top_k)
    assert response.status_code == 422 and response.json()["error"]["code"] == "VALIDATION_ERROR"


# ----- Keeping the index in step with the database ---------------------------------------------


def test_new_parent_is_searchable_immediately(client: TestClient) -> None:
    assert search(client, TFA).json()["data"]["hits"] == []
    register(client, ACETATE)
    assert search(client, TFA).json()["data"]["hits"][0]["registration_id"] == "RZ-000001"


def test_index_is_rebuilt_from_database_on_restart(settings) -> None:
    register(TestClient(create_app(settings=settings)), ACETATE)

    restarted = TestClient(create_app(settings=settings))  # same database file, fresh in-memory index

    assert search(restarted, TFA).json()["data"]["hits"][0]["registration_id"] == "RZ-000001"


def test_rolled_back_registration_is_not_searchable(app: FastAPI, monkeypatch) -> None:
    client = TestClient(app)
    monkeypatch.setattr(repo, "add_audit", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("audit down")))

    assert client.post(f"{BASE}/register", json={"smiles": ACETATE}, headers=auth()).status_code == 500
    assert len(app.state.index) == 0


# ----- Mock index -----------------------------------------------------------------------------


def test_mock_index_ranks_and_breaks_ties_by_id() -> None:
    index = MockSimilarityIndex()
    index.rebuild([("RZ-000003", "CCCC"), ("RZ-000001", "CCCC"), ("RZ-000002", "c1ccccc1")])

    hits = index.search("CCCC", top_k=3)

    assert [(h.registration_id, h.tanimoto) for h in hits[:2]] == [("RZ-000001", 1.0), ("RZ-000003", 1.0)]
    assert hits[2].registration_id == "RZ-000002" and hits[2].tanimoto < 1.0


def test_similarity_p95_under_500ms_on_10000_compounds() -> None:
    """Brief acceptance criterion, measured on the mock index (re-run with Ansh's index)."""
    rng = random.Random(42)  # reproducible synthetic SMILES-like strings
    alphabet = "CCCCNNOOc1()=[]Fl"
    entries = [(f"RZ-{i:06d}", "".join(rng.choices(alphabet, k=rng.randint(20, 80)))) for i in range(1, 10_001)]
    index = MockSimilarityIndex()
    index.rebuild(entries)

    timings = []
    for _, query in rng.sample(entries, 50):
        start = time.perf_counter()
        index.search(query, top_k=10)
        timings.append((time.perf_counter() - start) * 1000)

    p95 = statistics.quantiles(timings, n=20)[18]
    assert len(index) == 10_000
    assert p95 < 500, f"p95 {p95:.1f} ms"
