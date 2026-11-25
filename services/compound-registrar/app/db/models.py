"""Database tables.

parents          one row per registered parent (RZ-NNNNNN)
forms            BASE / SALT / LABELLED forms of a parent
form_counterions counterion code + count per form (separate table so it can be filtered)
audit_log        who / what / when / old / new / reason for every registration and override
id_counters      last issued registration number

parents, forms, form_counterions and audit_log are append-only: SQLite triggers
(database.py) reject every UPDATE and DELETE on them.
"""

from typing import Any

from sqlalchemy import JSON, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ParentRow(Base):
    __tablename__ = "parents"

    registration_id: Mapped[str] = mapped_column(String(9), primary_key=True)
    # Canonical isomeric SMILES of the neutral parent: the parent identity key.
    canonical_smiles: Mapped[str] = mapped_column(Text, unique=True)
    # Same parent without stereochemistry: finds stereo relatives (never merged).
    stereo_key: Mapped[str] = mapped_column(Text, index=True)
    stereochemistry: Mapped[dict[str, Any]] = mapped_column(JSON)
    molecular_formula: Mapped[str] = mapped_column(Text)
    molecular_weight: Mapped[float]
    heavy_atom_count: Mapped[int]
    created_at: Mapped[str] = mapped_column(String(32))  # UTC ISO 8601
    created_by: Mapped[str] = mapped_column(Text)

    forms: Mapped[list["FormRow"]] = relationship(back_populates="parent", order_by="FormRow.seq")


class FormRow(Base):
    __tablename__ = "forms"
    __table_args__ = (
        # One record per form identity within a parent (contract: FormIdentity).
        UniqueConstraint("registration_id", "identity_key", name="uq_form_identity"),
    )

    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # creation order
    form_id: Mapped[str] = mapped_column(String(64), unique=True)
    registration_id: Mapped[str] = mapped_column(ForeignKey("parents.registration_id"), index=True)
    form_type: Mapped[str] = mapped_column(String(16))
    # Order-independent text of the normalised components (FormComponents.comparison_key()).
    identity_key: Mapped[str] = mapped_column(Text)
    metal_element: Mapped[str | None] = mapped_column(String(2), index=True)
    metal_mass_number: Mapped[int | None]
    isotope_labels: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    submitted_smiles: Mapped[str | None] = mapped_column(Text)  # display only, never changed
    derived_from_form_id: Mapped[str | None] = mapped_column(ForeignKey("forms.form_id"))
    created_at: Mapped[str] = mapped_column(String(32))
    created_by: Mapped[str] = mapped_column(Text)

    parent: Mapped[ParentRow] = relationship(back_populates="forms")
    counterions: Mapped[list["FormCounterionRow"]] = relationship(order_by="FormCounterionRow.code")


class FormCounterionRow(Base):
    __tablename__ = "form_counterions"

    form_id: Mapped[str] = mapped_column(ForeignKey("forms.form_id"), primary_key=True)
    code: Mapped[str] = mapped_column(String(16), primary_key=True, index=True)
    count: Mapped[int]


class AuditRow(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    occurred_at: Mapped[str] = mapped_column(String(32))  # when (UTC)
    actor_subject: Mapped[str] = mapped_column(Text)  # who
    actor_role: Mapped[str] = mapped_column(String(32))
    action: Mapped[str] = mapped_column(String(32))  # what: REGISTER / OVERRIDE
    decision: Mapped[str | None] = mapped_column(String(32))
    registration_id: Mapped[str | None] = mapped_column(String(9), index=True)
    form_id: Mapped[str | None] = mapped_column(String(64))
    request_id: Mapped[str] = mapped_column(String(128))
    old_value: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    new_value: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    reason: Mapped[str] = mapped_column(Text)


class IdCounterRow(Base):
    __tablename__ = "id_counters"

    name: Mapped[str] = mapped_column(String(32), primary_key=True)
    last_value: Mapped[int]


IMMUTABLE_TABLES = ("parents", "forms", "form_counterions", "audit_log")
