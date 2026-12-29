"""Inventory JSON loading behind the facade.

Mirrors the pre-refactor monolith exactly: a missing file, a JSON/OSError
load failure and a non-object top level are returned as violation strings,
never raised.
"""
from __future__ import annotations

import json


def load_inventory(inventory_path: str) -> tuple[object | None, list[str]]:
    """Load the inventory JSON; return ``(inv, violations)``."""
    try:
        with open(inventory_path, "r", encoding="utf-8") as fh:
            inv = json.load(fh)
    except FileNotFoundError:
        return (None, [
            f"VIOLATION FILE_NOT_FOUND: inventory file not found: {inventory_path}"])
    except (json.JSONDecodeError, OSError) as exc:
        return (None, [f"VIOLATION LOAD_ERROR: {exc}"])
    if not isinstance(inv, dict):
        return (None, ["VIOLATION TOP_LEVEL: inventory must be a JSON object"])
    return (inv, [])