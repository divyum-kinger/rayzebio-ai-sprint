"""All reads and writes of registry tables.

Functions take a Session; the caller (the registration service) owns the
transaction, so a parent, its form and the audit entry are saved together or
not at all. Rows go in as contract models and come out as contract models, so
the rest of the service never handles database rows directly.
"""

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Select, exists, func, select
from sqlalchemy.orm import Session, selectinload

from app.auth.rbac import Principal
from app.db.models import AuditRow, FormCounterionRow, FormRow, ParentRow
from app.schemas.common import CompoundSort, FormType
from app.schemas.compound import Compound, CompoundForm, FormComponents, FormIdentity, Metal, ParentStructure
from app.schemas.requests import ListCompoundsQuery
from app.schemas.results import CompoundPage


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def actor_name(principal: Principal) -> str:
    return principal.subject


# ----- Lookups -------------------------------------------------------------------------


def find_parent_by_canonical_smiles(session: Session, canonical_smiles: str) -> ParentRow | None:
    return session.scalars(select(ParentRow).where(ParentRow.canonical_smiles == canonical_smiles)).first()


def get_parent(session: Session, registration_id: str) -> ParentRow | None:
    return session.get(ParentRow, registration_id)


def find_form(session: Session, registration_id: str, components: FormComponents) -> FormRow | None:
    return session.scalars(
        select(FormRow).where(
            FormRow.registration_id == registration_id,
            FormRow.identity_key == components.comparison_key(),
        )
    ).first()


def find_base_form(session: Session, registration_id: str) -> FormRow | None:
    return session.scalars(
        select(FormRow).where(FormRow.registration_id == registration_id, FormRow.form_type == FormType.BASE)
    ).first()


def all_parent_keys(session: Session) -> list[tuple[str, str]]:
    """(registration_id, canonical_smiles) of every parent, for building the similarity index."""
    rows = session.execute(select(ParentRow.registration_id, ParentRow.canonical_smiles))
    return [(reg_id, smiles) for reg_id, smiles in rows]


def stereo_relatives(session: Session, parent: ParentRow) -> list[str]:
    """Other parents with the same structure apart from stereochemistry (computed at read time)."""
    return list(
        session.scalars(
            select(ParentRow.registration_id)
            .where(ParentRow.stereo_key == parent.stereo_key, ParentRow.registration_id != parent.registration_id)
            .order_by(ParentRow.registration_id)
        )
    )


# ----- Inserts (there are no update or delete functions, by design) ------------------------


def add_parent(
    session: Session, *, registration_id: str, parent: ParentStructure, stereo_key: str, actor: Principal
) -> ParentRow:
    row = ParentRow(
        registration_id=registration_id,
        canonical_smiles=parent.canonical_smiles,
        stereo_key=stereo_key,
        stereochemistry=parent.stereochemistry.model_dump(mode="json"),
        molecular_formula=parent.molecular_formula,
        molecular_weight=parent.molecular_weight,
        heavy_atom_count=parent.heavy_atom_count,
        created_at=utc_now(),
        created_by=actor_name(actor),
    )
    session.add(row)
    session.flush()  # send the INSERT now, so constraint errors surface here
    return row


def add_form(
    session: Session,
    *,
    form_id: str,
    registration_id: str,
    form_type: FormType,
    components: FormComponents,
    submitted_smiles: str | None,
    derived_from_form_id: str | None,
    actor: Principal,
) -> FormRow:
    row = FormRow(
        form_id=form_id,
        registration_id=registration_id,
        form_type=form_type.value,
        identity_key=components.comparison_key(),
        metal_element=components.metal.element.value if components.metal else None,
        metal_mass_number=components.metal.mass_number if components.metal else None,
        isotope_labels=[label.model_dump(mode="json") for label in components.isotope_labels],
        submitted_smiles=submitted_smiles,
        derived_from_form_id=derived_from_form_id,
        created_at=utc_now(),
        created_by=actor_name(actor),
    )
    row.counterions = [FormCounterionRow(code=code.value, count=n) for code, n in components.counterions.items()]
    session.add(row)
    session.flush()
    return row


@dataclass(frozen=True)
class AuditEntry:
    """who / what / when / old value / new value / reason (brief: audit trail)."""

    actor: Principal
    action: str
    reason: str
    request_id: str
    decision: str | None = None
    registration_id: str | None = None
    form_id: str | None = None
    old_value: dict[str, Any] | None = None
    new_value: dict[str, Any] | None = None


