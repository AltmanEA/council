"""Plan builder behind the ``bump-version`` facade.

Resolves the document through the manifest facade, validates it, and computes
all new content for the three write targets; performs no filesystem writes.
Precondition order and refusal message wording are preserved verbatim from the
pre-change ``tools/bump_version.py``. ``docmeta`` / ``gen_manifest`` are
consumed only through their facades (module-level imports, attribute calls).
"""
from __future__ import annotations

import os

import docmeta
import gen_manifest

from bump_version_lib.errors import BumpError
from bump_version_lib.textops import (prepend_changelog, read_text,
                                      rewrite_document_version)
from bump_version_lib.versioning import bump_version


def _resolve_entry(root: str, doc_id: str) -> dict:
    """Manifest entry for *doc_id*; refuses on build errors or unknown id."""
    entries, errors = gen_manifest.build_entries(root)
    if errors:
        raise BumpError("manifest build errors: " + "; ".join(str(e) for e in errors))
    entry = next((e for e in entries if e["id"] == doc_id), None)
    if entry is None:
        raise BumpError(f"unknown document id: {doc_id!r} (not in manifest entries)")
    return entry


def _resolve_doc(root: str, entry: dict) -> tuple:
    """``(doc_rel, doc_abs)`` for the manifest entry; the file must exist."""
    doc_rel = entry["path"]
    doc_abs = os.path.join(root, *doc_rel.split("/"))
    if not os.path.isfile(doc_abs):
        raise BumpError(f"manifest path {doc_rel!r} does not resolve under {root}")
    return doc_rel, doc_abs


def _parse_header(doc_abs: str, doc_rel: str):
    """``docmeta.parse_header`` with the DocMetaError wrapped as
    ``filename: reason``."""
    try:
        return docmeta.parse_header(read_text(doc_abs), filename=doc_rel)
    except docmeta.DocMetaError as exc:
        raise BumpError(f"{exc.filename}: {exc.reason}") from exc


def _reject_high_findings(header, doc_rel: str, root: str) -> None:
    """Any ``high`` finding from ``docmeta.validate`` refuses the bump."""
    high = [f for f in docmeta.validate(header, file=doc_rel, root=root)
            if f["severity"] == "high"]
    if high:
        raise BumpError("high findings refuse the bump: "
                        + "; ".join(f"{f['rule']}: {f['description']}" for f in high))


def _checked_version(header) -> str:
    """Version field of the parsed header, format-checked against the
    docmeta facade regex contract (transitional alias ``_VERSION_RE``)."""
    version = str(header.fields["Version"])
    if not docmeta._VERSION_RE.match(version):
        raise BumpError(f"Version {version!r} does not match docmeta._VERSION_RE")
    return version


def _resolve_changelog(root: str, header) -> tuple:
    """``(cl_rel, cl_abs)`` from the frontmatter changelog-path; the file
    must exist."""
    cl_rel = str(header.fields["changelog-path"])
    cl_abs = os.path.join(root, *cl_rel.replace("\\", "/").split("/"))
    if not os.path.isfile(cl_abs):
        raise BumpError(f"changelog-path {cl_rel!r} does not resolve to an existing file")
    return cl_rel, cl_abs


def _rewrite_and_verify(doc_abs: str, doc_rel: str, new_version: str) -> str:
    """Rewritten document text; the rewrite must still parse and carry the
    planned version (pre-write self-consistency check)."""
    doc_new = rewrite_document_version(read_text(doc_abs), new_version, doc_rel)
    try:
        check = docmeta.parse_header(doc_new, filename=doc_rel)
    except docmeta.DocMetaError as exc:
        raise BumpError(f"{exc.filename}: rewritten document no longer parses: {exc.reason}") from exc
    if str(check.fields["Version"]) != new_version:
        raise BumpError("internal error: rewritten Version != planned new version")
    return doc_new


def build_plan(root: str, doc_id: str, kind: str, note: str) -> dict:
    """Resolve targets and compute all new content; no filesystem writes.

    Raises BumpError on any usage/validation/precondition failure.
    """
    entry = _resolve_entry(root, doc_id)
    doc_rel, doc_abs = _resolve_doc(root, entry)
    header = _parse_header(doc_abs, doc_rel)
    _reject_high_findings(header, doc_rel, root)
    version = _checked_version(header)
    cl_rel, cl_abs = _resolve_changelog(root, header)
    new_version = bump_version(version, kind)
    entry_line = f"<!-- CHANGES v{new_version}: {note} -->"
    doc_new = _rewrite_and_verify(doc_abs, doc_rel, new_version)
    return {
        "root": root, "id": doc_id, "kind": kind,
        "old_version": version, "new_version": new_version,
        "doc_rel": doc_rel, "doc_abs": doc_abs, "doc_new": doc_new,
        "cl_rel": cl_rel, "cl_abs": cl_abs,
        "cl_new": prepend_changelog(read_text(cl_abs), entry_line),
        "cl_entry_line": entry_line,
        "manifest_abs": os.path.join(root, "docs-manifest.yaml"),
    }