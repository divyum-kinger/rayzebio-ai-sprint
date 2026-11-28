"""POST /register: decisions, IDs, audit trail, override rules, transactions."""

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.chemistry.interface import ChemistryAnalysis
from app.db import repository as repo
from app.db.models import AuditRow, ParentRow
from app.main import create_app
from app.schemas.compound import Compound, FormComponents, ParentStructure
from app.schemas.results import ValidationIssue
from tests.conftest import BASE, auth
from tests.test_contract_models import FIXTURES, load

URL = f"{BASE}/register"


def fixture_data(name: str) -> dict[str, Any]:
    return load(FIXTURES / name)["data"]


F01 = fixture_data("01_register_new_parent.response.json")
F02 = fixture_data("02_register_duplicate.response.json")
F03 = fixture_data("03_register_new_salt_form.response.json")
F04 = fixture_data("04_register_new_labelled_form.response.json")
F05 = fixture_data("05_register_rejected.response.json")
T3 = load(FIXTURES / "scenarios" / "T3_dotatate_protonation.json")

ACETATE = next(f["submitted_smiles"] for f in F03["compound"]["forms"] if f["identity"]["counterions"] == {"ACETATE": 1})
ACETATE_REDRAWN = F02["submitted_smiles"]
TFA = F03["submitted_smiles"]
LU177_A = F04["submitted_smiles"]
LU177_B = T3["drawings"]["B"]["smiles"]
E_TAMOXIFEN = F01["submitted_smiles"]
INVALID = F05["submitted_smiles"]


def register(client: TestClient, smiles: str, role: str = "CHEMIST", **extra: Any) -> dict[str, Any]:
    response = client.post(URL, json={"smiles": smiles, **extra}, headers=auth(role))
    assert response.status_code == 200, response.text
    return response.json()


def audit_rows(app: FastAPI) -> list[AuditRow]:
    with app.state.session_factory() as session:
        return list(session.scalars(select(AuditRow).order_by(AuditRow.id)))


def form_shapes(compound: dict[str, Any]) -> list[tuple]:
    """Forms without IDs, to compare with a fixture registered under other IDs."""
    return [
        (
            f["form_type"],
            {k: v for k, v in f["identity"].items() if k != "registration_id"},
            f["submitted_smiles"],
            f["derived_from_form_id"] is not None,
        )
        for f in compound["forms"]
    ]


# ----- The fixture story, end to end through the API ---------------------------------------


def test_fixture_story_end_to_end(app: FastAPI, client: TestClient, assert_envelope, assert_matches_def) -> None:
    def step(smiles: str) -> dict[str, Any]:
        body = register(client, smiles)
        assert_envelope(body)
        assert_matches_def(body["data"], "RegistrationResult")
        return body["data"]

    first = step(ACETATE)
    assert (first["decision"], first["registration_id"]) == ("NEW_PARENT", "RZ-000001")
    assert first["reason"] == "No registered parent has this structure. Registered as new parent RZ-000001."
    assert [f["form_type"] for f in first["compound"]["forms"]] == ["BASE", "SALT"]  # BASE derived from the salt
    acetate_form = first["form_id"]

    redrawn = step(ACETATE_REDRAWN)  # fixture 02: same salt, other atom order
    assert (redrawn["decision"], redrawn["registration_id"], redrawn["form_id"]) == ("DUPLICATE", "RZ-000001", acetate_form)
    assert "differs from the stored one" in redrawn["reason"]

    again = step(ACETATE)  # brief: same submission twice gives the same ID
    assert (again["decision"], again["form_id"]) == ("DUPLICATE", acetate_form)
    assert "differs" not in again["reason"]

    tfa = step(TFA)
    assert (tfa["decision"], tfa["registration_id"]) == ("NEW_SALT_FORM", "RZ-000001")
    assert tfa["reason"] == F03["reason"].replace("RZ-000002", "RZ-000001")

    lu = step(LU177_A)
    assert (lu["decision"], lu["registration_id"]) == ("NEW_LABELLED_FORM", "RZ-000001")
    assert lu["warnings"] == F04["warnings"]

    lu_b = step(LU177_B)  # T3: other protonation, same form
    assert (lu_b["decision"], lu_b["form_id"]) == ("DUPLICATE", lu["form_id"])

    rejected = step(INVALID)
    assert rejected["decision"] == "REJECTED" and rejected["registration_id"] is None
    assert rejected["reason_code"] == "INVALID_STRUCTURE"

    tamoxifen = step(E_TAMOXIFEN)
    assert (tamoxifen["decision"], tamoxifen["registration_id"]) == ("NEW_PARENT", "RZ-000002")  # REJECTED used no ID

    # Final DOTATATE record has the same forms as Ansh's fixture 04 (IDs aside).
    assert form_shapes(lu_b["compound"]) == form_shapes(F04["compound"])
    assert lu_b["compound"]["canonical_smiles"] == F04["compound"]["canonical_smiles"]

    # Audit: exactly one entry per accepted registration (4), none for DUPLICATE/REJECTED.
    rows = audit_rows(app)
    assert [r.decision for r in rows] == ["NEW_PARENT", "NEW_SALT_FORM", "NEW_LABELLED_FORM", "NEW_PARENT"]
    assert all(r.action == "REGISTER" and r.actor_role == "CHEMIST" and r.actor_subject == "test-user" for r in rows)
    assert all(r.old_value is None and r.new_value and r.reason for r in rows)


