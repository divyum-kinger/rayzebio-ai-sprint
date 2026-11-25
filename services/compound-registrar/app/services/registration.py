"""POST /register workflow: analyse -> look up -> decide -> store -> audit, in one transaction.

Who decides what:
- Chemistry (Ansh's engine): is the structure valid, what is its parent, what are
  its form components and form type. The service never second-guesses these.
- This module: applies the brief's registration table to the registry state:

    invalid structure                         -> REJECTED (no ID, nothing stored)
    parent unknown                            -> NEW_PARENT (new RZ ID; stereoisomers are new parents)
    parent known, form identity known         -> DUPLICATE (existing IDs returned)
    parent known, new SALT identity           -> NEW_SALT_FORM
    parent known, new LABELLED identity       -> NEW_LABELLED_FORM

  Proposed; to be confirmed with Ansh (docs/compound-registrar/chemistry-engine-interface.md, part 2).
"""

import logging
import uuid
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.auth.rbac import Principal
from app.chemistry.interface import ChemistryAnalysis, ChemistryEngine, SimilarityIndex
from app.db import repository as repo
from app.db.ids import make_form_id, next_registration_id
from app.db.models import FormRow
from app.schemas.common import Decision, FormType
from app.schemas.compound import Compound, FormComponents
from app.schemas.results import RegistrationResult

logger = logging.getLogger(__name__)

AUDIT_ACTION_REGISTER = "REGISTER"
_MAX_ATTEMPTS = 2


def describe_components(components: FormComponents) -> str:
    """Human-readable components, e.g. 'counterions TFA x1' or 'metal Lu-177' (fixture wording)."""
    parts = []
    if components.metal is not None:
        mass = components.metal.mass_number
        parts.append(f"metal {components.metal.element.value}-{mass}" if mass else f"metal {components.metal.element.value} (natural)")
    if components.counterions:
        parts.append("counterions " + ", ".join(f"{code.value} x{n}" for code, n in sorted(components.counterions.items())))
    if components.isotope_labels:
        parts.append(
            "isotope labels " + ", ".join(f"{label.mass_number}{label.element} x{label.count}" for label in components.isotope_labels)
        )
    return "; ".join(parts) if parts else "no counterions, metals or isotope labels"


