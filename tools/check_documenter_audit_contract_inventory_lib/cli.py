"""Command-line interface: argparse surface, offending-id extraction, exit codes.

Mirrors the pre-refactor monolith's ``main`` exactly: every violation is
printed one per line, then the sorted unique offending item ids, and the
process exits 1; a clean run prints ``OK: all checks passed`` and exits 0.
Argparse usage/argument errors exit 2 (standard argparse behaviour, not
caught). The offending-id filtering loop is reproduced verbatim, including
its quirk: all-caps tags (e.g. uppercase item ids) are filtered out, while
lowercase ids from two-colon violation messages are printed sorted.
"""
from __future__ import annotations

import argparse
import sys

from check_documenter_audit_contract_inventory_lib.validate import (
    validate_inventory,
)


def _build_parser() -> argparse.ArgumentParser:
    """Parser with the single required ``--inventory`` argument."""
    parser = argparse.ArgumentParser(
        description="Validate Documenter Audit Contract Inventory JSON.",
    )
    parser.add_argument(
        "--inventory",
        required=True,
        help="Path to documenter_audit_contract_inventory.json",
    )
    return parser


def _offending_ids(violations: list[str]) -> list[str]:
    """Sorted unique offending item ids, via the original filtering loop.

    For each violation: split at the first two colons; look for the
    ``VIOLATION `` prefix in the tag part; keep the remainder only when it
    is non-empty, NOT all-caps and contains a hyphen. Preserved quirk:
    uppercase item ids never appear in the id lines.
    """
    ids_seen: set = set()
    for v in violations:
        parts = v.split(":", 2)
        if len(parts) >= 3:
            tag_part = parts[0]
            # Extract id after "VIOLATION " prefix
            idx = tag_part.find("VIOLATION ")
            if idx >= 0:
                rest = tag_part[idx + len("VIOLATION "):].strip().rstrip(":")
                # Could be top-level tag like "INV_VERSION" or item-specific
                if rest and not rest.isupper() and "-" in rest:
                    ids_seen.add(rest)
    return sorted(ids_seen)


def _report_violations(violations: list[str]) -> None:
    """Print each violation line, then each offending id, and exit 1."""
    for v in violations:
        print(v)
    for eid in _offending_ids(violations):
        print(eid)
    sys.exit(1)


def main() -> None:
    """Parse ``--inventory``, validate, report violations, set exit code."""
    args = _build_parser().parse_args()

    violations = validate_inventory(args.inventory)
    if violations:
        _report_violations(violations)
    else:
        print("OK: all checks passed")
        sys.exit(0)