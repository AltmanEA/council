"""Backlog reading and entry-block building (verbatim behaviour)."""
from __future__ import annotations

import re

from extract_project_findings_lib.constants import _BACKLOG_BLOCK_RE
from extract_project_findings_lib.constants import _BACKLOG_ENTRY_TEMPLATE
from extract_project_findings_lib.textops import _dedup_key, normalize


def _heading_bid(text: str, m: re.Match) -> str:
    """Return the BLG id from the heading line of match ``m``."""
    heading_end = text.find("\n", m.end())
    if heading_end == -1:
        heading_line = text[m.start():]
    else:
        heading_line = text[m.start():heading_end]
    return heading_line[3:].strip()  # strip "## "


def _block_bounds(text: str, m: re.Match) -> tuple[int, int]:
    """Return (block_start, block_end) for the block starting at match ``m``.

    The block runs to the next ``## BLG-`` heading (or end of text), trimmed
    back to the last blank line inside the candidate span.
    """
    block_start = m.start()
    block_end = len(text)
    for lm in _BACKLOG_BLOCK_RE.finditer(text):
        if lm.start() > block_start:
            block_end = lm.start()
            break
    candidate = text[block_start:block_end]
    last_blank = candidate.rfind("\n\n")
    if last_blank >= 0:
        block_end = block_start + last_blank
    return block_start, block_end


def _fields_for_block(block: str, bid: str) -> dict:
    """Parse ``- key: value`` lines of one backlog block into a fields dict."""
    fields: dict[str, str] = {"_heading": bid}
    for lm in re.finditer(r"^-\s+(\w+):\s+(.*?)\s*$", block, re.MULTILINE):
        fields[lm.group(1)] = lm.group(2).strip()
    return fields


def _entry_from_fields(bid: str, fields: dict) -> dict:
    """Build one parsed-entry dict from a block's fields."""
    summary = fields.get("summary", "")
    impact = fields.get("impact", "")
    return {
        "id": bid,
        "summary": summary,
        "impact": impact,
        "norm_key": _dedup_key(summary, impact),
        "norm_text": normalize(summary + " " + impact),
        "fields": fields,
    }


def _parse_existing_backlog(text: str) -> list[dict]:
    """Parse existing backlog entries (heading + key-value lines).

    Returns list of dicts with 'id', 'summary', 'impact', 'normalized'.
    """
    entries: list[dict] = []
    for m in _BACKLOG_BLOCK_RE.finditer(text):
        bid = _heading_bid(text, m)
        block_start, block_end = _block_bounds(text, m)
        block = text[block_start:block_end]
        entries.append(_entry_from_fields(bid, _fields_for_block(block, bid)))
    return entries


def _find_max_seq(entries: list[dict], prefix: str) -> int:
    max_n = 0
    pat = re.compile(rf"^BLG-{re.escape(prefix)}-(\d+)$")
    for e in entries:
        m = pat.match(e["id"])
        if m:
            n = int(m.group(1))
            if n > max_n:
                max_n = n
    return max_n


def _build_entry_block(item: dict, bid: str) -> str:
    subjects_raw = item.get("subjects", "")
    subj_list = [s.strip() for s in subjects_raw.split(",") if s.strip()]
    related_subjects = ", ".join(subj_list)
    status = "deferred" if item.get("defer") else "open"
    return (_BACKLOG_ENTRY_TEMPLATE.format(
        bid=bid,
        summary=item["summary"],
        origin=item["origin"],
        related_subjects=related_subjects,
        profile=item.get("profile", ""),
        severity=item["severity"],
        impact=item["impact"],
        status=status,
        hash=item["hash"],
    ))