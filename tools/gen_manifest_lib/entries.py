"""Corpus traversal and manifest entry building (manifest module, private).

Walks ``docs/spec`` (type ``spec``), ``docs/guide`` (type ``guide``) and
legacy ``docs/en`` (type ``spec``) under ``root`` in that fixed order;
missing roots are skipped; only ``.md`` files, deterministic sorted paths.
Parses each document through the ``docmeta`` facade (never ``docmeta_lib``);
``(type, id)`` must be unique — first entry wins, the later one is skipped
with only a typed ``ManifestError(kind="duplicate", filename=rel, reason=...)``
(the skipped duplicate file's ``rel``; ``str(err)`` keeps the ``"<rel>:
<reason>"`` text — contract-change C2) appended to ``errors``; per
contract-change C8-B ``build_entries`` writes nothing to ``stderr`` (the
``ERROR`` lines are printed by ``check``/``write`` via ``print_errors``).
Entries are finally sorted
ascending by ``id``.

``docmeta`` is imported through its facade with ``tools/`` on ``sys.path``
(the facade ``tools/gen_manifest.py`` performs that import-time side effect
before importing this module). A file that cannot be read or decoded
(``UnicodeDecodeError`` / ``OSError``, contract-change C1) is recorded as a
``ManifestError(kind="read", ...)`` and skipped — never a traceback.
Per contract-change C5 every ``errors`` element is a typed ``ManifestError``
(``kind`` ``"parse"`` | ``"read"`` | ``"duplicate"``), never a plain string.
Per contract-change C3 there is no ``str()`` coercion in ``build_entries``:
the string schema fields come straight from ``docmeta.parse_header``, which
owns strict types (numeric ``Version`` normalized to a string; non-string
schema fields raise ``DocMetaError`` and follow the ``"parse"`` error path).
"""
from __future__ import annotations

import os

import docmeta  # noqa: E402
from docmeta import DocMetaError  # noqa: E402

from .errors import ManifestError

#: Fixed traversal order: (docs/ subdir, entry type). Legacy ``en`` tree
#: keeps type ``spec`` (M1 dual-tree redesign).
TREES = (("spec", "spec"), ("guide", "guide"), ("en", "spec"))


def _walk(root: str, sub: str) -> list:
    """All .md files under <root>/<sub>, deterministic (sorted) order."""
    base = os.path.join(root, sub)
    if not os.path.isdir(base):
        return []
    paths = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames.sort()
        for name in sorted(filenames):
            if name.endswith(".md"):
                paths.append(os.path.join(dirpath, name))
    return sorted(paths)


def _make_entry(rel: str, header, typ: str) -> dict:
    """Entry dict with the fixed key order; optional keys only when truthy.

    Contract-change C3: the string schema fields are taken from the parsed
    docmeta header as-is (no ``str()`` coercion here — strict types are owned
    by ``docmeta.parse_header``).
    """
    f = header.fields
    entry = {
        "id": f["id"],
        "path": rel,
        "title": f.get("title") or header.h1_title,
        "version": f["Version"],
        "status": f["Status"],
        "abstraction": f["Abstraction"],
        "type": typ,
    }
    if f.get("spec_refs"):
        entry["spec_refs"] = list(f["spec_refs"])
    if f.get("changelog-path"):
        entry["changelog-path"] = f["changelog-path"]
    if f.get("references"):
        entry["references"] = list(f["references"])
    if f.get("allow_non_index_paths") is True:
        entry["allow_non_index_paths"] = True
    # No has_translation — retired from schema (M1).
    return entry


def _collect_one(root: str, abs_path: str, typ: str,
                 entries: list, errors: list, seen: dict) -> None:
    """Parse one file; append its entry (unless duplicate) or record error."""
    rel = os.path.relpath(abs_path, root).replace("\\", "/")
    try:
        with open(abs_path, encoding="utf-8") as fh:
            text = fh.read()
        header = docmeta.parse_header(text, filename=rel)
    except DocMetaError as exc:
        errors.append(ManifestError(kind="parse", filename=exc.filename,
                                    reason=exc.reason))
        return
    except (UnicodeDecodeError, OSError) as exc:
        errors.append(ManifestError(kind="read", filename=rel, reason=str(exc)))
        return
    entry = _make_entry(rel, header, typ)
    dup_key = (entry["type"], entry["id"])
    if dup_key in seen:
        reason = (f"duplicate (type={typ!r}, id={entry['id']!r}) "
                  f"conflicts with {seen[dup_key]}")
        errors.append(ManifestError(kind="duplicate", filename=rel,
                                    reason=reason))
        return
    seen[dup_key] = rel
    entries.append(entry)


def build_entries(root: str) -> tuple[list[dict], list[ManifestError]]:
    """Build manifest entry dicts from the corpus under ``root``.

    Returns (entries, errors); errors is a list of typed ``ManifestError``
    objects (contract-change C5: parse failures, read failures, and skipped
    duplicates; ``str(err)`` keeps the former ``"<rel>: <reason>"`` text — the
    duplicate error names the skipped duplicate file's ``rel``). entries is
    sorted by id.
    """
    entries = []
    errors = []
    seen: dict[tuple[str, str], str] = {}  # (type, id) -> path for dup detection
    for subdir, typ in TREES:
        for abs_path in _walk(root, os.path.join("docs", subdir)):
            _collect_one(root, abs_path, typ, entries, errors, seen)
    entries.sort(key=lambda e: e["id"])
    return entries, errors