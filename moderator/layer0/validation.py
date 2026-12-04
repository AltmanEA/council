"""Layer 0 – validation: subject-reference and justification-format checks."""

from __future__ import annotations

import re

from .types import (
    SUBJECT_ID_TOKEN_RE,
    ValidationResult,
    FormatValid,
    FormatInvalid,
)


def validate_subject_references(
    subjects: list[dict],
    text: str,
) -> list[ValidationResult]:
    """Validate that every ``SUBJ-\\d{3}`` token in *text* exists in *subjects*.

    Returns one ``ValidationResult`` per distinct token found (deduplicated,
    order-preserved).  Empty text or no tokens → empty list.
    """
    subject_ids = {s["subject_id"] for s in subjects}
    tokens_found = []
    seen: set[str] = set()

    for match in SUBJECT_ID_TOKEN_RE.findall(text):
        if match not in seen:
            seen.add(match)
            tokens_found.append(match)

    results: list[ValidationResult] = []
    for token in tokens_found:
        valid = token in subject_ids
        code = "VAL.000" if valid else "VAL.001"
        msg = f"Reference {token} {'found' if valid else 'missing'} in subjects list"
        results.append(ValidationResult(
            check="subject-reference",
            subject_id=token,
            valid=valid,
            code=code,
            message=msg,
            severity=None,
        ))

    return results


def check_justification_format(finding: dict):
    """Check that a critical finding has a valid justification referencing its subject_id.

    Returns ``FormatValid`` on pass, ``FormatInvalid`` on failure.
    Non-critical findings always pass (justification optional).
    """
    severity = finding.get("severity", "")

    # Non-critical: justification optional, format unchecked
    if severity != "critical":
        return FormatValid(check="justification-format")

    # Critical: must have non-empty, stripped justification
    justification = finding.get("justification")
    if not justification or not str(justification).strip():
        return FormatInvalid(
            valid=False,
            check="justification-format",
            code="VAL.010",
            message="Critical finding missing required justification",
        )

    # Check that the justification contains the subject_id token
    subj_id = finding.get("subject_id", "")
    if subj_id and subj_id not in str(justification):
        return FormatInvalid(
            valid=False,
            check="justification-format",
            code="VAL.011",
            message=f"Justification does not reference {subj_id}",
        )

    return FormatValid(check="justification-format")
