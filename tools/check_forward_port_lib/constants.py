"""Content-check patterns for the check-forward-port module.

Values and comments are verbatim from the pre-split monolith
``tools/check_forward_port.py`` (behaviour-preserving re-layout).
"""
from __future__ import annotations

import re

#: Markdown-syntax-only line: skipped by the content check (added lines made
#: only of markdown punctuation are not treated as ported content).
_MARKDOWN_SYNTAX = re.compile(r'^[#*_~`\-]+$')