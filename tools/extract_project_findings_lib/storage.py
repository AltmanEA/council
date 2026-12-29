"""File writes: dedup-candidate append and atomic replace (verbatim)."""
from __future__ import annotations

import os
import tempfile


def _write_dedup_candidate(candidate_summary: str, candidate_impact: str,
                           matched_bid: str, dedup_file_path: str) -> None:
    """Append a DEDUP-CANDIDATE block to *dedup_file_path*."""
    content = (f"## DEDUP-CANDIDATE\n\n"
               f"- summary: {candidate_summary}\n"
               f"- matched_vs: {matched_bid}\n")
    with open(dedup_file_path, "a", encoding="utf-8") as fh:
        fh.write(content)


def _atomic_write(path: str, content: str) -> None:
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise