"""Write orchestration behind the ``bump-version`` facade.

Normative write order (document, changelog, manifest), in-memory snapshot of
the three originals, explicit rollback on any failure, and the plan report —
all preserved verbatim from the pre-change ``tools/bump_version.py``.
``gen_manifest`` / ``postcheck`` are consumed through the module attributes so
``mock.patch("gen_manifest.generate", ...)`` observes the call.
"""
from __future__ import annotations

import os
import sys

import gen_manifest

from bump_version_lib.errors import BumpError
from bump_version_lib.postcheck import post_check
from bump_version_lib.textops import atomic_write


def restore(written: list, originals: dict) -> None:
    """Roll back every already-written file from its in-memory original
    (reverse order); a file that did not exist before is deleted."""
    for path in reversed(written):
        raw = originals[path]
        if raw is None:
            if os.path.exists(path):
                os.remove(path)
        else:
            atomic_write(path, raw)


def report(plan: dict, dry: bool) -> None:
    """Print the plan report; ``dry`` runs print the DRY RUN header first."""
    if dry:
        print("DRY RUN — no files will be changed")
    print(f"{plan['id']}: {plan['old_version']} -> {plan['new_version']} ({plan['kind']})")
    print(f"  document:  {plan['doc_rel']}  (Version line only)")
    print(f"  changelog: {plan['cl_rel']}  (prepend, newest-first)")
    print(f"    + {plan['cl_entry_line']}")
    print("  manifest:  docs-manifest.yaml  (regenerated via gen_manifest)")


def _snapshot(originals: dict, targets: list) -> None:
    """Read each target's raw bytes; a missing file is snapshotted as None."""
    for path in targets:
        if os.path.isfile(path):
            with open(path, "rb") as fh:
                originals[path] = fh.read()
        else:
            originals[path] = None


def _write_artifacts(plan: dict, written: list) -> str:
    """Write document and changelog, then regenerate and write the manifest
    (always last); returns the regenerated manifest text."""
    for path, data in ((plan["doc_abs"], plan["doc_new"]),
                       (plan["cl_abs"], plan["cl_new"])):
        atomic_write(path, data.encode("utf-8"))
        written.append(path)
    # (3) manifest — always last; abort (rollback) on build errors
    manifest_text, errors = gen_manifest.generate(plan["root"])
    if errors:
        raise BumpError("manifest regeneration failed: "
                        + "; ".join(str(e) for e in errors))
    atomic_write(plan["manifest_abs"], manifest_text.encode("utf-8"))
    written.append(plan["manifest_abs"])
    return manifest_text


def execute(plan: dict) -> int:
    """Apply the plan with the normative write order and explicit rollback."""
    targets = [plan["doc_abs"], plan["cl_abs"], plan["manifest_abs"]]
    originals = {}
    _snapshot(originals, targets)
    written: list = []
    try:
        manifest_text = _write_artifacts(plan, written)
        post_check(plan, manifest_text)
    except BaseException as exc:
        restore(written, originals)
        print(f"ERROR: {exc}; all files rolled back", file=sys.stderr)
        return 2
    report(plan, dry=False)
    return 0