"""Post-write self-check behind the ``bump-version`` facade.

Run after all three writes have landed; raises BumpError on any mismatch so
the caller can roll back. Every check and message is preserved verbatim from
the pre-change ``tools/bump_version.py``. ``docmeta`` / ``gen_manifest`` are
consumed only through their facades (module-level imports, attribute calls),
so ``mock.patch("gen_manifest.generate", ...)`` observes the call.
"""
from __future__ import annotations

import docmeta
import gen_manifest

from bump_version_lib.errors import BumpError
from bump_version_lib.textops import read_text


def _check_document(plan: dict) -> None:
    """The rewritten document still parses and carries the planned version,
    with no ``high`` finding after the rewrite."""
    try:
        header = docmeta.parse_header(read_text(plan["doc_abs"]), filename=plan["doc_rel"])
    except docmeta.DocMetaError as exc:
        raise BumpError(f"post-check parse failed: {exc.filename}: {exc.reason}") from exc
    if str(header.fields["Version"]) != plan["new_version"]:
        raise BumpError("post-check: document Version != planned new version")
    high = [f["rule"] for f in docmeta.validate(header, file=plan["doc_rel"], root=plan["root"])
            if f["severity"] == "high"]
    if high:
        raise BumpError("post-check: high findings after rewrite: " + "; ".join(high))


def _check_changelog(plan: dict) -> None:
    """The new changelog entry is the first line of the changelog file."""
    lines = read_text(plan["cl_abs"]).splitlines()
    if not lines or lines[0] != plan["cl_entry_line"]:
        raise BumpError("post-check: new changelog entry is not the first line")


def _check_manifest(plan: dict, manifest_text: str) -> None:
    """The regenerated manifest has no errors, is byte-identical to what was
    written, and its entry for the id carries the new version."""
    regenerated, errors = gen_manifest.generate(plan["root"])
    if errors:
        raise BumpError("post-check: manifest regeneration errors: "
                        + "; ".join(str(e) for e in errors))
    if regenerated != manifest_text:
        raise BumpError("post-check: regenerated manifest is not byte-identical to written")
    entries, _ = gen_manifest.build_entries(plan["root"])
    entry = next((e for e in entries if e["id"] == plan["id"]), None)
    if entry is None or entry["version"] != plan["new_version"]:
        raise BumpError("post-check: manifest version for id does not match new version")


def post_check(plan: dict, manifest_text: str) -> None:
    """Self-check after all writes; raises BumpError on any failure."""
    _check_document(plan)
    _check_changelog(plan)
    _check_manifest(plan, manifest_text)