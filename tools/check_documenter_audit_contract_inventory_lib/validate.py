"""Orchestration of ``validate_inventory`` — exact original rule order."""
from __future__ import annotations

import os

from check_documenter_audit_contract_inventory_lib.constants import (
    KNOWN_SOURCE_PATHS_RELATIVE,
)
from check_documenter_audit_contract_inventory_lib.items import (
    check_class_absence,
    check_item,
)
from check_documenter_audit_contract_inventory_lib.loading import load_inventory
from check_documenter_audit_contract_inventory_lib.paths import _repo_root
from check_documenter_audit_contract_inventory_lib.top_level import (
    run_top_level_checks,
)


def validate_inventory(inventory_path: str) -> list[str]:
    """Validate the Documenter audit contract inventory JSON file.

    Returns a list of violation descriptions (empty list = valid). Load
    failures and non-object top levels are returned, never raised.
    """
    inv, load_violations = load_inventory(inventory_path)
    if load_violations:
        return load_violations

    violations, continue_to_per_item = run_top_level_checks(inv)
    if not continue_to_per_item:
        return violations

    repo_root = _repo_root()
    allowed_paths = {os.path.join(repo_root, p)
                     for p in KNOWN_SOURCE_PATHS_RELATIVE}

    items = inv.get("items", [])
    seen_ids: set = set()
    classes: set = set()
    for item in items:
        violations.extend(
            check_item(item, repo_root, allowed_paths, seen_ids, classes))

    violations.extend(check_class_absence(classes))
    return violations