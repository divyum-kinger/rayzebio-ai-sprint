"""Database layer: IDs, immutability, uniqueness, round-trip of the fixture registry, listing."""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import delete, inspect, text, update
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.auth.rbac import Principal, Role
from app.chemistry.mock_engine import _crude_stereo_key
from app.db import repository as repo
from app.db.database import init_database, make_engine, make_session_factory
from app.db.ids import make_form_id, next_registration_id
from app.db.models import AuditRow, FormRow, ParentRow
from app.schemas.common import FormType
from app.schemas.compound import Compound, FormComponents, ParentStructure
from app.schemas.requests import ListCompoundsQuery
from tests.test_contract_models import FIXTURES, load

ACTOR = Principal(subject="tester", role=Role.CHEMIST)
NAMESPACE = uuid.UUID("6f1c2a5e-8d3b-5f4a-9c7e-2b1d0a9e8f7c")


@pytest.fixture
def sessions(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    engine = make_engine(f"sqlite:///{tmp_path / 'repo.db'}")
    init_database(engine)
    yield make_session_factory(engine)
    engine.dispose()


def fixture_compound(name: str) -> Compound:
    return Compound.model_validate(load(FIXTURES / name)["data"]["compound"])


def seed_compound(session: Session, compound: Compound) -> None:
    """Insert a fixture compound exactly as recorded (same IDs), forms in a valid creation order."""
    parent = ParentStructure.model_validate(compound.model_dump(include=set(ParentStructure.model_fields)))
    repo.add_parent(
        session,
        registration_id=compound.registration_id,
        parent=parent,
        stereo_key=_crude_stereo_key(compound.canonical_smiles),
        actor=ACTOR,
    )
    # Submitted forms first; a derived BASE needs the form it was derived from to exist.
    for form in sorted(compound.forms, key=lambda f: f.derived_from_form_id is not None):
        repo.add_form(
            session,
            form_id=form.form_id,
            registration_id=compound.registration_id,
            form_type=form.form_type,
            components=FormComponents.model_validate(form.identity.model_dump(exclude={"registration_id"})),
            submitted_smiles=form.submitted_smiles,
            derived_from_form_id=form.derived_from_form_id,
            actor=ACTOR,
        )


def z_tamoxifen_from(e_tamoxifen: Compound) -> Compound:
    """Synthetic RZ-000001 for the stereo-relative test: same structure, other double-bond label."""
    data = e_tamoxifen.model_dump(mode="json")
    data["registration_id"] = "RZ-000001"
    data["canonical_smiles"] = data["canonical_smiles"].replace("CC/C(", "CC\\C(", 1)
    data["stereochemistry"]["double_bonds"][0]["label"] = "Z"
    data["stereo_relative_of"] = []
    base = data["forms"][0]
    base["form_id"] = "z-tamoxifen-base"
    base["identity"]["registration_id"] = "RZ-000001"
    return Compound.model_validate(data)


@pytest.fixture
def seeded(sessions: sessionmaker[Session]) -> sessionmaker[Session]:
    """The fixture registry: RZ-000001 (Z-tamoxifen, synthetic), RZ-000002 (DOTATATE, 4 forms), RZ-000003 (E)."""
    e_tamoxifen = fixture_compound("01_register_new_parent.response.json")
    with sessions.begin() as session:
        seed_compound(session, z_tamoxifen_from(e_tamoxifen))
        seed_compound(session, fixture_compound("04_register_new_labelled_form.response.json"))
        seed_compound(session, e_tamoxifen)
    return sessions


# ----- Registration IDs --------------------------------------------------------------------


def test_registration_ids_are_sequential_and_formatted(sessions: sessionmaker[Session]) -> None:
    with sessions.begin() as session:
        assert [next_registration_id(session) for _ in range(3)] == ["RZ-000001", "RZ-000002", "RZ-000003"]


def test_rolled_back_registration_does_not_use_up_an_id(sessions: sessionmaker[Session]) -> None:
    with sessions.begin() as session:
        assert next_registration_id(session) == "RZ-000001"
    session = sessions()
    with session.begin():
        assert next_registration_id(session) == "RZ-000002"
        session.rollback()  # e.g. the registration failed
    session.close()
    with sessions.begin() as session:
        assert next_registration_id(session) == "RZ-000002"


# ----- Form IDs ------------------------------------------------------------------------------


def test_form_id_is_deterministic_and_order_independent() -> None:
    a = FormComponents(metal=None, counterions={"TFA": 1, "ACETATE": 1}, isotope_labels=[])
    b = FormComponents(metal=None, counterions={"ACETATE": 1, "TFA": 1}, isotope_labels=[])
    assert make_form_id(NAMESPACE, "RZ-000002", a) == make_form_id(NAMESPACE, "RZ-000002", b)


def test_form_id_differs_by_parent_and_by_count() -> None:
    one = FormComponents(metal=None, counterions={"ACETATE": 1}, isotope_labels=[])
    two = FormComponents(metal=None, counterions={"ACETATE": 2}, isotope_labels=[])
    ids = {
        make_form_id(NAMESPACE, "RZ-000002", one),
        make_form_id(NAMESPACE, "RZ-000003", one),
        make_form_id(NAMESPACE, "RZ-000002", two),
    }
    assert len(ids) == 3


# ----- Immutability --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "statement",
    [
        update(ParentRow).values(molecular_formula="CHANGED"),
        delete(ParentRow),
        update(FormRow).values(submitted_smiles="CHANGED"),
        delete(FormRow),
        text("UPDATE form_counterions SET count = 99"),
        text("DELETE FROM form_counterions"),
    ],
    ids=["update-parent", "delete-parent", "update-form", "delete-form", "update-counterion", "delete-counterion"],
)
def test_registry_records_cannot_be_changed(seeded: sessionmaker[Session], statement) -> None:
    with pytest.raises(DBAPIError, match="immutable"), seeded.begin() as session:
        session.execute(statement)


