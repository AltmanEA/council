"""Shared regexes, severities and entry template (verbatim from the monolith)."""
from __future__ import annotations

import re

_ACTION_ITEMS_RE = re.compile(r"^## Action Items\s*$", re.MULTILINE)
_NEXT_HEADING_RE = re.compile(r"^## ")

_VALID_SEVERITIES = {"low", "medium", "high", "critical"}

_SUBJECT_RE = re.compile(r"^SUBJ-[0-9]{3}$")
_PROFILE_HOST_RE = re.compile(r"[a-z0-9][a-z0-9-]{1,62}")

_BACKLOG_BLOCK_RE = re.compile(r"^## BLG-", re.MULTILINE)

_BACKLOG_ENTRY_TEMPLATE = (
    "## {bid}\n"
    "- summary: {summary}\n"
    "- origin: {origin}\n"
    "- related_subjects: {related_subjects}\n"
    "- profile: {profile}\n"
    "- severity: {severity}\n"
    "- impact: {impact}\n"
    "- status: {status}\n"
    "- justification_hash: {hash}\n"
)