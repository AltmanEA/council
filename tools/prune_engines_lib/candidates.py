"""Candidate collection (dirs with DIST-SOURCE, newest-first) and keep rules."""
from __future__ import annotations

import datetime
import os

from prune_engines_lib.sources import (
    find_dist_source,
    has_git_tag,
    parse_generated_ts,
)


def _dir_mtime_ts(dpath):
    """Dir mtime as aware UTC datetime; OSError → datetime.MINYEAR UTC."""
    try:
        mtime = os.path.getmtime(dpath)
        return datetime.datetime.fromtimestamp(
            mtime, datetime.timezone.utc
        )
    except OSError:
        return datetime.datetime(
            datetime.MINYEAR, 1, 1, tzinfo=datetime.timezone.utc
        )


def collect_candidates(engine_root):
    """Dirs under engine_root with a DIST-SOURCE dict, newest-first.

    Timestamp: parsed ``generated=`` when present, else dir-mtime fallback.
    Foreign dirs (no DIST-SOURCE) are never included.
    """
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
            ts = _dir_mtime_ts(dpath)
        candidates.append((ts, name, ds))
    # Sort newest-first
    candidates.sort(reverse=True, key=lambda x: x[0])
    return candidates


def select_to_prune(candidates, root, newest_keep, keep_names):
    """Apply keep rules in sorted order; return [(name, ds)] to prune.

    Per candidate: keep-name keeper → kept_count += 1; kept_count below
    the newest floor → kept_count += 1; existing local git tag →
    kept_count += 1; otherwise pruned.
    """
    kept_count = 0
    to_prune = []
    for _ts, name, ds in candidates:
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
    return to_prune