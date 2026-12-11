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

import argparse
import json
import os
import re
import sys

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


def validate_inventory(inventory_path: str) -> list[str]:
    """Validate the Documenter audit contract inventory JSON file.
    Returns a list of violation descriptions."""
    violations: list[str] = []

    # Load JSON
    try:
        with open(inventory_path, "r", encoding="utf-8") as fh:
            inv = json.load(fh)
    except FileNotFoundError:
        return [f"VIOLATION FILE_NOT_FOUND: inventory file not found: {inventory_path}"]
    except (json.JSONDecodeError, OSError) as exc:
        return [f"VIOLATION LOAD_ERROR: {exc}"]

    if not isinstance(inv, dict):
        return ["VIOLATION TOP_LEVEL: inventory must be a JSON object"]

    # Top-level: inventory_version
    version = inv.get("inventory_version")
    if version != "1.0.0":
        violations.append(
            f"VIOLATION INV_VERSION: inventory_version={version!r}, expected '1.0.0'"
        )

    # Top-level: source_pair — exactly two entries matching known sources
    sp = inv.get("source_pair", [])
    if not isinstance(sp, list):
        violations.append("VIOLATION SOURCE_PAIR: source_pair must be a list")
    elif len(sp) != 2:
        violations.append(
            f"VIOLATION SOURCE_PAIR_COUNT: expected 2 entries, got {len(sp)}"
        )
    else:
        # Must contain exactly the two known sources (as a set)
        sp_set = set(sp)
        known_set = set(KNOWN_SOURCE_PATHS_RELATIVE)
        if sp_set != known_set:
            missing = known_set - sp_set
            extra = sp_set - known_set
            parts = []
            if missing:
                parts.append(f"missing {missing}")
            if extra:
                parts.append(f"unexpected {extra}")
            violations.append(f"VIOLATION SOURCE_PAIR_SET: {'; '.join(parts)}")

    # Top-level: items
    items = inv.get("items", [])
    if not isinstance(items, list):
        violations.append("VIOLATION ITEMS_TYPE: items must be a list")
        return violations
    if len(items) == 0:
        violations.append("VIOLATION ITEMS_EMPTY: items[] is empty")

    # Determine repo root: one level up from this script's directory (tools/)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)

    allowed_paths = {os.path.join(repo_root, p) for p in KNOWN_SOURCE_PATHS_RELATIVE}

    # Per-item checks
    seen_ids: set[str] = set()
    enforceability_classes: set[str] = set()

    for item in items:
        iid = item.get("id", "<unknown>")

        # Check required fields present — exact match
        item_keys = set(item.keys())
        required = set(REQUIRED_ITEM_FIELDS)
        if item_keys != required:
            missing = required - item_keys
            extra = item_keys - required
            issues = []
            if missing:
                issues.append(f"missing {missing}")
            if extra:
                issues.append(f"extra {extra}")
            violations.append(f"VIOLATION {iid}: {'; '.join(issues)}")
            continue  # skip further per-field checks if structure is wrong

        # ID uniqueness
        if iid in seen_ids:
            violations.append(f"VIOLATION {iid}: duplicate id")
        seen_ids.add(iid)

        # ID pattern
        if not ID_PATTERN.match(iid):
            violations.append(
                f"VIOLATION {iid}: does not match ^DOC-[AMCK]-\\d{{2}}$"
            )

        # Non-empty string fields
        for field in ("statement", "enforcement_point", "observable_assertion"):
            val = item.get(field, "")
            if not isinstance(val, str) or not val.strip():
                violations.append(f"VIOLATION {iid}: {field} is empty")

        # source structure
        src = item.get("source", {})
        if not isinstance(src, dict):
            violations.append(f"VIOLATION {iid}: source must be an object")
        else:
            src_path = src.get("path", "")
            src_section = src.get("section", "")
            if not src_section.strip():
                violations.append(f"VIOLATION {iid}: source.section is empty")
            if not src_path:
                violations.append(f"VIOLATION {iid}: source.path is empty")
            elif isinstance(src_path, str):
                abs_path = os.path.join(repo_root, src_path)
                if abs_path not in allowed_paths:
                    violations.append(
                        f"VIOLATION {iid}: source.path not in known sources: {abs_path}"
                    )
                elif not os.path.isfile(abs_path):
                    violations.append(
                        f"VIOLATION {iid}: source.path does not exist: {abs_path}"
                    )

        # enforceability enum
        enforceability_value = item.get("enforceability")
        if enforceability_value not in VALID_ENFORCEABILITY_VALUES:
            violations.append(
                f"VIOLATION {iid}: enforceability={enforceability_value!r} not in {VALID_ENFORCEABILITY_VALUES}"
            )
        else:
            enforceability_classes.add(enforceability_value)

        # status
        if item.get("status") != "specified":
            violations.append(
                f"VIOLATION {iid}: status should be 'specified', got {item.get('status')!r}"
            )

    # Post-condition: at least one item per class
    for cls_name in VALID_ENFORCEABILITY_VALUES:
        if cls_name not in enforceability_classes:
            violations.append(
                f"VIOLATION CLASS_ABSENT: no items with enforceability '{cls_name}'"
            )

    return violations


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate Documenter Audit Contract Inventory JSON.",
    )
    parser.add_argument(
        "--inventory",
        required=True,
        help="Path to documenter_audit_contract_inventory.json",
    )
    args = parser.parse_args()

    violations = validate_inventory(args.inventory)
    if violations:
        for v in violations:
            print(v)
        # Print the unique violating item IDs
        ids_seen: set[str] = set()
        for v in violations:
            parts = v.split(":", 2)
            if len(parts) >= 3:
                tag_part = parts[0]
                # Extract id after "VIOLATION " prefix
                idx = tag_part.find("VIOLATION ")
                if idx >= 0:
                    rest = tag_part[idx + len("VIOLATION "):].strip().rstrip(":")
                    # Could be top-level tag like "INV_VERSION" or item-specific like "DOC-A-01"
                    if rest and not rest.isupper() and "-" in rest:
                        ids_seen.add(rest)
        for eid in sorted(ids_seen):
            print(eid)
        sys.exit(1)
    else:
        print("OK: all checks passed")
        sys.exit(0)


if __name__ == "__main__":
    main()
