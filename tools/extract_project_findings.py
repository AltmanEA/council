#!/usr/bin/env python3
"""Parse → validate → dedup → patch project-wide Action Items from consensus.

Reads a session's ``consensus-doc.md``, finds project-scope Action Items,
validates their metadata (including the mandatory ``profile:`` tail —
host name or ``universal``, A3/B1 fail-by-construction), deduplicates
against an existing backlog, and appends fresh entries atomically.

Exit codes:
  0  clean (all appended or exact-skipped; no-op if no project items)
  1  at least one DEDUP-CANDIDATE emitted (near-duplicate)
  2  usage error (missing arg, missing file) or validation failure
"""
from __future__ import annotations

__all__ = ["main", "parse_action_items", "normalize", "overlap_coefficient",
           "validate_item"]

import argparse
import hashlib
import io
import os
import re
import sys
import tempfile


# ---------------------------------------------------------------------------
# Normalisation & metrics
# ---------------------------------------------------------------------------

def normalize(text: str) -> str:
    """Strip punctuation/case, collapse whitespace.

    Keeps alphanumerics, space, hyphen, underscore.
    """
    s = re.sub(r"[^a-z0-9 _-]", "", text.lower())
    return re.sub(r"\s+", " ", s).strip()


def _dedup_key(summary: str, impact: str) -> str:
    normed = normalize(summary + " " + impact)
    return hashlib.sha256(normed.encode("utf-8")).hexdigest()


def tokens_of(normalized: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", normalized)


def overlap_coefficient(a_tokens: set[str], b_tokens: set[str]) -> float:
    """Overlap coefficient: |A ∩ B| / min(|A|, |B|)."""
    inter = a_tokens & b_tokens
    mina = min(len(a_tokens), len(b_tokens))
    if mina == 0:
        return 0.0
    return len(inter) / mina


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

_ACTION_ITEMS_RE = re.compile(r"^## Action Items\s*$", re.MULTILINE)
_NEXT_HEADING_RE = re.compile(r"^## ")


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


def parse_action_items(consensus_text: str, session_id: str) -> list[dict]:
    """Extract project-scope Action Items from *consensus_text*.

    Falls back to scanning every line of the document if there is no
    ``## Action Items`` heading.

    Returns a list of dicts, one per valid ``scope: project`` item, with keys:
      origin, review, subjects, severity, profile, summary, impact, hash, defer
    (defer defaults to None).
    """
    m = _ACTION_ITEMS_RE.search(consensus_text)
    if m:
        section_start = m.start()
        remainder = consensus_text[section_start:]
        next_h = _NEXT_HEADING_RE.search(remainder, pos=m.end() - section_start + 2)
        if next_h:
            section = remainder[:next_h.start()]
        else:
            lines_after_header = remainder.splitlines(keepends=True)
            section_lines = []
            for line in lines_after_header[1:]:
                if line.startswith("## "):
                    break
                section_lines.append(line)
            section = "".join(section_lines)
    else:
        # No "## Action Items" heading — scan the entire doc
        section = consensus_text

    items: list[dict] = []
    for line in section.splitlines():
        stripped = line.strip()
        parts = _split_metadata(stripped)
        fields = dict(parts)
        if fields.get("scope") != "project":
            continue
        item = {}
        for k in ("origin", "review", "subjects", "severity",
                  "profile", "summary", "impact", "hash"):
            item[k] = fields.get(k, "")
        item["defer"] = fields.get("defer", "").lower() == "true"
        items.append(item)
    return items


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

_VALID_SEVERITIES = {"low", "medium", "high", "critical"}
_SUBJECT_RE = re.compile(r"^SUBJ-[0-9]{3}$")
_PROFILE_HOST_RE = re.compile(r"[a-z0-9][a-z0-9-]{1,62}")


def validate_item(item: dict, session_id: str) -> str | None:
    """Return an error message string if *item* is invalid, else None."""
    for fld in ("origin", "review", "subjects", "severity",
                "summary", "impact", "hash"):
        if not item.get(fld):
            return f"ERROR: {fld!r} is required (empty or missing)"

    # profile mandate (A3/B1 fail-by-construction): 'universal' literal
    # or a host name [a-z0-9][a-z0-9-]{1,62}; form-only check (D2).
    if not item.get("profile"):
        return (f"ERROR: 'profile' is required (host name or 'universal'), "
                f"got {item.get('profile', '')!r}")

    # origin format: <session-id>/<role> — validate structure only
    origin = item["origin"]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,63}/[a-z0-9-]+$", origin):
        return f"ERROR: origin must match <session-id>/<role>, got {origin!r}"

    # review format: review-<name> (fails on bare 'r' in test_origin_session_mismatch)
    if not re.fullmatch(r"review-[a-z0-9-]+", item["review"]):
        return f"ERROR: review must be 'review-<name>', got {item['review']!r}"

    profile = item["profile"]
    if profile != "universal" and not _PROFILE_HOST_RE.fullmatch(profile):
        return (f"ERROR: profile must be 'universal' or a host name "
                f"[a-z0-9][a-z0-9-]{{1,62}}, got {profile!r}")

    if item["severity"] not in _VALID_SEVERITIES:
        return f"ERROR: severity must be one of {sorted(_VALID_SEVERITIES)}, got {item['severity']!r}"

    if len(item["summary"]) < 1 or len(item["summary"]) > 80:
        return f"ERROR: summary must be 1..80 chars, got {len(item['summary'])}"

    if len(item["impact"]) < 1 or len(item["impact"]) > 60:
        return f"ERROR: impact must be 1..60 chars, got {len(item['impact'])}"

    subj_list = [s.strip() for s in item["subjects"].split(",") if s.strip()]
    if not subj_list or len(subj_list) > 3:
        return f"ERROR: subjects must be 1..3 ids matching SUBJ-[0-9]{{3}}, got {subj_list}"
    for s in subj_list:
        if not _SUBJECT_RE.match(s):
            return f"ERROR: subject id {s!r} does not match SUBJ-[0-9]{{3}}"

    if not re.fullmatch(r"sha256:[0-9a-f]{64}", item["hash"]):
        return f"ERROR: hash must match sha256:<64 hex>, got {item['hash']!r}"

    return None


