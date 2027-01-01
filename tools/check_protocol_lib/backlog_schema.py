"""Backlog-schema validation of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Validates ``backlog/project-backlog.md``: ATX ``## BLG-…`` headings
with ``- key: value`` bullet fields; all findings advisory (medium except
the low annotation-date token check), never gating.
"""
import os
import re

from .dates import _bad_iso_date_tokens, _bad_ru_date_tokens
from .finding import _finding

_BACKLOG_SCHEMA_RE = re.compile(r"^## (\S+)\s*$", re.MULTILINE)
_BACKLOG_BULLET_RE = re.compile(r"^- (\w+): (.*)$")
_REQUIRED_FIELDS = frozenset({
    "summary", "origin", "related_subjects", "severity",
    "impact", "status", "justification_hash",
})
_VALID_STATUSES = {"open", "deferred", "resolved", "superseded"}
_VALID_SEVERITIES_BLG = {"low", "medium", "high", "critical"}
_BLG_ID_RE = re.compile(r"^BLG-[a-z0-9-]{8}-[0-9]+$")
_HASH_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_SUBJ_ID_RE = re.compile(r"^SUBJ-[0-9]{3}$")

#: check-10 (annotation-date-format) activation gate — registered as an inert
#: STUB at consensus sess-v3-debt-t7 and ACTIVATED by the agreed bilingual
#: follow-up changeset (operator Q2=a shape-validator, Q3=a full-genitive months).
#: The shape-validator accepts BOTH ISO ``YYYY-MM-DD`` and the Russian long
#: form ``D месяц YYYY г.`` and flags ONLY genuinely malformed date tokens — never
#: monolingual ISO-only enforcement on the bilingual corpus (the hard precondition
#: agreed by all four roles that motivated the original stub). Never-gating;
#: warn-low (severity "low") ceiling.
_ANNOTATION_DATE_FORMAT_ACTIVATED = True

#: Relative path used in every finding of this module.
_BACKLOG_REL = "backlog/project-backlog.md"


