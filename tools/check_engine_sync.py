#!/usr/bin/env python3
"""check_engine_sync.py — advisory engine-pin consistency check.

Usage:
    python3 tools/check_engine_sync.py [--engine-dir DIR] [--ref REF] [--root DIR]

Reads DIST-SOURCE from the engine directory, resolves the expected commit from
the git ref, and emits a single-line verdict:

    engine-sync: OK|MISMATCH|STALE|MISSING | dir=... pin=... current=...

Verdicts:
    OK       pin commit == resolved ref commit
    MISMATCH DIST-SOURCE commit differs from resolved ref commit
    STALE    same as MISMATCH but generated timestamp > 14 days old
             (STALE replaces MISMATCH when age > 14 days)
    MISSING  no DIST-SOURCE found / engine dir absent

Exit codes:
    0  verdict emitted (always, warn-only per OP-1)
    2  usage error (bad flags)

Output: engine-sync line first; then an advisory engine-links line
(OK | BROKEN <n> | <files…> | SKIPPED <reason>) — second-pass link check of
the materialized engine tree and the draft/ working copy per
documentation-rules §7.9 (consensus sess-fix-engine-links). Exit code is
never affected (never-gating). Never writes, never modifies.

Ref resolution:
    --ref  default v1-latest (falls back to v1-stable if v1-latest missing).
    Resolution:  git rev-parse <ref>^{commit}
    Tolerates missing refs / detached HEAD → MISSING or ERROR line, exit 0.
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys


def _run(cmd, cwd=None, check=False):
    """Run a command; return CompletedProcess."""
    return subprocess.run(
        cmd, capture_output=True, text=True, cwd=cwd, check=check,
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Advisory engine-pin consistency check.",
    )
    parser.add_argument(
        "--engine-dir", default=None,
        help="Engine directory containing DIST-SOURCE.",
    )
    parser.add_argument(
        "--ref", default="v1-latest",
        help="Git ref to resolve against (default: v1-latest).",
    )
    parser.add_argument(
        "--root", default=None,
        help="Git repository root (default: cwd).",
    )
    return parser.parse_args()


def find_dist_source(engine_dir):
    """Read DIST-SOURCE from the engine dir. Returns parsed dict or None."""
    if not engine_dir or not os.path.isdir(engine_dir):
        return None
    ds_path = os.path.join(engine_dir, "DIST-SOURCE")
    if not os.path.isfile(ds_path):
        return None
    result = {}
    with open(ds_path) as f:
        for line in f:
            line = line.strip()
            if "=" in line:
                key, val = line.split("=", 1)
                result[key.strip()] = val.strip()
    return result if result else None


def resolve_ref_commit(ref, root, pin_tag=None):
    """Resolve a git ref to its commit SHA. Returns sha8 string or None.
    
    Falls back to pin_tag (from DIST-SOURCE) if the primary ref fails.
    """
    if not root:
        root = os.getcwd()
    for candidate in [ref] + ([pin_tag] if pin_tag else []):
        try:
            out = _run(
                ["git", "rev-parse", candidate + "^{commit}"],
                cwd=root, check=True,
            )
            sha = out.stdout.strip()
            return sha[:8]
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
    return None


def check_engine_sync(engine_dir, ref, root):
    """Main check logic. Returns (verdict, details_string, exit_code)."""
    root = root or os.getcwd()

    # Determine engine directory if not specified
    if not engine_dir:
        # Find first DIST-SOURCE under root/.engine/ lexicographically
        engine_root = os.path.join(root, ".engine")
        if os.path.isdir(engine_root):
            candidates = sorted(
                os.path.join(engine_root, d)
                for d in os.listdir(engine_root)
                if os.path.isdir(os.path.join(engine_root, d))
            )
            for d in candidates:
                ds = os.path.join(d, "DIST-SOURCE")
                if os.path.isfile(ds):
                    engine_dir = d
                    break

    if not engine_dir:
        return (
            "MISSING",
            f"dir=none pin=none current=none",
            0,
        )

    ds = find_dist_source(engine_dir)
    if ds is None:
        return (
            "MISSING",
            f"dir={engine_dir} pin=none current=none",
            0,
        )

    pin_tag = ds.get("tag", "unknown")
    pin_commit = ds.get("commit", "")
    short_pin = pin_commit[:8] if pin_commit else "unknown"
    generated_str = ds.get("generated", "")

    # Resolve current commit from ref (with pin tag fallback)
    current_commit = resolve_ref_commit(ref, root, pin_tag=pin_tag if pin_tag != "unknown" else None)

    if current_commit is None:
        return (
            "MISSING",
            f"dir={engine_dir} pin={pin_tag}@{short_pin} current=none",
            0,
        )

    # Check generated age for STALE detection
    is_stale = False
    if generated_str:
        try:
            gen_time = datetime.datetime.strptime(
                generated_str, "%Y-%m-%dT%H:%M:%SZ"
            ).replace(tzinfo=datetime.timezone.utc)
            now = datetime.datetime.now(datetime.timezone.utc)
            age = (now - gen_time).total_seconds()
            if age > 14 * 24 * 3600:
                is_stale = True
        except (ValueError, TypeError):
            pass

    # Compare commits (short form comparison)
    short_pin = pin_commit[:8] if pin_commit else "unknown"
    if pin_commit and current_commit and pin_commit[:8] == current_commit:
        return (
            "OK",
            f"dir={engine_dir} pin={pin_tag}@{short_pin} current={current_commit}",
            0,
        )

    if is_stale:
        return (
            "STALE",
            f"dir={engine_dir} pin={pin_tag}@{short_pin} current={current_commit}",
            0,
        )

    return (
        "MISMATCH",
        f"dir={engine_dir} pin={pin_tag}@{short_pin} current={current_commit}",
        0,
    )


#: Engine-source markdown link token: a backticked path ending .md, capturing
#: an optional draft/ or ../docs/ prefix (documentation-rules §7.9 forbidden
#: forms). Conservative by design (advisory, never-gating): only backticked
#: .md tokens are inspected, so prose mentions and bare filenames are untouched.
_ENGINE_LINK_RE = re.compile(r"`((?:\.\./docs/|draft/)[A-Za-z0-9._/-]+\.md)`")

#: Bare sibling-form engine link (backticked bare filename ending .md —
#: no directory separator). Checked only against the known-engine-name set.
_BARE_LINK_RE = re.compile(r"`([A-Za-z0-9._-]+\.md)`")

#: Repo-root-absolute spec reference (canonical §7.9 form), checked resolvable.
_SPEC_REF_RE = re.compile(r"`(docs/spec/[A-Za-z0-9._/-]+\.md)`")


def _scan_link_file(path, root, siblings, engine_names):
    """Broken-link tokens in one engine file (documentation-rules §7.9).

    A backticked `draft/…md` or `../docs/…md` token is always forbidden.
    A `docs/spec/…md` token is broken when it does not exist under the repo
    root.  A bare sibling token is broken only when it names an engine file
    (known engine-name set) absent from this space — session-artifact names
    (task-brief.md, consensus-doc.md, …) are runtime files, not engine links.
    Returns list of "file: token" strings."""
    findings = []
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError):
        return findings
    rel = os.path.relpath(path, root)
    for m in _ENGINE_LINK_RE.finditer(text):
        findings.append(f"{rel}: {m.group(1)}")
    for m in _SPEC_REF_RE.finditer(text):
        if not os.path.isfile(os.path.join(root, *m.group(1).split("/"))):
            findings.append(f"{rel}: {m.group(1)} (missing under repo root)")
    for m in _BARE_LINK_RE.finditer(text):
        name = m.group(1)
        if name in engine_names and name not in siblings:
            findings.append(f"{rel}: {name} (engine sibling missing here)")
    return findings


#: DIST-SOURCE tags whose engine tree is frozen operational history — the advisory
#: engine-links pass skips scanning them so a v1-pinned run does not false-fail on
#: known-good v1 content that legitimately carries ../docs refs (consensus
#: sess-fix-gate-preflight-links REC-1; same exempt set as check_all.py
#: _engine_link_source_spaces and check_gate_preflight.py).
_V1_EXEMPT_TAGS = {"v1-latest", "v1-stable", "v2-pre-dev"}


def engine_dir_v1_exempt(engine_dir):
    """(exempt, tag): DIST-SOURCE ``tag=`` of engine_dir denotes a frozen
    v1/anchor engine (origin/… or a v1/v2-pre-dev alias)."""
    ds = find_dist_source(engine_dir)
    if not ds:
        return (False, None)
    tag = ds.get("tag", "")
    exempt = tag.startswith("origin/") or tag in _V1_EXEMPT_TAGS
    return (exempt, tag)


def check_engine_links(engine_dir, root):
    """Advisory two-pass engine-link check (consensus sess-fix-engine-links C-4).

    Pass 1: materialized engine tree (if dir given/present); pass 2: the draft/
    working copy (if present). Both spaces share the sibling-resolution model of
    gen_engine.sh (source prefix stripped, files materialize as siblings), so
    forbidden prefix forms, unresolvable repo-root spec references and missing
    engine siblings surface identically in either. Returns a list of
    human-readable "file: token" broken-link strings; empty when all engine
    links resolve. Never raises, never writes, never gates."""
    spaces = []
    if engine_dir and os.path.isdir(engine_dir):
        spaces.append(engine_dir)
    draft = os.path.join(root, "draft")
    if os.path.isdir(draft):
        spaces.append(draft)
    # Known engine-name set: engine files that exist in ANY scanned space.
    engine_names = set()
    space_names = {}
    for space in spaces:
        try:
            names = {n for n in os.listdir(space) if n.endswith(".md")}
        except OSError:
            names = set()
        space_names[space] = names
        engine_names |= names
    broken = []
    for space in spaces:
        for n in sorted(space_names.get(space, ())):
            broken.extend(_scan_link_file(os.path.join(space, n), root,
                                          space_names[space], engine_names))
    # dedup preserve order
    seen = set()
    out = []
    for b in broken:
        if b not in seen:
            seen.add(b)
            out.append(b)
    return out


def main():
    args = parse_args()

    engine_dir = args.engine_dir
    ref = args.ref
    root = args.root

    verdict, details, exit_code = check_engine_sync(engine_dir, ref, root)

    line = f"engine-sync: {verdict} | {details}"
    print(line, flush=True)

    # Advisory engine-link check (consensus sess-fix-engine-links, C-4):
    # pass-1 the materialized engine tree (when present), pass-2 the draft/
    # working copy. Second output line; exit code stays 0 (never-gating). A
    # v1/anchor-pinned engine is exempt (REC-1, consensus sess-fix-gate-preflight-links):
    # frozen operational history legitimately carries ../docs refs, so reporting
    # them is false-positive noise — surface SKIPPED instead.
    if args.engine_dir and not os.path.isdir(args.engine_dir):
        print(f"engine-links: SKIPPED | engine dir absent: {args.engine_dir}",
              flush=True)
    elif args.engine_dir and engine_dir_v1_exempt(args.engine_dir)[0]:
        tag = engine_dir_v1_exempt(args.engine_dir)[1]
        print(f"engine-links: SKIPPED | v1 exempt (tag={tag})", flush=True)
    else:
        broken = check_engine_links(args.engine_dir, root or os.getcwd())
        if broken:
            print(f"engine-links: BROKEN {len(broken)} | " +
                  "; ".join(broken[:5]), flush=True)
        else:
            print("engine-links: OK", flush=True)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
