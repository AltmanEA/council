"""Validation rules for the ``docmeta`` module: ``validate`` and helpers.

Private module behind the facade ``tools/docmeta.py``. The nine rules
(required-field, version-format, changelog-path-location,
changelog-path-missing, references-non-index, last-modified-deprecated,
unknown-key, type-invalid, spec-refs-shape) and the finding wording are the
preserved behaviour per the module contract (Appendix A1 of the pilot
consensus). Read-only: the only side effect is an ``os.path.isfile`` probe
for the changelog path. ``validate`` never raises for content problems.
"""
from __future__ import annotations

import os

from .model import (
    ARCHIVE_LEGACY_KEYS,
    ARCHIVE_PREFIXES,
    KNOWN_KEYS,
    REQUIRED_KEYS,
    HeaderData,
    _VERSION_RE,
    is_archived,
)


def _finding(rule: str, severity: str, file: str, description: str) -> dict:
    return {"rule": rule, "severity": severity, "file": file, "description": description}


def _required_field_findings(fields: dict, file: str) -> list:
    """Defensive layer: parse_header already enforces the required keys."""
    return [
        _finding("required-field", "high", file,
                 f"required frontmatter key missing: {key}")
        for key in REQUIRED_KEYS
        if key not in fields or fields[key] in (None, "")
    ]


def _version_findings(fields: dict, file: str) -> list:
    """Version must match (X|X.Y|X.Y.Z)(-draft)?; strict types (C3).

    Contract-change C3: no ``str()`` coercion — a ``Version`` that is not a
    string (and not ``None``, which the defensive required-field check owns)
    yields the ``version-format`` finding directly.
    """
    version = fields.get("Version")
    if version is not None and not (
            isinstance(version, str) and _VERSION_RE.match(version)):
        return [_finding(
            "version-format", "high", file,
            f"Version {version!r} does not match (X|X.Y|X.Y.Z)(-draft)?")]
    return []


def _changelog_findings(fields: dict, file: str, root: str) -> list:
    """changelog-path must live under CHANGELOGS/ and exist under root."""
    cl = fields.get("changelog-path")
    if not isinstance(cl, str) or not cl:
        return []
    findings = []
    if not cl.replace("\\", "/").startswith("CHANGELOGS/"):
        findings.append(_finding(
            "changelog-path-location", "medium", file,
            f"changelog-path {cl!r} does not point under CHANGELOGS/"))
    if not os.path.isfile(os.path.join(root, *cl.replace("\\", "/").split("/"))):
        findings.append(_finding(
            "changelog-path-missing", "high", file,
            f"changelog-path {cl!r} does not resolve to an existing file under {root}"))
    return findings


def _references_findings(fields: dict, file: str) -> list:
    """Non-empty references need allow_non_index_paths: true or a canonical index."""
    refs = fields.get("references")
    if not refs:
        return []
    allowed = fields.get("allow_non_index_paths") is True
    doc_id = fields.get("id")
    rel = file.replace("\\", "/")
    is_canonical_index = isinstance(doc_id, str) and rel in (
        f"docs/en/{doc_id}/index.md",
        f"docs/spec/{doc_id}/index.md",
        f"docs/guide/{doc_id}/index.md",
    )
    if allowed or is_canonical_index:
        return []
    return [_finding(
        "references-non-index", "high", file,
        "non-empty references requires allow_non_index_paths: true unless the "
        f"file is the canonical index under docs/en|spec|guide/{doc_id}/ "
        "(documentation-rules §2.1)")]


def _key_findings(fields: dict, file: str, archived: bool) -> list:
    """Unknown keys tolerated, reported low; `Last Modified` deprecated.

    In archived documents ARCHIVE_LEGACY_KEYS are silently tolerated
    (read-only history); every other unknown key still finds.
    """
    findings = []
    for key in fields:
        if key == "Last Modified":
            findings.append(_finding(
                "last-modified-deprecated", "warning", file,
                "`Last Modified` field is deprecated (derived from git; remove it)"))
        elif key not in KNOWN_KEYS:
            if archived and key in ARCHIVE_LEGACY_KEYS:
                continue
            findings.append(_finding(
                "unknown-key", "low", file, f"unknown frontmatter key: {key!r}"))
    return findings


def _type_findings(fields: dict, file: str) -> list:
    """type, when not None, must be a string 'spec' or 'guide' (C3).

    Contract-change C3: a non-string ``type`` (e.g. int, list, bool) yields
    the ``type-invalid`` finding instead of being silently skipped; absent
    or ``None`` ``type`` still yields no finding.
    """
    doc_type = fields.get("type")
    if doc_type is not None and not (
            isinstance(doc_type, str) and doc_type in ("spec", "guide")):
        return [_finding(
            "type-invalid", "high", file,
            f"`type` field has invalid value {doc_type!r}; "
            "expected 'spec' or 'guide'")]
    return []


def _spec_refs_item_findings(item, idx: int, file: str) -> list:
    """One finding per element: non-mapping, or first non-string id/version."""
    if not isinstance(item, dict):
        return [_finding(
            "spec-refs-shape", "high", file,
            f"`spec_refs[{idx}]` must be a mapping {{id, version}}; "
            f"got {type(item).__name__}")]
    for rk in ("id", "version"):
        if rk not in item or not isinstance(item[rk], str):
            return [_finding(
                "spec-refs-shape", "high", file,
                f"`spec_refs[{idx}].{rk}` must be a string; "
                f"got {item.get(rk)!r} ({type(item.get(rk)).__name__})")]
    return []


def _spec_refs_findings(fields: dict, file: str) -> list:
    """spec_refs must be a list of {id: str, version: str} mappings."""
    spec_refs = fields.get("spec_refs")
    if spec_refs is None:
        return []
    if not isinstance(spec_refs, list):
        return [_finding(
            "spec-refs-shape", "high", file,
            f"`spec_refs` must be a list of mappings {{id, version}}; "
            f"got {type(spec_refs).__name__}")]
    findings = []
    for idx, item in enumerate(spec_refs):
        findings.extend(_spec_refs_item_findings(item, idx, file))
    return findings


def validate(header: HeaderData, file: str = "<unknown>", root: str = ".") -> list:
    """Validate a parsed header; returns a list of finding dicts.

    Each finding: {rule, severity (high|medium|low|warning), file, description}.
    Never raises for content problems — only reports. ``file`` is the
    repository-relative document path; ``root`` anchors changelog-path checks.
    """
    fields = header.fields
    findings: list = []
    findings += _required_field_findings(fields, file)
    findings += _version_findings(fields, file)
    findings += _changelog_findings(fields, file, root)
    findings += _references_findings(fields, file)
    findings += _key_findings(fields, file, is_archived(file.replace("\\", "/")))
    findings += _type_findings(fields, file)
    findings += _spec_refs_findings(fields, file)
    return findings