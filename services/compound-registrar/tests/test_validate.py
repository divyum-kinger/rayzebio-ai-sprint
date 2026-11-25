"""API tests for POST /validate. Auth (401/403) tests are added with JWT in the next step."""

import logging

import pytest
from fastapi.testclient import TestClient

from app.chemistry.interface import ChemistryAnalysis
from app.main import create_app
from app.schemas.results import ValidationIssue
from tests.conftest import BASE, auth
from tests.test_contract_models import FIXTURES, load

URL = f"{BASE}/validate"


class RecordingEngine:
    """Fake engine: returns a fixed answer and remembers what it was asked."""

    version = "fake-1"

    def __init__(self, answer: ChemistryAnalysis) -> None:
        self.answer = answer
        self.calls: list[str] = []

    def analyse(self, smiles: str) -> ChemistryAnalysis:
        self.calls.append(smiles)
        return self.answer


INVALID = ChemistryAnalysis(
    submitted_smiles="C(C)(C)(C)(C)C",
    valid=False,
    errors=[ValidationIssue(code="INVALID_STRUCTURE", message="bad valence", offending_fragments=[])],
)


# ----- With the mock engine (real fixture data), end to end through the API ----------


def test_valid_fixture_structure_end_to_end(client: TestClient, assert_envelope, assert_matches_def) -> None:
    fixture = load(FIXTURES / "03_register_new_salt_form.response.json")["data"]

    response = client.post(URL, json={"smiles": fixture["submitted_smiles"]}, headers=auth())

    assert response.status_code == 200
    body = response.json()
    assert_envelope(body)
    assert_matches_def(body["data"], "ValidationResult")
    data = body["data"]
    assert data["valid"] is True
    assert data["submitted_smiles"] == fixture["submitted_smiles"]
    assert data["parent"]["canonical_smiles"] == fixture["compound"]["canonical_smiles"]
    assert data["parent"]["molecular_formula"] == fixture["compound"]["molecular_formula"]
    assert data["form_components"] == {"metal": None, "counterions": {"TFA": 1}, "isotope_labels": []}
    assert data["errors"] == []


def test_invalid_structure_is_200_with_valid_false(client: TestClient, assert_envelope, assert_matches_def) -> None:
    response = client.post(URL, json={"smiles": "C(C)(C)(C)(C)C"}, headers=auth())

    assert response.status_code == 200  # a chemistry rejection is NOT an API error
    body = response.json()
    assert_envelope(body)
    assert_matches_def(body["data"], "ValidationResult")
    assert body["success"] is True
    assert body["data"]["valid"] is False
    assert body["data"]["parent"] is None
    assert body["data"]["errors"][0]["code"] == "INVALID_STRUCTURE"


def test_model_version_reports_engine_version(client: TestClient) -> None:
    response = client.post(URL, json={"smiles": "C(C)(C)(C)(C)C"}, headers=auth())
    assert response.json()["meta"]["model_version"] == "compound-registrar-0.1.0+mock"


# ----- With a fake engine: API behaviour independent of chemistry ---------------------


def test_submitted_smiles_passed_to_engine_unchanged() -> None:
    engine = RecordingEngine(INVALID)
    client = TestClient(create_app(engine=engine))

    client.post(URL, json={"smiles": "  C(C)(C)(C)(C)C "}, headers=auth())

    assert engine.calls == ["  C(C)(C)(C)(C)C "]  # the API never edits the structure


@pytest.mark.parametrize(
    "body",
    [{}, {"smiles": ""}, {"smiles": 42}, {"smiles": None}, {"smiles": "C", "unexpected": 1}],
    ids=["missing", "empty", "number", "null", "extra-field"],
)
def test_malformed_request_is_422_and_engine_not_called(body: dict, assert_envelope) -> None:
    engine = RecordingEngine(INVALID)
    client = TestClient(create_app(engine=engine))

    response = client.post(URL, json=body, headers=auth())

    assert response.status_code == 422
    assert_envelope(response.json())
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert engine.calls == []


def test_structure_is_not_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    client = TestClient(create_app(engine=RecordingEngine(INVALID)))

    client.post(URL, json={"smiles": "C(C)(C)(C)(C)C"}, headers=auth())

    assert any(r.getMessage() == "structure validated" for r in caplog.records)
    assert all("C(C)(C)(C)(C)C" not in (r.getMessage() + str(getattr(r, "fields", ""))) for r in caplog.records)


def test_engine_crash_is_500_without_details(assert_envelope) -> None:
    class BrokenEngine:
        version = "broken"

        def analyse(self, smiles: str) -> ChemistryAnalysis:
            raise RuntimeError("rdkit exploded at line 42")

    client = TestClient(create_app(engine=BrokenEngine()))

    response = client.post(URL, json={"smiles": "C"}, headers=auth())

    assert response.status_code == 500
    assert_envelope(response.json())
    assert "rdkit exploded" not in response.text


def test_validate_is_documented_in_openapi(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    assert "post" in spec["paths"][URL]