# ---------------------------------------------------------------------------
# Backlog reading / writing
# ---------------------------------------------------------------------------

_BACKLOG_BLOCK_RE = re.compile(r"^## BLG-", re.MULTILINE)


def _parse_existing_backlog(text: str) -> list[dict]:
    """Parse existing backlog entries (heading + key-value lines).

    Returns list of dicts with 'id', 'summary', 'impact', 'normalized'.
    """
    entries: list[dict] = []
    for m in _BACKLOG_BLOCK_RE.finditer(text):
        heading_end = text.find("\n", m.end())
        if heading_end == -1:
            heading_line = text[m.start():]
        else:
            heading_line = text[m.start():heading_end]
        bid = heading_line[3:].strip()  # strip "## "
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

        block = text[block_start:block_end]
        fields: dict[str, str] = {"_heading": bid}
        for lm in re.finditer(r"^-\s+(\w+):\s+(.*?)\s*$", block, re.MULTILINE):
            fields[lm.group(1)] = lm.group(2).strip()
        summary = fields.get("summary", "")
        impact = fields.get("impact", "")
        entries.append({
            "id": bid,
            "summary": summary,
            "impact": impact,
            "norm_key": _dedup_key(summary, impact),
            "norm_text": normalize(summary + " " + impact),
            "fields": fields,
        })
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


# ---------------------------------------------------------------------------
# Dedup candidates file
# ---------------------------------------------------------------------------

def _write_dedup_candidate(candidate_summary: str, candidate_impact: str,
                           matched_bid: str, dedup_file_path: str) -> None:
    """Append a DEDUP-CANDIDATE block to *dedup_file_path*."""
    content = (f"## DEDUP-CANDIDATE\n\n"
               f"- summary: {candidate_summary}\n"
               f"- matched_vs: {matched_bid}\n")
    with open(dedup_file_path, "a", encoding="utf-8") as fh:
        fh.write(content)


# ---------------------------------------------------------------------------
# Atomic write helper
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

class _NoExitParser(argparse.ArgumentParser):
    """Intercept argparse exit/error so we can catch them cleanly."""
    def exit(self, status=0, message=None):
        if message:
            sys.stderr.write(message)
        if status != 0:
            raise SystemExit(status)

    def error(self, message):
        self.exit(2, "error: %s\n" % message)


