"""Contract constants of the Documenter audit inventory validator.

Private implementation behind the ``check_documenter_audit_contract_inventory``
facade; the facade re-exports these names verbatim. Values are copied
unchanged from the pre-refactor monolith.
"""
from __future__ import annotations

import re

REQUIRED_ITEM_FIELDS = [
    "id",
    "statement",
    "source",
    "enforceability",
    "enforcement_point",
    "observable_assertion",
    "status",
]

VALID_ENFORCEABILITY_VALUES = {
    "MACHINE ENFORCED",
    "PROSE POLICY",
    "LLM SELF-MONITORED",
}

ID_PATTERN = re.compile(r"^DOC-[AMCK]-\d{2}$")

KNOWN_SOURCE_PATHS_RELATIVE = [
    "docs/spec/documenter-service/index.md",
    "docs/spec/documenter-service/impl-guide.md",
]