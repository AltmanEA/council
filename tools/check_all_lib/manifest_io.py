"""Manifest I/O helpers of the check-all module.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Logic copied verbatim from the pre-split monolith (``_parse_version``
and ``_load_manifest_entries``); used by guide-stale, manifest-source-drift
and controlled-file-deletion.
"""
import os


def _parse_version(v):
    """Strip trailing ``-draft`` and parse major.minor.patch → tuple(int,int,int)|None."""
    if not isinstance(v, str):
        return None
    base = v[:-6] if v.endswith("-draft") else v
    try:
        parts = base.split(".")
        return tuple(int(p) for p in parts[:3])
    except (ValueError, TypeError):
        return None


def _load_manifest_entries(root: str):
    """Load the on-disk ``docs-manifest.yaml`` and return ``(entries, ok)``.

    ``ok`` is False when the file is absent or unparsable; callers should skip
    rather than error (AC-6: do not crash the scan on missing manifest).
    """
    path = os.path.join(root, "docs-manifest.yaml")
    if not os.path.isfile(path):
        return [], False
    import yaml  # PyYAML allowed in tools/
    try:
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    except (yaml.YAMLError, OSError):
        return [], False
    if not isinstance(data, dict) or not isinstance(data.get("documents"), list):
        return [], False
    return data["documents"], True