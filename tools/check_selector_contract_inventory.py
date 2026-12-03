#!/usr/bin/env python3
"""Validator for Selector Contract Inventory (selector_contract_inventory.json).

Usage:
    python3 tools/check_selector_contract_inventory.py --inventory PATH

Exit codes:
    0  All checks passed
    1  One or more violations found (prints offending item id(s))
    2  Usage / argument error (argparse handles unknown flags)

Checks performed against each item:
    - Required fields present and non-empty: id, statement, source (path+section),
      guarantee_class (adapter+fallback), enforcement_point, observable_assertion, status
    - inventory_version == "1.0.0"
    - generated_from contains exactly three source paths
    - source.path resolves to an existing file on disk (relative to repo root)
    - guarantee_class.adapter/fallback are valid enum values
    - status == "specified"
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REQUIRED_ITEM_FIELDS = [
    "id",
    "statement",
    "source",
    "guarantee_class",
    "enforcement_point",
    "observable_assertion",
    "status",
]

VALID_GUARANTEE_VALUES = {
    "MACHINE ENFORCED",
    "PROSE POLICY",
    "LLM SELF-MONITORED",
}

EXPECTED_GENERATED_FROM_COUNT = 3


def validate_inventory(inventory_path: str) -> list[str]:
    """Validate the inventory JSON file. Returns a list of violation descriptions."""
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
        violations.append(f"VIOLATION INV_VERSION: inventory_version={version!r}, expected '1.0.0'")

    # Top-level: generated_from
    gf = inv.get("generated_from", [])
    if not isinstance(gf, list):
        violations.append("VIOLATION GENERATED_FROM: generated_from must be a list")
    elif len(gf) != EXPECTED_GENERATED_FROM_COUNT:
        violations.append(
            f"VIOLATION GENERATED_FROM: expected {EXPECTED_GENERATED_FROM_COUNT} entries, got {len(gf)}"
        )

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

    # Per-item checks
    for item in items:
        iid = item.get("id", "<unknown>")

        # Check required fields present
        for field in REQUIRED_ITEM_FIELDS:
            if field not in item:
                violations.append(f"VIOLATION {iid}: missing required field '{field}'")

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
                if not os.path.isfile(abs_path):
                    violations.append(f"VIOLATION {iid}: source.path does not exist: {abs_path}")

        # guarantee_class structure
        gc = item.get("guarantee_class", {})
        if not isinstance(gc, dict):
            violations.append(f"VIOLATION {iid}: guarantee_class must be an object")
        else:
            for role in ("adapter", "fallback"):
                val = gc.get(role)
                if val not in VALID_GUARANTEE_VALUES:
                    violations.append(
                        f"VIOLATION {iid}: guarantee_class.{role}={val!r} not in {VALID_GUARANTEE_VALUES}"
                    )

        # status
        if item.get("status") != "specified":
            violations.append(f"VIOLATION {iid}: status should be 'specified', got {item.get('status')!r}")

    return violations


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate Selector Contract Inventory JSON.",
    )
    parser.add_argument(
        "--inventory",
        required=True,
        help="Path to selector_contract_inventory.json",
    )
    args = parser.parse_args()

    violations = validate_inventory(args.inventory)
    if violations:
        for v in violations:
            print(v)
        # Print the unique violating item IDs
        ids_seen: set[str] = set()
        for v in violations:
            parts = v.split(":", 1)
            if len(parts) >= 2:
                tag_part = parts[0]
                # Extract id after "VIOLATION " prefix
                idx = tag_part.find("VIOLATION ")
                if idx >= 0:
                    rest = tag_part[idx + len("VIOLATION "):].strip()
                    # Could be top-level or item-specific like "SEL-I-CORRUPT:"
                    eid = rest.rstrip(":").strip()
                    if eid and eid not in {"FILE_NOT_FOUND", "LOAD_ERROR", "TOP_LEVEL",
                                            "GENERATED_FROM", "ITEMS_TYPE", "ITEMS_EMPTY"}:
                        ids_seen.add(eid)
        for eid in sorted(ids_seen):
            print(eid)
        sys.exit(1)
    else:
        print("OK: all checks passed")
        sys.exit(0)


if __name__ == "__main__":
    main()
