"""DIST-SOURCE parsing, generated-timestamp parsing, git-tag probe, UTC clock."""
from __future__ import annotations

import datetime
import os
import subprocess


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