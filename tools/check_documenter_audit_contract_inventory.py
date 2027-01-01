#!/usr/bin/env python3
"""Validator for Documenter Audit Contract Inventory (documenter_audit_contract_inventory.json).

Usage:
    python3 tools/check_documenter_audit_contract_inventory.py --inventory PATH

Exit codes:
    0  All checks passed
    1  One or more violations found (prints offending item id(s))
    2  Usage / argument error (argparse handles unknown flags)

Checks performed against each item:
    - Required fields present: id, statement, source (path+section),
      enforceability, enforcement_point, observable_assertion, status
    - inventory_version == "1.0.0"
    - source_pair contains exactly two paths matching the known sources
    - source.path resolves to an existing file on disk (relative to repo root)
    - enforceability in {MACHINE ENFORCED, PROSE POLICY, LLM SELF-MONITORED}
    - status == "specified"
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from check_documenter_audit_contract_inventory_lib.cli import main  # noqa: E402,F401  (slice B lands cli.py)
from check_documenter_audit_contract_inventory_lib.constants import (  # noqa: E402,F401
    REQUIRED_ITEM_FIELDS,
    VALID_ENFORCEABILITY_VALUES,
    ID_PATTERN,
    KNOWN_SOURCE_PATHS_RELATIVE,
)
from check_documenter_audit_contract_inventory_lib.validate import (  # noqa: E402,F401
    validate_inventory,
)

if __name__ == "__main__":
    main()