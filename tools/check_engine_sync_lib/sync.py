"""Engine-pin sync verdict logic for the check-engine-sync module.

Behaviour-preserving split of the pre-split monolith's ``check_engine_sync``
into cohesive helpers (each ≤30 code lines): exact details strings, spacing
and decision order unchanged. The monolith's duplicate short_pin recompute
(behaviourally identical) collapses into the single computation above the
decision block.
"""
from __future__ import annotations

import datetime
import os

from check_engine_sync_lib.dist_source import find_dist_source
from check_engine_sync_lib.gitops import resolve_ref_commit


def _auto_pick_engine_dir(root):
    """First DIST-SOURCE-bearing dir under root/.engine/ (lexicographic)."""
    engine_root = os.path.join(root, ".engine")
    if not os.path.isdir(engine_root):
        return None
    candidates = sorted(
        os.path.join(engine_root, d)
        for d in os.listdir(engine_root)
        if os.path.isdir(os.path.join(engine_root, d))
    )
    for d in candidates:
        ds = os.path.join(d, "DIST-SOURCE")
        if os.path.isfile(ds):
            return d
    return None


def _generated_is_stale(generated_str):
    """True when a parseable generated timestamp is older than 14 days UTC."""
    if not generated_str:
        return False
    try:
        gen_time = datetime.datetime.strptime(
            generated_str, "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=datetime.timezone.utc)
        now = datetime.datetime.now(datetime.timezone.utc)
        age = (now - gen_time).total_seconds()
    except (ValueError, TypeError):
        return False
    return age > 14 * 24 * 3600


def _verdict(verdict, engine_dir, pin_tag, short_pin, current_commit):
    """Verdict tuple with the contract details format (exit code always 0)."""
    return (verdict,
            f"dir={engine_dir} pin={pin_tag}@{short_pin} "
            f"current={current_commit}", 0)


def check_engine_sync(engine_dir, ref, root):
    """Main check logic. Returns (verdict, details_string, exit_code)."""
    root = root or os.getcwd()

    # Determine engine directory if not specified
    if not engine_dir:
        engine_dir = _auto_pick_engine_dir(root)

    if not engine_dir:
        return ("MISSING", "dir=none pin=none current=none", 0)

    ds = find_dist_source(engine_dir)
    if ds is None:
        return ("MISSING", f"dir={engine_dir} pin=none current=none", 0)

    pin_tag = ds.get("tag", "unknown")
    pin_commit = ds.get("commit", "")
    short_pin = pin_commit[:8] if pin_commit else "unknown"
    generated_str = ds.get("generated", "")

    # Resolve current commit from ref (with pin tag fallback)
    current_commit = resolve_ref_commit(
        ref, root, pin_tag=pin_tag if pin_tag != "unknown" else None)
    if current_commit is None:
        return ("MISSING",
                f"dir={engine_dir} pin={pin_tag}@{short_pin} "
                f"current=none", 0)

    # Compare commits (short form); OK precedence over STALE
    if pin_commit and current_commit and pin_commit[:8] == current_commit:
        return _verdict("OK", engine_dir, pin_tag, short_pin, current_commit)
    if _generated_is_stale(generated_str):
        return _verdict("STALE", engine_dir, pin_tag, short_pin,
                        current_commit)
    return _verdict("MISMATCH", engine_dir, pin_tag, short_pin,
                    current_commit)