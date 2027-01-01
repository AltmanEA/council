"""Guide-stale advisory check of the check-all module (advisory low).

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Logic, message strings and severities copied verbatim from the
pre-split monolith; oversized body split into cohesive helpers.
"""
from .finding import _finding
from .manifest_io import _load_manifest_entries, _parse_version


def check_guide_stale(root: str) -> list:
    """Advisory LOW: for each guide entry whose ``spec_refs`` is a non-empty list,
    compare its pinned version against the current ``Version`` of the referenced
    spec entry (same ``id``) from the ON-DISK manifest.

    If the spec's numeric version (after stripping ``-draft``) is strictly greater
    than the guide's pinned version → finding ``guide-stale`` with severity LOW.

    Unusual data (spec not found, ``spec_refs`` not a list) → silently skip.
    This rule never produces high-severity findings, so exit-code semantics are
    unaffected by default.
    """
    entries, ok = _load_manifest_entries(root)
    if not ok:
        return []

    # Index spec entries by id for O(1) lookup.
    specs = _spec_versions(entries)
    findings = []
    for e in entries:
        if not isinstance(e, dict):
            continue
        if e.get("type") != "guide":
            continue
        refs = e.get("spec_refs")
        if not isinstance(refs, list) or not refs:
            continue
        for ref in refs:
            finding = _guide_ref_finding(e, ref, specs)
            if finding is not None:
                findings.append(finding)
    return findings


def _spec_versions(entries: list) -> dict:
    """Map spec id → parsed numeric version (split helper for
    check_guide_stale; same skip-on-unparsable semantics as the original)."""
    specs = {}
    for e in entries:
        if not isinstance(e, dict) or e.get("type") != "spec":
            continue
        eid = e.get("id")
        ver = e.get("version") or e.get("Version", "")
        num = _parse_version(ver) if eid else None
        if eid and num:
            specs[eid] = num
    return specs


def _guide_ref_finding(entry: dict, ref, specs: dict):
    """One guide→spec staleness finding, or None when the reference is
    unusable / spec missing / version unparsable / not stale (split helper
    for check_guide_stale; exact original message wording preserved)."""
    if not isinstance(ref, dict):
        return None
    spec_id = ref.get("id")
    pinned_v = ref.get("version")
    if not spec_id or pinned_v is None:
        return None
    spec_num = specs.get(spec_id)
    if spec_num is None:
        return None  # spec entry missing from manifest → skip silently
    guide_num = _parse_version(str(pinned_v))
    if guide_num is None:
        return None  # can't parse pinned version → skip
    if guide_num < spec_num:
        spec_ver = '.'.join(str(p) for p in spec_num)
        return _finding(
            "guide-stale", "low", entry.get("path", ""),
            f"guide {entry.get('id')!r} pins spec {spec_id!r} at {pinned_v}; "
            f"spec is now at {spec_ver}; update spec_refs.version in "
            f"{entry.get('path')}"
        )
    return None