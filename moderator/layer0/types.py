"""Types for Layer 0 — Protocol Enforcement."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Frozen frozenset values (per service-contract §Frozen Enumerations)
# ---------------------------------------------------------------------------

ROLE_STATUS_VALUES: frozenset[str] = frozenset([
    "agree", "concerns", "blocked-in-scope", "blocked-escalation",
])

ESCALATION_REASON_VALUES: frozenset[str] = frozenset([
    "information-gap",
    "irresolvable-conflict",
    "risk-threshold-breach",
    "invalid-scenario-preview",
])

SEVERITY_VALUES: frozenset[str] = frozenset([
    "low", "medium", "high", "critical",
])

STANCE_VALUES: frozenset[str] = frozenset([
    "support", "oppose", "null",
])

BLOCKING_SEVERITIES: frozenset[str] = frozenset(["medium", "high", "critical"])

DISAGREEMENT_STANCES: frozenset[str] = frozenset(["support", "oppose"])

VALID_PHASES: frozenset[int] = frozenset([2, 3])

# Regex patterns
REVIEW_ID_RE = re.compile(r"^rev-[a-z0-9][a-z0-9-]{2,63}$")
ROLE_ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")
SESSION_ID_RE = re.compile(r"^sess-[a-z0-9][a-z0-9-]{2,63}$")
SUBJECT_ID_TOKEN_RE = re.compile(r"\bSUBJ-\d{3}\b")


# ---------------------------------------------------------------------------
# Marker line parsing helpers
# ---------------------------------------------------------------------------

def _parse_marker(text: str, key_with_colon: str) -> list[str]:
    """Return list of values for CONTRACTUAL marker lines ``**KeyWithColon:** value``.

    Контрактный формат маркера: ключ с двоеточием ОБЕРНУТ в ***, затем пробел,
    затем значение.  Пример:  ``**Status:** agree``

    Аргумент *key_with_colon* должен включать ':' на конце
    (например ``'Status:'``, ``'Phase:'``).
    """
    # Экранируем весь ключ с двоеточием и оборачиваем в **…**;
    escaped = re.escape(key_with_colon)
    # Контракт: **Key:**<ОДИН_U_0020>value; ведущие пробелы/табы строки опциональны, хвостовой — тоже
    pat = re.compile(
        r"^[ \t]*\*\*" + escaped + r"\*\* (.*?)\s*$", re.MULTILINE
    )
    return [m.group(1) for m in pat.finditer(text)]


def _compute_hash(text: str) -> str:
    """SHA-256 hex digest of UTF-8 encoded text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------

@dataclass
class RoleStatus:
    """Parsed result of a structured review text."""
    role_id: str | None
    status: str
    phase_id: int
    source_review_id: str
    escalation_reason: str | None
    extraction: str = "parsed"
    raw_text_hash: str = ""
    session_id: str | None = None


@dataclass
class InvalidFormat:
    """Parsing failure artefact."""
    error_code: str = "invalid-format"
    raw_text_hash: str = ""
    parse_attempted: bool = True
    role_id: str | None = None
    session_id: str | None = None


@dataclass
class ConsensusVerdict:
    """Outcome of the consensus evaluation pipeline."""
    session_id: str
    phase_id: int = 4
    outcome: str = ""
    role_statuses: list[dict] = field(default_factory=list)
    blocking_subjects: list[str] = field(default_factory=list)
    disagreement_subjects: list[str] = field(default_factory=list)
    escalation_reason: str | None = None
    computed_at: str = ""
    post_consensus_questions: list[dict] = field(default_factory=list)
    consensus_hash: str = ""


@dataclass
class ValidationResult:
    """Single subject-reference validation result."""
    check: str = "subject-reference"
    subject_id: str = ""
    valid: bool = False
    code: str = ""
    message: str = ""
    severity: None = None


@dataclass
class FormatValid:
    """Justification format passed."""
    valid: bool = True
    check: str = "justification-format"
    code: str = ""
    message: str = ""


@dataclass
class FormatInvalid:
    """Justification format failed."""
    valid: bool = False
    check: str = "justification-format"
    code: str = ""
    message: str = ""