def test_audit_entries_cannot_be_changed_or_deleted(sessions: sessionmaker[Session]) -> None:
    with sessions.begin() as session:
        repo.add_audit(session, repo.AuditEntry(actor=ACTOR, action="REGISTER", reason="r", request_id="req-1"))
    for statement in (update(AuditRow).values(reason="rewritten"), delete(AuditRow)):
        with pytest.raises(DBAPIError, match="immutable"), sessions.begin() as session:
            session.execute(statement)


# ----- Uniqueness and integrity ------------------------------------------------------------


def test_same_parent_structure_cannot_be_registered_twice(seeded: sessionmaker[Session]) -> None:
    existing = fixture_compound("04_register_new_labelled_form.response.json")
    parent = ParentStructure.model_validate(existing.model_dump(include=set(ParentStructure.model_fields)))
    with pytest.raises(IntegrityError), seeded.begin() as session:
        repo.add_parent(session, registration_id="RZ-000099", parent=parent, stereo_key="x", actor=ACTOR)


def test_same_form_identity_cannot_be_stored_twice(seeded: sessionmaker[Session]) -> None:
    tfa_again = FormComponents(metal=None, counterions={"TFA": 1}, isotope_labels=[])
    with pytest.raises(IntegrityError), seeded.begin() as session:
        repo.add_form(
            session, form_id="another-id", registration_id="RZ-000002", form_type=FormType.SALT,
            components=tfa_again, submitted_smiles="X", derived_from_form_id=None, actor=ACTOR,
        )


def test_form_needs_an_existing_parent(sessions: sessionmaker[Session]) -> None:
    with pytest.raises(IntegrityError), sessions.begin() as session:
        repo.add_form(
            session, form_id="orphan", registration_id="RZ-000404", form_type=FormType.BASE,
            components=FormComponents(metal=None, counterions={}, isotope_labels=[]),
            submitted_smiles="C", derived_from_form_id=None, actor=ACTOR,
        )


# ----- Reading back -----------------------------------------------------------------------


def test_fixture_compound_round_trips_through_the_database(seeded: sessionmaker[Session]) -> None:
    with seeded() as session:
        assert repo.load_compound(session, "RZ-000002") == fixture_compound(
            "04_register_new_labelled_form.response.json"
        )


def test_stereo_relatives_computed_at_read_time(seeded: sessionmaker[Session]) -> None:
    with seeded() as session:
        e_tamoxifen = repo.load_compound(session, "RZ-000003")
        z_tamoxifen = repo.load_compound(session, "RZ-000001")
    assert e_tamoxifen == fixture_compound("01_register_new_parent.response.json")  # includes [RZ-000001]
    assert z_tamoxifen is not None and z_tamoxifen.stereo_relative_of == ["RZ-000003"]


