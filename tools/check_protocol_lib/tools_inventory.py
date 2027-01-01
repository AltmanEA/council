"""Tools-inventory advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Canonical inventory is the ``tools/README.md`` tool table
(consensus sess-fix-tool-inventories) verified against the disk listing
in both directions. Medium severity ceiling, never gating.
"""
import os

from .finding import _finding

#: Top-level tools/ entries that are not inventory rows (consensus
#: sess-fix-tool-inventories): the canonical README itself, test fixtures,
#: the retired-tool archive, and the state dir written by classify_bump.
_INVENTORY_EXEMPT_DIRS = {"archive", "tests", "state"}


def _inventory_readme_rows(readme_text):
    """Yield backticked first-column entries of the README tool table."""
    for line in readme_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if not cells:
            continue
        first = cells[0]
        if first in ("Tool", "---") or set(first) <= set("-: "):
            continue
        if first.startswith("`") and first.endswith("`") and len(first) > 2:
            name = first[1:-1]
            status = cells[2].lower() if len(cells) > 2 else ""
            yield name, status


def _inventory_load(root: str):
    """(README text, disk entry set); (None, None) when unreadable."""
    readme_path = os.path.join(root, "tools", "README.md")
    tools_dir = os.path.join(root, "tools")
    try:
        with open(readme_path, encoding="utf-8") as fh:
            text = fh.read()
        disk = set(os.listdir(tools_dir))
    except (OSError, UnicodeDecodeError):
        return None, None
    return text, disk


def _inventory_ghost_rows(rows, disk, tools_dir, findings):
    """Non-archived table rows whose file no longer exists on disk."""
    for name, status in rows:
        if "archived" in status:
            continue  # history row (tools/archive/…); top-level parity n/a
        if name in disk:
            continue
        rel = os.path.join(tools_dir, *name.split("/"))
        if not os.path.exists(rel):
            findings.append(_finding(
                "tools-inventory-drift", "medium", "tools/README.md",
                f'inventory row {name!r} has no file on disk under tools/ — '
                f'ghost row; update the canonical table or restore the file '
                f'(consensus sess-fix-tool-inventories)'))


def _inventory_unlisted_tools(disk, row_names, findings):
    """Executable top-level tools/ files that no table row mentions."""
    for entry in sorted(disk):
        if entry in _INVENTORY_EXEMPT_DIRS or entry == "README.md":
            continue
        if not entry.endswith((".py", ".sh")):
            continue  # hooks/ dir and other non-file entries are not rows
        if entry in row_names:
            continue
        findings.append(_finding(
            "tools-inventory-drift", "medium", "tools/README.md",
            f'tool {entry!r} exists on disk under tools/ but no README table '
            f'row mentions it — unlisted tool; add a canonical row '
            f'(consensus sess-fix-tool-inventories)'))


def check_tools_inventory(root: str) -> list:
    """Advisory: tools/README.md canonical inventory vs disk listing.

    Canonical tool inventory is the README tool table (consensus
    sess-fix-tool-inventories, fix-list L26 / run 1 SUBJ-003; the false
    ``tests/ removed`` row was a realized BLG-sess-doc-3 instance). Verifies
    both directions: a non-archived table row whose file no longer exists on
    disk (ghost row) and an executable (``*.py``/``*.sh``) top-level file
    under ``tools/`` that no row mentions (unlisted tool). Exempt: README.md,
    ``tests/``, ``archive/``, ``state/``. Rows with an archived status are
    history rows and need not exist at tools/ top level. Medium severity
    ceiling, never high → never gates the pre-commit hook (never-gating,
    same class as manifest-source-drift). Missing/unreadable files are
    skipped (never crash the scan).
    """
    text, disk = _inventory_load(root)
    if text is None:
        return []
    tools_dir = os.path.join(root, "tools")
    rows = list(_inventory_readme_rows(text))
    row_names = {name for name, _ in rows}
    findings = []
    _inventory_ghost_rows(rows, disk, tools_dir, findings)
    _inventory_unlisted_tools(disk, row_names, findings)
    return findings