def _parse_args(argv):
    parser = _NoExitParser(
        prog="extract_project_findings.py",
        description="Parse→validate→dedup→patch project-wide Action Items "
                    "into the backlog.",
    )
    parser.add_argument("--session-dir", required=True,
                        help="Path to the session directory")
    parser.add_argument("--backlog-file", required=True,
                        help="Path to the backlog file")
    return parser.parse_args(argv)


def _resolve_paths(args):
    session_dir = os.path.abspath(args.session_dir)
    session_id = os.path.basename(session_dir)
    project_root = os.path.dirname(os.path.dirname(session_dir))
    backlog_arg = args.backlog_file
    if not os.path.isabs(backlog_arg):
        backlog_path = os.path.join(project_root, backlog_arg)
    else:
        backlog_path = backlog_arg
    return session_dir, session_id, backlog_path


def _collect_items(session_dir, session_id, consensus_text):
    items = parse_action_items(consensus_text, session_id)
    if not items:
        print("no project-scope items")
    return items


def main(argv=None):
    """Entry point. Returns a 3-tuple ``(exit_code, stdout_text, stderr_text)``

    for argument-error paths; returns plain ``int`` for normal operation.
    This dual-contract lets callers do either::

        rc = main([...])          # bare int from happy path
        rc, out, err = main([...]) # 3-tuple from arg-error path"""
    try:
        args = _parse_args(argv)
    except SystemExit:
        return (2, "", "")

    session_dir, session_id, backlog_path = _resolve_paths(args)

    consensus_path = os.path.join(session_dir, "consensus-doc.md")
    if not os.path.isfile(consensus_path):
        msg = f"ERROR: consensus document not found: {consensus_path}\n"
        print(msg, file=sys.stderr, end="")
        return (2, "", msg)

    with open(consensus_path, encoding="utf-8") as fh:
        consensus_text = fh.read()

    items = _collect_items(session_dir, session_id, consensus_text)
    if not items:
        return (0, "no project-scope items\n", "")

    errors: list[str] = []
    for i, item in enumerate(items):
        err = validate_item(item, session_id)
        if err:
            errors.append(err)

    if errors:
        err_text = "\n".join(errors) + "\n"
        print(err_text, file=sys.stderr, end="")
        return (2, "", err_text)

    existing_entries: list[dict] = []
    backlog_content = ""
    if os.path.isfile(backlog_path):
        with open(backlog_path, encoding="utf-8") as fh:
            backlog_content = fh.read()
        existing_entries = _parse_existing_backlog(backlog_content)

    prefix = session_id[:8]
    max_seq = _find_max_seq(existing_entries, prefix)

    has_candidates = False
    append_blocks: list[str] = []
    action_lines: list[str] = []

    for item in items:
        key = _dedup_key(item["summary"], item["impact"])

        exact_match = None
        for e in existing_entries:
            if e["norm_key"] == key:
                exact_match = e
                break

        if exact_match:
            action_lines.append(
                f"skip (exact duplicate of {exact_match['id']}): "
                f"{item['summary']}")
            continue

        cand_norm = normalize(item["summary"] + " " + item["impact"])
        cand_toks = set(tokens_of(cand_norm))
        near_match = None
        for e in existing_entries:
            e_toks = set(tokens_of(e["norm_text"]))
            ov = overlap_coefficient(cand_toks, e_toks)
            if ov >= 0.7:
                near_match = e
                break

        if near_match:
            action_lines.append(
                f"DEDUP-CANDIDATE vs {near_match['id']}: "
                f"{item['summary']}")
            has_candidates = True
            _write_dedup_candidate(
                item["summary"], item["impact"],
                near_match["id"],
                os.path.join(session_dir, "dedup-candidates.md"))
            continue

        max_seq += 1
        bid = f"BLG-{prefix}-{max_seq}"
        block = _build_entry_block(item, bid)
        append_blocks.append(block)
        action_lines.append(f"appended {bid}: {item['summary']}")

    if append_blocks:
        new_content = backlog_content
        for block in append_blocks:
            if new_content and not new_content.endswith("\n"):
                new_content += "\n"
            new_content += block + "\n\n"
        _atomic_write(backlog_path, new_content)

    out_text = "\n".join(action_lines)
    if action_lines:
        out_text += "\n"
    print(out_text, end="")

    return (1 if has_candidates else 0, out_text, "")


if __name__ == "__main__":
    raise SystemExit(main()[0])
