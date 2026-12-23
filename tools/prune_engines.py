#!/usr/bin/env python3
"""prune_engines.py — deterministic dev-prune of stale materialized engines.

Advisory never-gating cleanup of engine directories under ``ROOT/.engine/``
(gen_engine.sh materializations, identified by a DIST-SOURCE record): dry-run
by default, ``--apply`` deletes stale dirs after appending one journal line
each to ``ROOT/.engine/.prune.log`` (append-only evidence of what was removed
and why). Consensus sess-v4-docsep D6/AI-5: cleanup removes the
materialized catalog only — the pin itself stays reproducible, so evidence
must survive via the journal. Foreign dirs (no DIST-SOURCE) are never
touched; dirs protected by --keep-name, the --keep newest floor, or an
existing local git tag are kept. Missing ``.engine/`` is a silent exit 0."""
from __future__ import annotations

import argparse
import datetime
import os
import shutil
import subprocess
import sys


def parse_args():
    parser = argparse.ArgumentParser(
        description="Prune stale engine dirs under ROOT/.engine/ "
                    "(dry-run by default).")
    parser.add_argument("--root", required=True, help="Repository root.")
    parser.add_argument("--apply", action="store_true",
                        help="Actually delete (default: dry-run).")
    parser.add_argument("--keep", type=int, default=1,
                        help="Number of newest engines to keep (floor: 1).")
    parser.add_argument("--keep-name", action="append", default=[],
                        metavar="NAME",
                        help="Engine dir name to always keep (repeatable).")
    return parser.parse_args()


def find_dist_source(engine_dir):
    """Parse key=value DIST-SOURCE file; returns dict or None if absent."""
    path = os.path.join(engine_dir, "DIST-SOURCE")
    if not os.path.isfile(path):
        return None
    result = {}
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if "=" in line:
                    key, val = line.split("=", 1)
                    result[key.strip()] = val.strip()
    except OSError:
        return None
    return result or None


def parse_generated_ts(ds):
    """Parse generated= as ISO8601 Z timestamp; returns aware datetime or None."""
    gen_str = ds.get("generated", "")
    if not gen_str:
        return None
    try:
        return datetime.datetime.strptime(
            gen_str, "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=datetime.timezone.utc)
    except (ValueError, TypeError):
        return None


def has_git_tag(root, name):
    """Check if `name` is an existing local git tag; True/False, never crash."""
    try:
        proc = subprocess.run(
            ["git", "tag", "--list", name],
            capture_output=True, text=True, cwd=root, timeout=5,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return True
        return False
    except (subprocess.TimeoutExpired, OSError, Exception):
        return False  # git missing or failed → treat as untagged


def utc_now_iso():
    """Return current UTC time as ISO8601 Z string."""
    now = datetime.datetime.now(datetime.timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    args = parse_args()
    root = args.root
    engine_root = os.path.join(root, ".engine")

    # Silent exit if .engine/ absent
    if not os.path.isdir(engine_root):
        sys.exit(0)

    # Collect candidates: dirs with DIST-SOURCE
    candidates = []
    for name in sorted(os.listdir(engine_root)):
        dpath = os.path.join(engine_root, name)
        if not os.path.isdir(dpath):
            continue
        ds = find_dist_source(dpath)
        if ds is None:
            continue  # foreign dir, never touch
        ts = parse_generated_ts(ds)
        if ts is None:
            # fallback: use dir mtime
            try:
                mtime = os.path.getmtime(dpath)
                ts = datetime.datetime.fromtimestamp(
                    mtime, datetime.timezone.utc
                )
            except OSError:
                ts = datetime.datetime(
                    datetime.MINYEAR, 1, 1, tzinfo=datetime.timezone.utc
                )
        candidates.append((ts, name, ds))

    # Sort newest-first
    candidates.sort(reverse=True, key=lambda x: x[0])

    # Determine kept set
    keep_names = set(args.keep_name)
    newest_keep = max(1, args.keep)  # floor: at least 1 survives

    kept_count = 0
    to_prune = []
    for idx, (ts, name, ds) in enumerate(candidates):
        if name in keep_names:
            kept_count += 1
            continue
        if kept_count < newest_keep:
            kept_count += 1
            continue
        if has_git_tag(root, name):
            kept_count += 1
            continue
        to_prune.append((name, ds))

    # Execute
    if args.apply and to_prune:
        timestamp = utc_now_iso()
        effective_keep = newest_keep
        # Journal: single append-only file under .engine/ (consensus D6).
        journal_path = os.path.join(engine_root, ".prune.log")
        with open(journal_path, "a") as jf:
            for name, ds in to_prune:
                tag = ds.get("tag", "-")
                commit_full = ds.get("commit", "")
                sha7 = commit_full[:7] if commit_full else "-"
                jf.write(
                    f"{timestamp} prune {name} tag={tag} "
                    f"commit={sha7} kept={effective_keep}\n"
                )
        for name, _ in to_prune:
            shutil.rmtree(os.path.join(engine_root, name))

    elif not args.apply:
        # Dry-run: print each deletion, write nothing
        for name, _ in to_prune:
            print(f"would prune: {name}", flush=True)

    sys.exit(0)


if __name__ == "__main__":
    main()