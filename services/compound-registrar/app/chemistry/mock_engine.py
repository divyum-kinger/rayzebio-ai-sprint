"""Mock chemistry engine, used until Ansh's RDKit engine is plugged in.

It does NOT do chemistry. It answers only for the structures that appear in
the shared contract fixtures, by replaying the results Ansh recorded there.
Any other structure gets valid=False with a message saying the mock does not
know it, so nobody mistakes mock output for a real chemistry decision.
"""

import json
import logging
import re
from pathlib import Path
from typing import Any

from app.chemistry.interface import ChemistryAnalysis
from app.schemas.common import RejectionReasonCode
from app.schemas.compound import Compound, FormComponents, ParentStructure
from app.schemas.results import RegistrationResult, ValidationIssue

logger = logging.getLogger(__name__)

_FIXTURES_SUBPATH = Path("contracts") / "fixtures" / "compound-registrar"


def find_fixtures_dir() -> Path | None:
    """Find contracts/fixtures/compound-registrar in any folder above this file.

    Works both in the repository (…/rayzebio-ai-sprint/contracts) and in the Docker
    image (/app/contracts), whose folder depths differ.
    """
    for folder in Path(__file__).resolve().parents:
        candidate = folder / _FIXTURES_SUBPATH
        if candidate.is_dir():
            return candidate
    return None


UNKNOWN_MESSAGE = "Mock chemistry engine: this structure is not in the mock table (real engine not connected yet)."


def _crude_stereo_key(canonical_smiles: str) -> str:
    """MOCK ONLY: strip stereo marks from the SMILES text. The real engine computes this properly."""
    return re.sub(r"[@/\\]", "", canonical_smiles)


class MockChemistryEngine:
    version = "mock"

    def __init__(self, fixtures_dir: Path | None = None) -> None:
        self._known: dict[str, ChemistryAnalysis] = {}
        fixtures_dir = fixtures_dir or find_fixtures_dir()
        if fixtures_dir is None or not fixtures_dir.is_dir():
            logger.warning("Mock chemistry engine: fixtures folder not found; every structure will be unknown")
            return
        for path in sorted(fixtures_dir.glob("0[1-5]_register_*.response.json")):
            self._learn(json.loads(path.read_text(encoding="utf-8"))["data"])
        for path in sorted((fixtures_dir / "scenarios").glob("*.json")):
            for step in json.loads(path.read_text(encoding="utf-8")).get("steps", []):
                if step.get("expected_response_schema") == "#/$defs/RegisterResponse":
                    self._learn(step["expected_response"]["data"])

    @property
    def known_smiles(self) -> list[str]:
        return list(self._known)

    def analyse(self, smiles: str) -> ChemistryAnalysis:
        known = self._known.get(smiles)
        if known is not None:
            return known
        return ChemistryAnalysis(
            submitted_smiles=smiles,
            valid=False,
            errors=[ValidationIssue(code=RejectionReasonCode.INVALID_STRUCTURE, message=UNKNOWN_MESSAGE, offending_fragments=[])],
        )

    # ----- building the table from fixtures -----------------------------------

    def _learn(self, data: dict[str, Any]) -> None:
        result = RegistrationResult.model_validate(data)
        if result.compound is None:  # REJECTED
            assert result.reason_code is not None
            self._known[result.submitted_smiles] = ChemistryAnalysis(
                submitted_smiles=result.submitted_smiles,
                valid=False,
                errors=[
                    ValidationIssue(
                        code=result.reason_code, message=result.reason, offending_fragments=result.offending_fragments
                    )
                ],
            )
            return

        # Every stored form with a submitted structure becomes a known structure.
        for form in result.compound.forms:
            if form.submitted_smiles is not None:
                warnings = result.warnings if form.submitted_smiles == result.submitted_smiles else []
                self._known.setdefault(form.submitted_smiles, self._valid(result.compound, form.identity, form.form_type, form.submitted_smiles, warnings))
        # The submission itself (e.g. a DUPLICATE drawn differently from the stored form).
        if result.form_id is not None:
            form = result.compound.find_form(result.form_id)
            assert form is not None
            self._known.setdefault(
                result.submitted_smiles,
                self._valid(result.compound, form.identity, form.form_type, result.submitted_smiles, result.warnings),
            )

    @staticmethod
    def _valid(compound: Compound, identity: Any, form_type: Any, smiles: str, warnings: list[str]) -> ChemistryAnalysis:
        parent = ParentStructure.model_validate(
            compound.model_dump(include=set(ParentStructure.model_fields), mode="json")
        )
        components = FormComponents.model_validate(identity.model_dump(exclude={"registration_id"}, mode="json"))
        return ChemistryAnalysis(
            submitted_smiles=smiles,
            valid=True,
            parent=parent,
            form_components=components,
            form_type=form_type,
            stereo_key=_crude_stereo_key(parent.canonical_smiles),
            warnings=warnings,
        )