def _backlog_load_text(root: str):
    """Read ``backlog/project-backlog.md``; None when absent/empty/unreadable."""
    bp = os.path.join(root, "backlog", "project-backlog.md")
    if not os.path.isfile(bp):
        return None
    try:
        with open(bp, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return None
    if not text.strip():
        return None
    return text


def _backlog_block_ranges(text: str):
    """``(start, end)`` line-index ranges of the ``## `` ATX blocks."""
    block_start_re = re.compile(r"^## ")
    lines_list = text.splitlines()
    start_indices = [i for i, l in enumerate(lines_list)
                     if block_start_re.match(l)]
    ranges = []
    for idx_pos, start in enumerate(start_indices):
        end = (start_indices[idx_pos + 1]
               if idx_pos + 1 < len(start_indices) else len(lines_list))
        ranges.append((start, end))
    return ranges


def _backlog_parse_block(lines_list, start, end):
    """Heading id, bullet fields and finding line offset of one block."""
    heading_line = lines_list[start]
    heading_match = _BACKLOG_SCHEMA_RE.match(heading_line)
    bid = (heading_match.group(1) if heading_match
           else heading_line.lstrip("# ").strip())

    # Parse bullets within this block
    fields = {}
    first_bullet = None
    for li, bl in enumerate(lines_list[start:end]):
        bm = _BACKLOG_BULLET_RE.match(bl)
        if bm:
            k, v = bm.group(1), bm.group(2)
            if first_bullet is None:
                first_bullet = start + li
            fields[k] = v

    line_offset = first_bullet if first_bullet is not None else start
    return bid, fields, line_offset


def _backlog_id_format(bid, line_offset, findings):
    """1. ID format."""
    if not _BLG_ID_RE.match(bid):
        findings.append(_finding("backlog-id-format", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-id-format severity=medium "
                                 f"file={_BACKLOG_REL} id={bid!r} "
                                 f"on line {line_offset + 1} does not match "
                                 f"^BLG-[a-z0-9-]{{8}}-[0-9]+$"))


def _backlog_id_duplicate(bid, line_offset, findings, seen_ids):
    """2. ID duplicate (and seen-ids registration for the next block)."""
    if bid in seen_ids:
        findings.append(_finding("backlog-id-duplicate", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-id-duplicate severity=medium "
                                 f"file={_BACKLOG_REL} id={bid!r} "
                                 f"on line {line_offset + 1} duplicates line "
                                 f"{seen_ids[bid]}"))
    else:
        seen_ids[bid] = line_offset + 1


def _backlog_missing_fields(fields, line_offset, findings):
    """3. Missing required field(s)."""
    missing = []
    for rf in _REQUIRED_FIELDS:
        if rf not in fields or not fields[rf].strip():
            missing.append(rf)
    if missing:
        findings.append(_finding("backlog-missing-field", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-missing-field severity=medium "
                                 f"file={_BACKLOG_REL} on line "
                                 f"{line_offset + 1}: missing required "
                                 f"fields: {', '.join(missing)}"))


def _backlog_hash_format(fields, line_offset, findings):
    """4. Hash format."""
    jh = fields.get("justification_hash", "")
    if jh and not _HASH_RE.match(jh):
        findings.append(_finding("backlog-hash-format", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-hash-format severity=medium "
                                 f"file={_BACKLOG_REL} on line "
                                 f"{line_offset + 1}: justification_hash="
                                 f"{jh!r} does not match sha256:<64hex>"))


def _backlog_status_enum(fields, line_offset, findings):
    """5. Status enum."""
    status = fields.get("status", "")
    if status and status not in _VALID_STATUSES:
        findings.append(_finding("backlog-status-enum", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-status-enum severity=medium "
                                 f"file={_BACKLOG_REL} on line "
                                 f"{line_offset + 1}: status={status!r} not "
                                 f"in {_VALID_STATUSES}"))


def _backlog_severity_enum(fields, line_offset, findings):
    """6. Severity enum."""
    sev = fields.get("severity", "")
    if sev and sev not in _VALID_SEVERITIES_BLG:
        findings.append(_finding("backlog-severity-enum", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-severity-enum severity=medium "
                                 f"file={_BACKLOG_REL} on line "
                                 f"{line_offset + 1}: severity={sev!r} not "
                                 f"in {_VALID_SEVERITIES_BLG}"))


def _backlog_subjects(fields, line_offset, findings):
    """7. Subjects: count 1..3, every id SUBJ-nnn, none missing."""
    subj_raw = fields.get("related_subjects", "")
    if not subj_raw:
        findings.append(_finding("backlog-subjects", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-subjects severity=medium "
                                 f"file={_BACKLOG_REL} on line "
                                 f"{line_offset + 1}: no subjects specified"))
        return
    subjs = [s.strip() for s in subj_raw.split(",") if s.strip()]
    if len(subjs) < 1 or len(subjs) > 3:
        findings.append(_finding("backlog-subjects", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-subjects severity=medium "
                                 f"file={_BACKLOG_REL} on line "
                                 f"{line_offset + 1}: {len(subjs)} "
                                 f"subjects (expected 1..3)"))
    elif any(not _SUBJ_ID_RE.match(s) for s in subjs):
        bad = [s for s in subjs if not _SUBJ_ID_RE.match(s)]
        findings.append(_finding("backlog-subjects", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-subjects severity=medium "
                                 f"file={_BACKLOG_REL} on "
                                 f"line {line_offset + 1}: invalid "
                                 f"subject id(s): {bad}"))


def _backlog_field_length(fields, line_offset, findings):
    """8. Field length: summary <=80, impact <=60 chars."""
    summary_val = fields.get("summary", "")
    impact_val = fields.get("impact", "")
    if len(summary_val) > 80:
        findings.append(_finding("backlog-field-length", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-field-length severity=medium "
                                 f"file={_BACKLOG_REL} on line "
                                 f"{line_offset + 1}: summary is "
                                 f"{len(summary_val)} chars (>80)"))
    if len(impact_val) > 60:
        findings.append(_finding("backlog-field-length", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-field-length severity=medium "
                                 f"file={_BACKLOG_REL} on line "
                                 f"{line_offset + 1}: impact is "
                                 f"{len(impact_val)} chars (>60)"))


def _backlog_superseded_by(fields, line_offset, findings):
    """9. superseded ⇒ superseded_by present — active advisory (consensus
    sess-v3-debt-t7). Breaks the self-referential "≥2 samples" defer
    deadlock: while off, a bad supersession is never caught, so the
    threshold could never self-advance. medium, never-gating. The live
    corpus stays clean (its single superseded entry already carries a
    superseded_by reference)."""
    status = fields.get("status", "")
    if status == "superseded" and not fields.get("superseded_by", "").strip():
        findings.append(_finding("backlog-superseded-by", "medium",
                                 _BACKLOG_REL,
                                 f"rule=backlog-superseded-by severity=medium "
                                 f"file={_BACKLOG_REL} on line "
                                 f"{line_offset + 1}: status=superseded without "
                                 f"a superseded_by: reference (Emergence rule, "
                                 f"service-contract §Action Item)"))


def _backlog_annotation_date(fields, line_offset, findings):
    """10. annotation-date-format — ACTIVATED bilingual shape-validator
    (consensus sess-v3-debt-t7 registered the stub; the agreed
    follow-up changeset turned it on). Scans the `annotation:` free
    text for date-shaped tokens and flags ONLY genuinely malformed
    ones (calendar-invalid), accepting both ISO `YYYY-MM-DD` and the
    Russian long form `D месяц YYYY г.`. Never monolingual ISO-only on
    the bilingual corpus; never-gating; warn-low (severity "low")."""
    if not _ANNOTATION_DATE_FORMAT_ACTIVATED:
        return
    anno = fields.get("annotation", "")
    for token, reason in (_bad_iso_date_tokens(anno)
                          + _bad_ru_date_tokens(anno)):
        findings.append(_finding(
            "backlog-annotation-date-format", "low",
            _BACKLOG_REL,
            f"rule=backlog-annotation-date-format severity=low "
            f"file={_BACKLOG_REL} on line "
            f"{line_offset + 1}: malformed date {token!r} in "
            f"annotation — {reason}"))


def check_backlog_schema(root: str) -> list:
    """Validate the project backlog file at ``backlog/project-backlog.md``.

    All findings are severity *medium* (informational).  When the backlog
    file is absent or empty, returns [].  Parses entries via ATX heading
    ``## BLG-…`` + bullet fields ``- key: value``.
    """
    text = _backlog_load_text(root)
    if text is None:
        return []
    lines_list = text.splitlines()
    findings: list[dict] = []
    seen_ids: dict[str, int] = {}
    for start, end in _backlog_block_ranges(text):
        bid, fields, line_offset = _backlog_parse_block(lines_list, start, end)
        _backlog_id_format(bid, line_offset, findings)
        _backlog_id_duplicate(bid, line_offset, findings, seen_ids)
        _backlog_missing_fields(fields, line_offset, findings)
        _backlog_hash_format(fields, line_offset, findings)
        _backlog_status_enum(fields, line_offset, findings)
        _backlog_severity_enum(fields, line_offset, findings)
        _backlog_subjects(fields, line_offset, findings)
        _backlog_field_length(fields, line_offset, findings)
        _backlog_superseded_by(fields, line_offset, findings)
        _backlog_annotation_date(fields, line_offset, findings)
    return findings