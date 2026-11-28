"""Registration IDs and form IDs."""

import uuid

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db.database import REGISTRATION_COUNTER
from app.db.models import IdCounterRow
from app.schemas.compound import FormComponents

MAX_REGISTRATION_NUMBER = 999_999


def next_registration_id(session: Session) -> str:
    """Issue the next RZ-NNNNNN inside the caller's transaction.

    The counter is incremented in the same transaction as the new parent row, so:
    - if the registration fails and rolls back, the number is not used up;
    - two requests can never get the same number (SQLite allows one writer at a time).
    """
    number = session.execute(
        update(IdCounterRow)
        .where(IdCounterRow.name == REGISTRATION_COUNTER)
        .values(last_value=IdCounterRow.last_value + 1)
        .returning(IdCounterRow.last_value)
    ).scalar_one()
    if number > MAX_REGISTRATION_NUMBER:
        raise RuntimeError("Registration ID space RZ-000001..RZ-999999 is exhausted.")
    return f"RZ-{number:06d}"


def make_form_id(namespace: uuid.UUID, registration_id: str, components: FormComponents) -> str:
    """Deterministic form ID: the same form identity always gives the same form_id.

    UUIDv5 of (registration ID + order-independent components). The namespace is a
    setting because it must match the one used for the contract fixtures (pending Ansh).
    """
    return str(uuid.uuid5(namespace, f"{registration_id}|{components.comparison_key()}"))