class RegistrationService:
    def __init__(
        self,
        engine: ChemistryEngine,
        session_factory: sessionmaker[Session],
        form_id_namespace: uuid.UUID,
        index: SimilarityIndex | None = None,
    ) -> None:
        self._engine = engine
        self._sessions = session_factory
        self._namespace = form_id_namespace
        self._index = index

    def register(self, smiles: str, actor: Principal, request_id: str) -> RegistrationResult:
        analysis = self._engine.analyse(smiles)
        if not analysis.valid:
            return self._rejected(analysis)

        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                # One transaction: ID counter, parent, forms and audit entry are all
                # saved together, or (on any error) none of them are.
                with self._sessions.begin() as session:
                    result = self._register_valid(session, analysis, actor, request_id)
                break
            except IntegrityError:
                # Another request registered the same parent/form a moment earlier.
                # Re-run against the now-updated registry; it becomes a DUPLICATE or a new form.
                if attempt == _MAX_ATTEMPTS:
                    raise
                logger.warning("registration conflict, retrying", extra={"fields": {"attempt": attempt}})

        # Only after the commit succeeded: a rolled-back parent must never be searchable.
        if result.decision == Decision.NEW_PARENT and result.compound is not None and self._index is not None:
            self._index.add(result.compound.registration_id, result.compound.canonical_smiles)
        return result

    # ----- decisions ------------------------------------------------------------------------

    @staticmethod
    def _rejected(analysis: ChemistryAnalysis) -> RegistrationResult:
        first = analysis.errors[0]
        fragments = [f for issue in analysis.errors for f in issue.offending_fragments]
        return RegistrationResult(
            decision=Decision.REJECTED,
            submitted_smiles=analysis.submitted_smiles,
            registration_id=None,
            form_id=None,
            reason="; ".join(issue.message for issue in analysis.errors),
            reason_code=first.code,
            offending_fragments=list(dict.fromkeys(fragments)),  # de-duplicated, order kept
            warnings=analysis.warnings,
            compound=None,
        )

    def _register_valid(
        self, session: Session, analysis: ChemistryAnalysis, actor: Principal, request_id: str
    ) -> RegistrationResult:
        assert analysis.parent and analysis.form_components and analysis.form_type and analysis.stereo_key
        parent_row = repo.find_parent_by_canonical_smiles(session, analysis.parent.canonical_smiles)
        if parent_row is None:
            return self._new_parent(session, analysis, actor, request_id)

        registration_id = parent_row.registration_id
        components = analysis.form_components
        existing = repo.find_form(session, registration_id, components)
        if existing is not None:
            return self._duplicate(session, analysis, existing)

        decision = {FormType.SALT: Decision.NEW_SALT_FORM, FormType.LABELLED: Decision.NEW_LABELLED_FORM}.get(
            analysis.form_type
        )
        if decision is None:
            # A BASE identity always exists for a known parent, so it is always a DUPLICATE above.
            raise RuntimeError("Known parent without a BASE form: registry is inconsistent.")

        form = self._add_form(session, registration_id, analysis.form_type, components, analysis.submitted_smiles, None, actor)
        kind = "salt" if decision == Decision.NEW_SALT_FORM else "labelled"
        reason = (
            f"Parent matches {registration_id}; {describe_components(components)} is not yet registered "
            f"for this parent. Registered as a new {kind} form."
        )
        compound = self._load(session, registration_id)
        self._audit(session, actor, request_id, decision, compound, form, [form], reason)
        return self._accepted(analysis, decision, compound, form.form_id, reason)

    def _new_parent(
        self, session: Session, analysis: ChemistryAnalysis, actor: Principal, request_id: str
    ) -> RegistrationResult:
        assert analysis.parent and analysis.form_components and analysis.form_type and analysis.stereo_key
        registration_id = next_registration_id(session)
        parent_row = repo.add_parent(
            session, registration_id=registration_id, parent=analysis.parent, stereo_key=analysis.stereo_key, actor=actor
        )
        submitted = self._add_form(
            session, registration_id, analysis.form_type, analysis.form_components, analysis.submitted_smiles, None, actor
        )
        created = [submitted]
        if analysis.form_type != FormType.BASE:
            # Every parent has exactly one BASE. When the first submission is a salt or
            # labelled form, the BASE is derived from it (submitted_smiles null), never invented.
            empty = FormComponents(metal=None, counterions={}, isotope_labels=[])
            created.append(self._add_form(session, registration_id, FormType.BASE, empty, None, submitted.form_id, actor))

        relatives = repo.stereo_relatives(session, parent_row)
        reason = "No registered parent has this structure."
        if relatives:
            ids = ", ".join(relatives)
            reason += f" It is a stereoisomer of {ids}, so it is registered as a new parent flagged as a stereo relative of {ids}."
        else:
            reason += f" Registered as new parent {registration_id}."
        compound = self._load(session, registration_id)
        self._audit(session, actor, request_id, Decision.NEW_PARENT, compound, submitted, created, reason)
        return self._accepted(analysis, Decision.NEW_PARENT, compound, submitted.form_id, reason)

    def _duplicate(self, session: Session, analysis: ChemistryAnalysis, existing: FormRow) -> RegistrationResult:
        assert analysis.form_components
        reason = (
            f"Matches an existing form of {existing.registration_id} ({describe_components(analysis.form_components)}) "
            "on normalised components."
        )
        if existing.submitted_smiles != analysis.submitted_smiles:
            reason += " The submitted SMILES differs from the stored one but is not used for identity."
        reason += " Existing record returned."
        # Nothing is created, so nothing is audited (audit-requirements.md, open point 1).
        compound = self._load(session, existing.registration_id)
        return self._accepted(analysis, Decision.DUPLICATE, compound, existing.form_id, reason)

    # ----- helpers --------------------------------------------------------------------------

    def _add_form(
        self,
        session: Session,
        registration_id: str,
        form_type: FormType,
        components: FormComponents,
        submitted_smiles: str | None,
        derived_from: str | None,
        actor: Principal,
    ) -> FormRow:
        return repo.add_form(
            session,
            form_id=make_form_id(self._namespace, registration_id, components),
            registration_id=registration_id,
            form_type=form_type,
            components=components,
            submitted_smiles=submitted_smiles,
            derived_from_form_id=derived_from,
            actor=actor,
        )

    @staticmethod
    def _load(session: Session, registration_id: str) -> Compound:
        compound = repo.load_compound(session, registration_id)
        assert compound is not None
        return compound

    @staticmethod
    def _accepted(
        analysis: ChemistryAnalysis, decision: Decision, compound: Compound, form_id: str, reason: str
    ) -> RegistrationResult:
        return RegistrationResult(
            decision=decision,
            submitted_smiles=analysis.submitted_smiles,
            registration_id=compound.registration_id,
            form_id=form_id,
            reason=reason,
            reason_code=None,
            offending_fragments=[],
            warnings=analysis.warnings,
            compound=compound,
        )

    @staticmethod
    def _audit(
        session: Session,
        actor: Principal,
        request_id: str,
        decision: Decision,
        compound: Compound,
        form: FormRow,
        created_forms: list[FormRow],
        reason: str,
    ) -> None:
        """One audit entry per registration. Old value is None: a new record was created."""
        created_ids = {f.form_id for f in created_forms}
        new_value: dict[str, Any] = {
            "registration_id": compound.registration_id,
            "form_id": form.form_id,
            "created_forms": [f.model_dump(mode="json") for f in compound.forms if f.form_id in created_ids],
        }
        if decision == Decision.NEW_PARENT:
            new_value["parent"] = compound.model_dump(mode="json", exclude={"forms", "stereo_relative_of"})
        repo.add_audit(
            session,
            repo.AuditEntry(
                actor=actor,
                action=AUDIT_ACTION_REGISTER,
                reason=reason,
                request_id=request_id,
                decision=decision.value,
                registration_id=compound.registration_id,
                form_id=form.form_id,
                old_value=None,
                new_value=new_value,
            ),
        )
