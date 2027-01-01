"""Premise-shift and content rules for the check-forward-port module.

Verbatim behaviour from the pre-split monolith ``tools/check_forward_port.py``
(behaviour-preserving re-layout; parked observations kept as-is:
``check_content`` accepts ``min_len`` and does not use it).
"""
from __future__ import annotations

import re

from check_forward_port_lib.gitops import get_branch_files, get_file_lines


def check_premise_shift(body_lines):
    """Return True if premise-shift trailer is valid, False otherwise.

    body_lines: list of lines from commit body (after subject).
    """
    for line in body_lines:
        if line.startswith("premise-shift: "):
            val = line[len("premise-shift: "):]
            if val == "none":
                return True
            if re.match(r'^affects=.+$', val):
                return True
    return False


def check_content(add_lines, branch, against, root, min_len):
    """Check that all added lines exist somewhere in branch --against tree.

    Returns (all_present, missing_count).
    """
    if not add_lines:
        return True, 0

    files_in_tree = get_branch_files(branch, against, root)

    # Collect all stripped lines from all files
    all_lines = set()
    for fpath in files_in_tree:
        content_lines = get_file_lines(branch, fpath, root)
        all_lines.update(content_lines)

    missing = 0
    for line in add_lines:
        if line not in all_lines:
            missing += 1
    return missing == 0, missing