def test_audit_entry_carries_request_id_and_created_forms(app: FastAPI, client: TestClient) -> None:
    client.post(URL, json={"smiles": ACETATE}, headers={**auth(), "X-Request-ID": "req-audit-1"})

    (row,) = audit_rows(app)
    assert row.request_id == "req-audit-1"
    assert row.registration_id == "RZ-000001"
    assert {f["form_type"] for f in row.new_value["created_forms"]} == {"SALT", "BASE"}
    assert row.new_value["parent"]["canonical_smiles"] == F03["compound"]["canonical_smiles"]


def test_rejected_and_duplicate_change_nothing(app: FastAPI, client: TestClient) -> None:
    register(client, ACETATE)
    register(client, ACETATE)
    register(client, INVALID)

    assert len(audit_rows(app)) == 1
    with app.state.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(ParentRow)) == 1


# ----- Decisions that need structures the mock does not know (fake engine) ---------------


class TableEngine:
    version = "table-1"

    def __init__(self, table: dict[str, ChemistryAnalysis]) -> None:
        self.table = table

    def analyse(self, smiles: str) -> ChemistryAnalysis:
        return self.table[smiles]


def base_analysis(smiles: str, parent: ParentStructure, stereo_key: str) -> ChemistryAnalysis:
    return ChemistryAnalysis(
        submitted_smiles=smiles, valid=True, parent=parent, form_type="BASE", stereo_key=stereo_key,
        form_components=FormComponents(metal=None, counterions={}, isotope_labels=[]),
    )


def test_stereoisomer_is_new_parent_flagged_as_relative(tmp_path) -> None:
    e_parent = ParentStructure.model_validate(Compound.model_validate(F01["compound"]).model_dump(include=set(ParentStructure.model_fields)))
    z_data = e_parent.model_dump(mode="json")
    z_data["canonical_smiles"] = z_data["canonical_smiles"].replace("CC/C(", "CC\\C(", 1)
    z_data["stereochemistry"]["double_bonds"][0]["label"] = "Z"
    z_parent = ParentStructure.model_validate(z_data)
    engine = TableEngine({"Z": base_analysis("Z", z_parent, "tamoxifen"), "E": base_analysis("E", e_parent, "tamoxifen")})
    settings_url = f"sqlite:///{tmp_path / 'stereo.db'}"
    client = TestClient(create_app(settings=_settings(settings_url), engine=engine))

    z = register(client, "Z")["data"]
    e = register(client, "E")["data"]

    assert (z["decision"], e["decision"]) == ("NEW_PARENT", "NEW_PARENT")  # never merged
    assert z["registration_id"] != e["registration_id"]
    assert e["reason"] == F01["reason"]  # "...stereoisomer of RZ-000001..." exactly as the fixture
    assert e["compound"]["stereo_relative_of"] == ["RZ-000001"]


def test_unknown_fragment_rejection_names_the_fragment(tmp_path) -> None:
    analysis = ChemistryAnalysis(
        submitted_smiles="CCO.[Ga+3]", valid=False,
        errors=[ValidationIssue(code="UNSUPPORTED_METAL", message="Metal Ga is not supported.", offending_fragments=["[Ga+3]"])],
    )
    client = TestClient(create_app(settings=_settings(f"sqlite:///{tmp_path / 'r.db'}"), engine=TableEngine({"CCO.[Ga+3]": analysis})))

    data = register(client, "CCO.[Ga+3]")["data"]

    assert (data["decision"], data["reason_code"], data["offending_fragments"]) == ("REJECTED", "UNSUPPORTED_METAL", ["[Ga+3]"])


def _settings(url: str):
    from app.config import get_settings

    return get_settings().model_copy(update={"database_url": url})


# ----- Transactions -------------------------------------------------------------------------


def test_failed_audit_write_rolls_back_the_whole_registration(app: FastAPI, monkeypatch) -> None:
    client = TestClient(app)

    def broken_audit(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("audit store unavailable")

    monkeypatch.setattr(repo, "add_audit", broken_audit)
    assert client.post(URL, json={"smiles": ACETATE}, headers=auth()).status_code == 500
    monkeypatch.undo()

    with app.state.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(ParentRow)) == 0  # nothing kept without an audit entry
    assert register(client, ACETATE)["data"]["registration_id"] == "RZ-000001"  # and no ID was used up


