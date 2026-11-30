"""Strict SMILES parsing and sanitisation.

Chemically unacceptable input is a normal result (an INVALID_STRUCTURE issue), never an exception.
The submitted string is never edited: whitespace, names and CXSMILES extensions are rejected
instead of being trimmed or ignored, because RDKit would otherwise accept them silently.
"""

import re
from dataclasses import dataclass

from rdkit import Chem, rdBase

from app.schemas.common import RejectionReasonCode
from app.schemas.results import ValidationIssue

_WHITESPACE = re.compile(r"\s")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")  # checked after whitespace, so only non-whitespace controls remain

# RDKit's SMILES parser overflows the stack on very long strings (about 4,000 atoms or more on
# Windows) and kills the whole process, which no try/except can catch. Real structures here are
# under 300 characters (DOTATATE with Lu-177 is about 400), so the cap leaves a wide margin.
MAX_SMILES_LENGTH = 2000


@dataclass(frozen=True)
class ParseOutcome:
    """Either a sanitised molecule or the reason it was rejected (exactly one is set)."""

    mol: Chem.Mol | None = None
    error: ValidationIssue | None = None


def invalid_structure(message: str, offending_fragments: list[str] | None = None) -> ValidationIssue:
    return ValidationIssue(
        code=RejectionReasonCode.INVALID_STRUCTURE,
        message=message,
        offending_fragments=offending_fragments or [],
    )


def _reject(message: str) -> ParseOutcome:
    return ParseOutcome(error=invalid_structure(message))


def parse_smiles(smiles: str) -> ParseOutcome:
    """Parse and sanitise one SMILES string under the strict input policy."""
    if not smiles.strip():
        return _reject("The structure is empty or contains only whitespace.")
    if len(smiles) > MAX_SMILES_LENGTH:
        return _reject(
            f"The SMILES string is {len(smiles)} characters long; the maximum accepted length is {MAX_SMILES_LENGTH}."
        )
    if "|" in smiles:
        return _reject("CXSMILES extensions are not supported; submit a plain SMILES string.")
    if _WHITESPACE.search(smiles):
        return _reject(
            "Whitespace is not allowed in a SMILES string; trailing names and comments are not supported."
        )
    if _CONTROL.search(smiles):
        # RDKit reads a SMILES as a C string, so text after a NUL byte would be ignored silently.
        return _reject("Control characters are not allowed in a SMILES string.")

    params = Chem.SmilesParserParams()
    params.sanitize = False  # sanitise ourselves, to report RDKit's own message
    params.allowCXSMILES = False
    params.parseName = False
    with rdBase.BlockLogs():  # RDKit would otherwise write parse errors to stderr
        mol = Chem.MolFromSmiles(smiles, params)
        if mol is None:
            return _reject(
                "The SMILES string could not be parsed (syntax error, unbalanced brackets or rings, or an unknown element)."
            )
        if mol.GetNumAtoms() == 0:
            return _reject("The structure contains no atoms.")
        if any(atom.GetAtomicNum() == 0 for atom in mol.GetAtoms()):
            return _reject("Dummy or wildcard atoms (*) are not supported.")
        try:
            Chem.SanitizeMol(mol)
            mol = Chem.RemoveHs(mol)  # same as RDKit's default parse; isotopic hydrogens are kept
        except (Chem.MolSanitizeException, ValueError, RuntimeError) as exc:
            # Wording matches contract fixture 05.
            return _reject(f"Structure failed sanitisation: {exc}")
    if mol.GetNumHeavyAtoms() == 0:
        return _reject("The structure contains no heavy atoms.")
    return ParseOutcome(mol=mol)