def add_audit(session: Session, entry: AuditEntry) -> AuditRow:
    row = AuditRow(
        occurred_at=utc_now(),
        actor_subject=entry.actor.subject,
        actor_role=entry.actor.role.value if entry.actor.role else "UNKNOWN",
        action=entry.action,
        decision=entry.decision,
        registration_id=entry.registration_id,
        form_id=entry.form_id,
        request_id=entry.request_id,
        old_value=entry.old_value,
        new_value=entry.new_value,
        reason=entry.reason,
    )
    session.add(row)
    session.flush()
    return row


# ----- Reading compounds -----------------------------------------------------------------


def _form_to_model(row: FormRow) -> CompoundForm:
    metal = Metal(element=row.metal_element, mass_number=row.metal_mass_number) if row.metal_element else None
    identity = FormIdentity(
        registration_id=row.registration_id,
        metal=metal,
        counterions={c.code: c.count for c in row.counterions},
        isotope_labels=row.isotope_labels,
    )
    return CompoundForm(
        form_id=row.form_id,
        form_type=row.form_type,
        identity=identity,
        submitted_smiles=row.submitted_smiles,
        derived_from_form_id=row.derived_from_form_id,
    )


def to_compound(session: Session, parent: ParentRow) -> Compound:
    # BASE first, then the other forms in the order they were registered.
    forms = sorted(parent.forms, key=lambda f: (f.form_type != FormType.BASE, f.seq))
    return Compound(
        registration_id=parent.registration_id,
        canonical_smiles=parent.canonical_smiles,
        stereochemistry=parent.stereochemistry,
        molecular_formula=parent.molecular_formula,
        molecular_weight=parent.molecular_weight,
        heavy_atom_count=parent.heavy_atom_count,
        stereo_relative_of=stereo_relatives(session, parent),
        forms=[_form_to_model(f) for f in forms],
    )


def _with_forms(statement: Select[tuple[ParentRow]]) -> Select[tuple[ParentRow]]:
    # Load forms and counterions in two extra queries, not one per compound.
    return statement.options(selectinload(ParentRow.forms).selectinload(FormRow.counterions))


def load_compound(session: Session, registration_id: str) -> Compound | None:
    statement = _with_forms(select(ParentRow).where(ParentRow.registration_id == registration_id))
    # populate_existing: refresh objects already in this session, so forms added a
    # moment ago in the same transaction are included.
    parent = session.scalars(statement.execution_options(populate_existing=True)).first()
    return to_compound(session, parent) if parent else None


_SORT_COLUMNS = {
    CompoundSort.REGISTRATION_ID: ParentRow.registration_id.asc(),
    CompoundSort.REGISTRATION_ID_DESC: ParentRow.registration_id.desc(),
    CompoundSort.MOLECULAR_WEIGHT: ParentRow.molecular_weight.asc(),
    CompoundSort.MOLECULAR_WEIGHT_DESC: ParentRow.molecular_weight.desc(),
}


def list_compounds(session: Session, query: ListCompoundsQuery) -> CompoundPage:
    """One page of compounds. A compound matches a form filter when any of its forms matches."""
    conditions = []
    if query.form_type is not None:
        conditions.append(
            exists().where(FormRow.registration_id == ParentRow.registration_id, FormRow.form_type == query.form_type)
        )
    if query.metal_element is not None:
        conditions.append(
            exists().where(
                FormRow.registration_id == ParentRow.registration_id, FormRow.metal_element == query.metal_element
            )
        )
    if query.counterion is not None:
        conditions.append(
            exists()
            .where(FormRow.registration_id == ParentRow.registration_id)
            .where(FormCounterionRow.form_id == FormRow.form_id, FormCounterionRow.code == query.counterion)
        )

    total = session.scalar(select(func.count()).select_from(ParentRow).where(*conditions)) or 0
    parents = session.scalars(
        _with_forms(
            select(ParentRow)
            .where(*conditions)
            # Ties broken by registration_id ascending (contract).
            .order_by(_SORT_COLUMNS[query.sort], ParentRow.registration_id.asc())
            .offset((query.page - 1) * query.page_size)
            .limit(query.page_size)
        )
    ).all()
    return CompoundPage(
        items=[to_compound(session, p) for p in parents],
        page=query.page,
        page_size=query.page_size,
        total_items=total,
        total_pages=math.ceil(total / query.page_size),
    )