def test_race_with_another_registration_is_retried_as_duplicate(app: FastAPI, client: TestClient, monkeypatch) -> None:
    first = register(client, ACETATE)["data"]
    real_lookup = repo.find_parent_by_canonical_smiles
    calls = {"n": 0}

    def stale_lookup(session, smiles):  # first attempt "misses" the parent, as if registered a moment ago
        calls["n"] += 1
        return None if calls["n"] == 1 else real_lookup(session, smiles)

    monkeypatch.setattr(repo, "find_parent_by_canonical_smiles", stale_lookup)
    second = register(client, ACETATE)["data"]

    assert calls["n"] == 2
    assert (second["decision"], second["form_id"]) == ("DUPLICATE", first["form_id"])


# ----- Override rules (permission matrix rules 7 and 8) -------------------------------------


@pytest.mark.parametrize("role", ["CHEMIST", "VIEWER"])
def test_override_by_non_admin_is_403_and_writes_nothing(app: FastAPI, client: TestClient, role: str) -> None:
    response = client.post(URL, json={"smiles": ACETATE, "override": {"reason": "x"}}, headers=auth(role))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert audit_rows(app) == []


def override(client: TestClient, smiles: str, reason: str = "batch confirmed identical by QA"):
    return client.post(URL, json={"smiles": smiles, "override": {"reason": reason}}, headers=auth("REGISTRAR_ADMIN"))


def test_admin_override_of_duplicate_is_acknowledged_and_audited(
    app: FastAPI, client: TestClient, assert_envelope, assert_matches_def
) -> None:
    first = register(client, ACETATE)["data"]
    response = override(client, ACETATE_REDRAWN)

    assert response.status_code == 200
    body = response.json()
    assert_envelope(body)
    assert_matches_def(body["data"], "RegistrationResult")
    data = body["data"]
    # The duplicate decision stands: same IDs, nothing new created.
    assert (data["decision"], data["registration_id"], data["form_id"]) == (
        "DUPLICATE",
        first["registration_id"],
        first["form_id"],
    )
    assert data["override"] == {"reason": "batch confirmed identical by QA"}
    assert "override acknowledged" in data["reason"]
    assert data["compound"]["forms"] == first["compound"]["forms"]

    rows = audit_rows(app)
    assert [r.action for r in rows] == ["REGISTER", "OVERRIDE"]
    entry = rows[-1]
    assert (entry.actor_role, entry.decision, entry.reason) == ("REGISTRAR_ADMIN", "DUPLICATE", "batch confirmed identical by QA")
    assert (entry.registration_id, entry.form_id) == (first["registration_id"], first["form_id"])
    assert entry.request_id
    assert entry.old_value["decision"] == "DUPLICATE" and "override" not in entry.old_value
    assert entry.new_value["override"] == {"reason": "batch confirmed identical by QA"}


@pytest.mark.parametrize(
    ("setup", "smiles", "would_be"),
    [
        ([], ACETATE, "NEW_PARENT"),
        ([ACETATE], TFA, "NEW_SALT_FORM"),
        ([ACETATE], LU177_A, "NEW_LABELLED_FORM"),
    ],
    ids=["new-parent", "new-salt", "new-labelled"],
)
def test_override_on_non_duplicate_is_422_and_stores_nothing(
    app: FastAPI, client: TestClient, setup: list[str], smiles: str, would_be: str
) -> None:
    for s in setup:
        register(client, s)
    before = len(audit_rows(app))

    response = override(client, smiles)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert would_be in response.json()["error"]["message"]
    assert len(audit_rows(app)) == before
    # Rolled back: the structure is still unregistered, and no RZ number was used up.
    nxt = register(client, smiles)["data"]
    assert nxt["decision"] == would_be
    if would_be == "NEW_PARENT":
        assert nxt["registration_id"] == "RZ-000001"


def test_override_on_invalid_structure_is_422(app: FastAPI, client: TestClient) -> None:
    response = override(client, INVALID)
    assert response.status_code == 422
    assert "REJECTED" in response.json()["error"]["message"]
    assert audit_rows(app) == []


def test_override_without_reason_is_422(client: TestClient) -> None:
    response = client.post(URL, json={"smiles": ACETATE, "override": {"reason": ""}}, headers=auth("REGISTRAR_ADMIN"))
    assert response.status_code == 422


def test_admin_can_register_without_override(client: TestClient) -> None:
    assert register(client, ACETATE, role="REGISTRAR_ADMIN")["data"]["decision"] == "NEW_PARENT"


@pytest.mark.parametrize("body", [{}, {"smiles": ""}, {"smiles": "C", "extra": 1}], ids=["missing", "empty", "extra"])
def test_malformed_request_is_422(client: TestClient, body: dict) -> None:
    response = client.post(URL, json=body, headers=auth())
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
