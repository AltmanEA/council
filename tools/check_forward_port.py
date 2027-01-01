#!/usr/bin/env python3
"""check_forward_port.py — forward-port / premise-shift audit.

Usage:
    python3 tools/check_forward_port.py --base <ref> --branch <ref> --path <dir> \\
        [--source <ref>] [--against <dir>] [--root DIR] [--min-len N]
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from check_forward_port_lib.cli import CheckErrorParser, main, parse_args  # noqa: E402,F401
from check_forward_port_lib.gitops import build_added_lines, find_backport_commits, get_branch_files, get_file_lines, get_fix_commits  # noqa: E402,F401
from check_forward_port_lib.rules import check_content, check_premise_shift  # noqa: E402,F401

if __name__ == "__main__":
    main()