def test_lookups(seeded: sessionmaker[Session]) -> None:
    dotatate = fixture_compound("04_register_new_labelled_form.response.json")
    with seeded() as session:
        assert repo.find_parent_by_canonical_smiles(session, dotatate.canonical_smiles).registration_id == "RZ-000002"
        assert repo.find_parent_by_canonical_smiles(session, "CCO") is None
        tfa = FormComponents(metal=None, counterions={"TFA": 1}, isotope_labels=[])
        assert repo.find_form(session, "RZ-000002", tfa).form_id == "032f4e19-4bed-55f3-b3cc-b4a1282fbca9"
        assert repo.find_base_form(session, "RZ-000002").derived_from_form_id is not None
        assert repo.load_compound(session, "RZ-000404") is None


def test_audit_entry_has_all_six_items(sessions: sessionmaker[Session]) -> None:
    entry = repo.AuditEntry(
        actor=ACTOR, action="REGISTER", reason="New parent", request_id="req-9", decision="NEW_PARENT",
        registration_id="RZ-000001", form_id="f-1", old_value=None, new_value={"form_id": "f-1"},
    )
    with sessions.begin() as session:
        repo.add_audit(session, entry)
    with sessions() as session:
        row = session.query(AuditRow).one()
    assert (row.actor_subject, row.actor_role, row.action) == ("tester", "CHEMIST", "REGISTER")  # who, what
    assert row.occurred_at.endswith("+00:00")  # when, UTC
    assert row.old_value is None and row.new_value == {"form_id": "f-1"}  # old, new
    assert row.reason == "New parent" and row.request_id == "req-9"  # reason, correlation


# ----- Listing --------------------------------------------------------------------------------


def ids(page) -> list[str]:
    return [c.registration_id for c in page.items]


def test_list_default_order_and_pagination(seeded: sessionmaker[Session]) -> None:
    with seeded() as session:
        first = repo.list_compounds(session, ListCompoundsQuery(page_size=2))
        second = repo.list_compounds(session, ListCompoundsQuery(page=2, page_size=2))
        beyond = repo.list_compounds(session, ListCompoundsQuery(page=9, page_size=2))
    assert ids(first) == ["RZ-000001", "RZ-000002"] and first.total_items == 3 and first.total_pages == 2
    assert ids(second) == ["RZ-000003"]
    assert ids(beyond) == [] and beyond.total_items == 3  # past the end: empty page, not an error


def test_list_sort_by_weight_desc_with_id_tie_break(seeded: sessionmaker[Session]) -> None:
    with seeded() as session:
        page = repo.list_compounds(session, ListCompoundsQuery(sort="-molecular_weight"))
    # DOTATATE is heaviest; the two tamoxifens weigh the same, so registration_id decides.
    assert ids(page) == ["RZ-000002", "RZ-000001", "RZ-000003"]


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        ({"form_type": "SALT"}, ["RZ-000002"]),
        ({"form_type": "BASE"}, ["RZ-000001", "RZ-000002", "RZ-000003"]),
        ({"metal_element": "Lu"}, ["RZ-000002"]),
        ({"metal_element": "Ac"}, []),
        ({"counterion": "TFA"}, ["RZ-000002"]),
        ({"counterion": "FORMATE"}, []),
    ],
)
def test_list_filters(seeded: sessionmaker[Session], filters: dict, expected: list[str]) -> None:
    with seeded() as session:
        page = repo.list_compounds(session, ListCompoundsQuery(**filters))
    assert ids(page) == expected
    assert page.total_items == len(expected)


# ----- Startup ----------------------------------------------------------------------------


def test_app_startup_creates_tables_and_triggers(app) -> None:
    inspector = inspect(app.state.db_engine)
    assert {"parents", "forms", "form_counterions", "audit_log", "id_counters"} <= set(inspector.get_table_names())
    with app.state.db_engine.connect() as conn:
        triggers = conn.execute(text("SELECT name FROM sqlite_master WHERE type = 'trigger'")).scalars().all()
    assert len(triggers) == 8  # UPDATE + DELETE on 4 tables
