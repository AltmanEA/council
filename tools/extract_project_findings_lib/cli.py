"""CLI entry: arg parsing, path resolution, dedup loop, atomic append."""
from __future__ import annotations

import argparse
import os
import sys

from extract_project_findings_lib.backlog import _build_entry_block
from extract_project_findings_lib.backlog import _find_max_seq
from extract_project_findings_lib.backlog import _parse_existing_backlog
from extract_project_findings_lib.parsing import parse_action_items
from extract_project_findings_lib.storage import _atomic_write
from extract_project_findings_lib.storage import _write_dedup_candidate
from extract_project_findings_lib.textops import _dedup_key
from extract_project_findings_lib.textops import normalize
from extract_project_findings_lib.textops import overlap_coefficient
from extract_project_findings_lib.textops import tokens_of
from extract_project_findings_lib.validation import validate_item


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


def _consensus_error(session_dir):
    """Return (error_message_or_None, consensus_path); stderr on missing."""
    consensus_path = os.path.join(session_dir, "consensus-doc.md")
    if os.path.isfile(consensus_path):
        return None, consensus_path
    msg = f"ERROR: consensus document not found: {consensus_path}\n"
    print(msg, file=sys.stderr, end="")
    return msg, consensus_path


def _read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _collect_items(session_dir, session_id, consensus_text):
    items = parse_action_items(consensus_text, session_id)
    if not items:
        print("no project-scope items")
    return items


def _validation_error(items, session_id):
    """Validate every item in order; return joined error text or None."""
    errors: list[str] = []
    for item in items:
        err = validate_item(item, session_id)
        if err:
            errors.append(err)
    if not errors:
        return None
    err_text = "\n".join(errors) + "\n"
    print(err_text, file=sys.stderr, end="")
    return err_text


def _load_existing_backlog(backlog_path):
    """Return (existing_entries, backlog_content); empty when file absent."""
    if not os.path.isfile(backlog_path):
        return [], ""
    content = _read_text(backlog_path)
    return _parse_existing_backlog(content), content


class _RunState:
    """Mutable state of one main() run's dedup loop."""

    def __init__(self, prefix, max_seq, existing_entries):
        self.prefix = prefix
        self.max_seq = max_seq
        self.existing_entries = existing_entries
        self.has_candidates = False
        self.append_blocks: list[str] = []
        self.action_lines: list[str] = []


def _find_exact_match(entries, key):
    for e in entries:
        if e["norm_key"] == key:
            return e
    return None


def _find_near_match(entries, cand_norm):
    cand_toks = set(tokens_of(cand_norm))
    for e in entries:
        if overlap_coefficient(cand_toks, set(tokens_of(e["norm_text"]))) >= 0.7:
            return e
    return None


def _handle_item(item, state, session_dir):
    """Classify one item against existing entries; update state.

    In-run duplicate items are NOT deduplicated against each other
    (existing_entries only) — preserved from the monolith.
    """
    key = _dedup_key(item["summary"], item["impact"])
    exact_match = _find_exact_match(state.existing_entries, key)
    if exact_match:
        state.action_lines.append(
            f"skip (exact duplicate of {exact_match['id']}): "
            f"{item['summary']}")
        return
    cand_norm = normalize(item["summary"] + " " + item["impact"])
    near_match = _find_near_match(state.existing_entries, cand_norm)
    if near_match:
        state.action_lines.append(
            f"DEDUP-CANDIDATE vs {near_match['id']}: "
            f"{item['summary']}")
        state.has_candidates = True
        _write_dedup_candidate(
            item["summary"], item["impact"], near_match["id"],
            os.path.join(session_dir, "dedup-candidates.md"))
        return
    state.max_seq += 1
    bid = f"BLG-{state.prefix}-{state.max_seq}"
    state.append_blocks.append(_build_entry_block(item, bid))
    state.action_lines.append(f"appended {bid}: {item['summary']}")


def _append_blocks_to_backlog(backlog_path, backlog_content, append_blocks):
    if not append_blocks:
        return
    new_content = backlog_content
    for block in append_blocks:
        if new_content and not new_content.endswith("\n"):
            new_content += "\n"
        new_content += block + "\n\n"
    _atomic_write(backlog_path, new_content)


def _finish(state):
    out_text = "\n".join(state.action_lines)
    if state.action_lines:
        out_text += "\n"
    print(out_text, end="")
    return (1 if state.has_candidates else 0, out_text, "")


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
    missing_msg, consensus_path = _consensus_error(session_dir)
    if missing_msg:
        return (2, "", missing_msg)
    items = _collect_items(session_dir, session_id, _read_text(consensus_path))
    if not items:
        return (0, "no project-scope items\n", "")
    err_text = _validation_error(items, session_id)
    if err_text:
        return (2, "", err_text)
    existing_entries, backlog_content = _load_existing_backlog(backlog_path)
    prefix = session_id[:8]
    state = _RunState(prefix, _find_max_seq(existing_entries, prefix),
                      existing_entries)
    for item in items:
        _handle_item(item, state, session_dir)
    _append_blocks_to_backlog(backlog_path, backlog_content,
                              state.append_blocks)
    return _finish(state)