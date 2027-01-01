"""DIST-SOURCE reading and v1/anchor exemption for the check-engine-sync module.

Verbatim behaviour from the pre-split monolith ``tools/check_engine_sync.py``:
``find_dist_source`` open errors propagate (not caught — parked observation);
the isfile guard keeps a directory named DIST-SOURCE away from ``open()``.
"""
from __future__ import annotations

import os

from check_engine_sync_lib.constants import _V1_EXEMPT_TAGS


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


def engine_dir_v1_exempt(engine_dir):
    """(exempt, tag): DIST-SOURCE ``tag=`` of engine_dir denotes a frozen
    v1/anchor engine (origin/… or a v1/v2-pre-dev alias)."""
    ds = find_dist_source(engine_dir)
    if not ds:
        return (False, None)
    tag = ds.get("tag", "")
    exempt = tag.startswith("origin/") or tag in _V1_EXEMPT_TAGS
    return (exempt, tag)