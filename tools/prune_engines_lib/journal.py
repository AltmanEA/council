"""Append-only journal writes under ``.engine/`` (consensus D6)."""
from __future__ import annotations

import os


def write_journal(engine_root, to_prune, effective_keep, timestamp):
    """Append one line per candidate to ``<engine_root>/.prune.log``."""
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