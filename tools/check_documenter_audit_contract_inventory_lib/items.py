"""Per-item checks of the inventory items, in the original order.

Each helper mirrors one block of the pre-refactor monolith loop; the
orchestration lives in ``validate.py``. Exact message wording preserved.
"""
from __future__ import annotations

import os

from check_documenter_audit_contract_inventory_lib.constants import (
    REQUIRED_ITEM_FIELDS,
    VALID_ENFORCEABILITY_VALUES,
    ID_PATTERN,
)


def _check_key_set(item: dict, iid: str) -> str | None:
    """Exact required key set; None when ok. Caller skips further checks."""
    item_keys = set(item.keys())
    required = set(REQUIRED_ITEM_FIELDS)
    if item_keys == required:
        return None
    issues = []
    if required - item_keys:
        issues.append(f"missing {required - item_keys}")
    if item_keys - required:
        issues.append(f"extra {item_keys - required}")
    return f"VIOLATION {iid}: {'; '.join(issues)}"


def _check_id(item: dict, iid: str, seen_ids: set) -> list[str]:
    """Duplicate-id and id-pattern checks (dup recorded before pattern)."""
    violations = []
    if iid in seen_ids:
        violations.append(f"VIOLATION {iid}: duplicate id")
    seen_ids.add(iid)
    if not ID_PATTERN.match(iid):
        violations.append(
            f"VIOLATION {iid}: does not match ^DOC-[AMCK]-\\d{{2}}$")
    return violations


def _check_string_fields(item: dict, iid: str) -> list[str]:
    """statement / enforcement_point / observable_assertion non-empty."""
    violations = []
    for field in ("statement", "enforcement_point", "observable_assertion"):
        val = item.get(field, "")
        if not isinstance(val, str) or not val.strip():
            violations.append(f"VIOLATION {iid}: {field} is empty")
    return violations


def _check_source_paths(src_path, src_section, iid: str, repo_root: str,
                        allowed_paths: set) -> list[str]:
    """section/path emptiness plus path membership and existence."""
    violations = []
    if not src_section.strip():
        violations.append(f"VIOLATION {iid}: source.section is empty")
    if not src_path:
        violations.append(f"VIOLATION {iid}: source.path is empty")
    elif isinstance(src_path, str):
        abs_path = os.path.join(repo_root, src_path)
        if abs_path not in allowed_paths:
            violations.append(
                f"VIOLATION {iid}: source.path not in known sources: {abs_path}")
        elif not os.path.isfile(abs_path):
            violations.append(
                f"VIOLATION {iid}: source.path does not exist: {abs_path}")
    return violations


def _check_source(item: dict, iid: str, repo_root: str, allowed_paths: set) -> list[str]:
    """source must be an object; delegates path checks to the helper."""
    src = item.get("source", {})
    if not isinstance(src, dict):
        return [f"VIOLATION {iid}: source must be an object"]
    return _check_source_paths(src.get("path", ""), src.get("section", ""),
                               iid, repo_root, allowed_paths)


def _check_enforceability(item: dict, iid: str, classes: set) -> list[str]:
    """Enum membership; valid values are collected into ``classes``."""
    value = item.get("enforceability")
    if value not in VALID_ENFORCEABILITY_VALUES:
        return [
            f"VIOLATION {iid}: enforceability={value!r} "
            f"not in {VALID_ENFORCEABILITY_VALUES}"]
    classes.add(value)
    return []


def _check_status(item: dict, iid: str) -> list[str]:
    """status must be exactly 'specified'."""
    status = item.get("status")
    if status != "specified":
        return [f"VIOLATION {iid}: status should be 'specified', got {status!r}"]
    return []


def check_item(item, repo_root: str, allowed_paths: set, seen_ids: set,
               classes: set) -> list[str]:
    """Run every per-item check for one item, in the original order."""
    iid = item.get("id", "<unknown>")
    key_violation = _check_key_set(item, iid)
    if key_violation is not None:
        return [key_violation]  # skip further per-field checks for this item
    violations = _check_id(item, iid, seen_ids)
    violations += _check_string_fields(item, iid)
    violations += _check_source(item, iid, repo_root, allowed_paths)
    violations += _check_enforceability(item, iid, classes)
    violations += _check_status(item, iid)
    return violations


def check_class_absence(classes: set) -> list[str]:
    """Post-condition: every enforceability class must occur at least once."""
    return [
        f"VIOLATION CLASS_ABSENT: no items with enforceability '{cls_name}'"
        for cls_name in VALID_ENFORCEABILITY_VALUES
        if cls_name not in classes]