"""Action Item extraction from consensus text (verbatim behaviour)."""
from __future__ import annotations

import re

from extract_project_findings_lib.constants import _ACTION_ITEMS_RE
from extract_project_findings_lib.constants import _NEXT_HEADING_RE


def _split_metadata(line: str) -> list[tuple[str, str]]:
    """Split a backticked metadata run into (key, value) pairs.

    Supports both `` · `` and `` | `` as field delimiters.
    Returns empty list when no backticked metadata block is found.
    """
    m = re.search(r"`([^`]+)`", line)
    if not m:
        return []
    meta_text = m.group(1)
    processed = re.sub(r" *\| *", "\xb7", meta_text)
    raw_parts = [p.strip() for p in processed.split("\xb7")]
    result: list[tuple[str, str]] = []
    for part in raw_parts:
        kv = part.split(": ", 1)
        if len(kv) == 2:
            key = kv[0].strip()
            val = kv[1].strip()
            result.append((key, val))
    return result


def _extract_section(consensus_text: str) -> str:
    """Return the ``## Action Items`` section, or the whole text if the
    heading is absent."""
    m = _ACTION_ITEMS_RE.search(consensus_text)
    if not m:
        # No "## Action Items" heading — scan the entire doc
        return consensus_text
    section_start = m.start()
    remainder = consensus_text[section_start:]
    next_h = _NEXT_HEADING_RE.search(remainder, pos=m.end() - section_start + 2)
    if next_h:
        return remainder[:next_h.start()]
    section_lines = []
    for line in remainder.splitlines(keepends=True)[1:]:
        if line.startswith("## "):
            break
        section_lines.append(line)
    return "".join(section_lines)


_ITEM_FIELDS = ("origin", "review", "subjects", "severity",
                "profile", "summary", "impact", "hash")


def _item_from_fields(fields: dict) -> dict | None:
    """Build an item dict from metadata fields, or None when not project
    scope."""
    if fields.get("scope") != "project":
        return None
    item = {}
    for k in _ITEM_FIELDS:
        item[k] = fields.get(k, "")
    item["defer"] = fields.get("defer", "").lower() == "true"
    return item


def parse_action_items(consensus_text: str, session_id: str) -> list[dict]:
    """Extract project-scope Action Items from *consensus_text*.

    Falls back to scanning every line of the document if there is no
    ``## Action Items`` heading.

    Returns a list of dicts, one per valid ``scope: project`` item, with keys:
      origin, review, subjects, severity, profile, summary, impact, hash, defer
    (defer defaults to None).

    *session_id* is accepted but not used by current parsing.
    """
    section = _extract_section(consensus_text)
    items: list[dict] = []
    for line in section.splitlines():
        stripped = line.strip()
        fields = dict(_split_metadata(stripped))
        item = _item_from_fields(fields)
        if item is not None:
            items.append(item)
    return items