"""Top-level structural checks of the inventory, in the original order."""
from __future__ import annotations

from check_documenter_audit_contract_inventory_lib.constants import (
    KNOWN_SOURCE_PATHS_RELATIVE,
)


def _check_version(inv: dict) -> list[str]:
    """inventory_version must be exactly '1.0.0'."""
    version = inv.get("inventory_version")
    if version != "1.0.0":
        return [
            f"VIOLATION INV_VERSION: inventory_version={version!r}, "
            f"expected '1.0.0'"]
    return []


def _source_pair_set_violation(sp_set: set) -> str:
    """Build the SOURCE_PAIR_SET message (missing/unexpected sets)."""
    known_set = set(KNOWN_SOURCE_PATHS_RELATIVE)
    missing = known_set - sp_set
    extra = sp_set - known_set
    parts = []
    if missing:
        parts.append(f"missing {missing}")
    if extra:
        parts.append(f"unexpected {extra}")
    return f"VIOLATION SOURCE_PAIR_SET: {'; '.join(parts)}"


def _check_source_pair(inv: dict) -> list[str]:
    """source_pair: list, exactly two entries, set equals known sources."""
    sp = inv.get("source_pair", [])
    if not isinstance(sp, list):
        return ["VIOLATION SOURCE_PAIR: source_pair must be a list"]
    if len(sp) != 2:
        return [f"VIOLATION SOURCE_PAIR_COUNT: expected 2 entries, got {len(sp)}"]
    if set(sp) != set(KNOWN_SOURCE_PATHS_RELATIVE):
        return [_source_pair_set_violation(set(sp))]
    return []


def _check_items_type(inv: dict) -> tuple[list[str], bool]:
    """items must be a list (early return); empty list is flagged but kept.

    Returns ``(violations, continue_to_per_item)`` — the original returns
    early with no per-item and no class-absence checks when items is not a
    list.
    """
    items = inv.get("items", [])
    if not isinstance(items, list):
        return (["VIOLATION ITEMS_TYPE: items must be a list"], False)
    if len(items) == 0:
        return (["VIOLATION ITEMS_EMPTY: items[] is empty"], True)
    return ([], True)


def run_top_level_checks(inv: dict) -> tuple[list[str], bool]:
    """Top-level checks in original order; ``(violations, continue_flag)``."""
    violations: list[str] = []
    violations.extend(_check_version(inv))
    violations.extend(_check_source_pair(inv))
    items_violations, continue_to_per_item = _check_items_type(inv)
    violations.extend(items_violations)
    return violations, continue_to_per_item