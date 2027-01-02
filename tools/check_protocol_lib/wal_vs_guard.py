"""wal-vs-guard advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Starter Ritual guard trace completeness (REC-4, consensus
sess-v3-r3-guard-rails).  Predicate: a session-active brief whose
wal.jsonl lacks a complete pre/post starter-ritual pair is a silently-skipped
guard.  Ceiling medium → never-gating (precedent ca3-skipguard).
Missing/unreadable files are skipped (never crash the scan).
"""
import json
import os
import re
import subprocess

from .finding import _finding
from .brief_io import _field_declaration, _brief_files_under_sessions


def _read_brief_lines(root: str, rel: str):
    """Brief lines as a list, or None when unreadable (skip, never crash)."""
    try:
        with open(os.path.join(root, rel), encoding="utf-8") as fh:
            return fh.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def _visible_lines(lines: list):
    """Lines with HTML comments (single- and multi-line) removed so the
    commented COPY-ME example inside a template never counts as a field
    declaration."""
    in_comment = False
    for line in lines:
        text = line
        if in_comment:
            end = text.find("-->")
            if end == -1:
                continue
            text = text[end + 3:]
            in_comment = False
        while "<!--" in text:
            start = text.find("<!--")
            end = text.find("-->", start + 4)
            if end == -1:
                text = text[:start]
                in_comment = True
                break
            text = text[:start] + text[end + 3:]
        yield text


def _is_provenance_heading(stripped: str) -> bool:
    """True for ``## Session Provenance`` and the operational-template form
    ``## Provenance (mandatory, copied to consensus-doc header)``."""
    if not stripped.startswith("## "):
        return False
    heading = stripped[3:].strip()
    return (heading == "Session Provenance"
            or heading.startswith("Session Provenance ")
            or heading.startswith("Session Provenance(")
            or heading == "Provenance"
            or heading.startswith("Provenance ")
            or heading.startswith("Provenance("))


def _has_session_provenance(lines: list) -> bool:
    """True when the brief declares Provenance intent: inline ``session:/
    session-id:`` with non-empty value, OR a ``## Session Provenance`` /
    ``## Provenance ...`` heading followed by at least one non-empty
    ``worktree-path:`` / ``mode:`` / ``engine:`` field line, OR a top-level
    operational header declaring both ``MODE:``/``mode:`` and ``engine:``
    with non-empty values (e.g. ``MODE: operational/v5.0.0`` +
    ``engine: v5.0.0@9205a99``)."""
    visible = list(_visible_lines(lines))
    for line in visible:
        v = _field_declaration(line, "session")
        if v is not None and v != "":
            return True
        v = _field_declaration(line, "session-id")
        if v is not None and v != "":
            return True
    # Heading-based provenance: ## Session Provenance / ## Provenance ... +
    # at least one non-empty worktree-path/mode/engine field line after it.
    in_provenance_heading = False
    for line in visible:
        stripped = line.strip()
        if _is_provenance_heading(stripped):
            in_provenance_heading = True
            continue
        if in_provenance_heading:
            if stripped.startswith("## "):
                in_provenance_heading = False
                continue
            for key in ("worktree-path", "mode", "engine"):
                v = _field_declaration(stripped, key)
                if v is not None and v != "":
                    return True
    # Operational header without a heading: non-empty MODE plus engine.
    has_mode = False
    has_engine = False
    for line in visible:
        v = _field_declaration(line, "mode")
        if v is not None and v != "":
            has_mode = True
        v = _field_declaration(line, "engine")
        if v is not None and v != "":
            has_engine = True
    return has_mode and has_engine


def _parse_wal_lines(text: str) -> list:
    """Parse a wal.jsonl string into a list of dicts; silently skip unparseable
    lines (never crash on garbage input)."""
    records = []
    for raw_line in text.splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        try:
            rec = json.loads(raw_line)
            if isinstance(rec, dict):
                records.append(rec)
        except (json.JSONDecodeError, ValueError):
            pass
    return records


def _draft_tree_hash_at(root: str, ref: str):
    """Recompute the draft-guard hash of ``draft/`` as committed at ``ref``
    (measure F-5, consensus sess-v3-wing3-frictionlog): sha256 over the files
    of the committed tree sorted by name; per file the blob name (utf-8,
    without the ``draft/`` prefix) followed by its bytes; first 16 hex chars.
    Returns None when the recompute is impossible (no git repo, missing ref,
    no draft/ tree) — the anchor predicate then stays silent (no false
    positives on trees outside the window contract)."""
    try:
        listing = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", ref, "--", "draft/"],
            cwd=root, capture_output=True, timeout=10)
        if listing.returncode != 0:
            return None
        names = [ln for ln in listing.stdout.decode("utf-8", "replace")
                 .splitlines() if ln.startswith("draft/")]
        if not names:
            return None
        import hashlib
        digest = hashlib.sha256()
        for full in sorted(names):
            blob = subprocess.run(
                ["git", "show", f"{ref}:{full}"],
                cwd=root, capture_output=True, timeout=10)
            if blob.returncode != 0:
                return None
            digest.update(full[len("draft/"):].encode("utf-8"))
            digest.update(blob.stdout)
        return digest.hexdigest()[:16]
    except (OSError, subprocess.SubprocessError):
        return None


def _wal_closure_findings(rel: str, records: list) -> list:
    """(a) Closure predicate (measure F-5): at session close, per transition
    name the number of ``pre`` records must equal the number of ``post``
    records. Batched parallel dispatch (N pre, then N post) is legitimate
    because totals match; an unmatched surplus of one side is a finding.
    Emits at most ``medium`` — never-gating."""
    findings = []
    counts: dict = {}
    for rec in records:
        transition = rec.get("transition")
        status = rec.get("status")
        if not isinstance(transition, str) or status not in ("pre", "post"):
            continue
        pre, post = counts.get(transition, (0, 0))
        if status == "pre":
            pre += 1
        else:
            post += 1
        counts[transition] = (pre, post)
    for transition in sorted(counts):
        pre, post = counts[transition]
        if pre != post:
            findings.append(_finding(
                "wal-vs-guard", "medium", rel,
                f"transition `{transition}` is unclosed at session close "
                f"(pre={pre}, post={post}) — record the matching "
                f"{'post' if pre > post else 'pre'} record (closure, F-5)"))
    return findings


def _declared_field(lines: list, key: str):
    """First non-empty normalized value of field ``key`` among ``lines``
    (accepts both bare-token and long-token values such as a hash)."""
    for line in lines:
        value = _field_declaration(line, key)
        if value is None:
            # _field_declaration rejects multi-word prose lines; for hash/
            # ref fields allow a single trailing annotation in parentheses.
            stripped = line.strip().lstrip("-*+ \t")
            stripped = stripped.replace("**", "").replace("`", "").strip()
            head, sep, tail = stripped.partition(":")
            if sep and head.strip().lower() == key.lower():
                candidate = tail.strip().split("(")[0].strip()
                if candidate and not candidate.startswith("<!--"):
                    return candidate
            continue
        if value != "":
            return value
    return None


def _consensus_path(sess_dir: str) -> str:
    """Absolute path of the session's ``consensus-doc.md``."""
    return os.path.join(sess_dir, "consensus-doc.md")


def _consensus_lines_or_empty(sess_dir: str) -> list:
    """Consensus-doc lines, or [] when the file is missing or unreadable."""
    try:
        with open(_consensus_path(sess_dir), encoding="utf-8") as fh:
            return fh.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return []


def _kickoff_presence_findings(root: str, sess_dir: str, brief_rel: str,
                               brief_lines: list) -> list:
    """(c) Kickoff-hash presence predicate [A15] (anti-self-witness carrier;
    consensus sess-v4-gate-arbiter rec. 4): a window-session brief — mode
    startswith ``dev-dogfood``, engine ``draft@<7+ hex>``, non-empty ``pin:``
    — must carry both draft-guard fields. Presence only: the hash VALUE is
    the sibling hash-anchor predicate's territory; a missing consensus-doc is
    silent (punished by other checks). Advisory medium, never-gating."""
    findings = []
    mode = _declared_field(brief_lines, "mode") or ""
    engine = _declared_field(brief_lines, "engine") or ""
    ref = _declared_field(brief_lines, "pin") or ""
    if not (mode.lower().startswith("dev-dogfood")
            and re.match(r"^draft@[0-9a-fA-F]{7,}", engine)
            and ref.lower() not in ("", "n/a", "none")):
        return findings
    if not _declared_field(brief_lines, "draft-guard-kickoff-hash"):
        findings.append(_finding(
            "wal-vs-guard", "medium", brief_rel,
            "window-session brief lacks `draft-guard-kickoff-hash:` — "
            "kickoff-hash presence [A15] (anti-self-witness carrier, "
            "consensus sess-v4-gate-arbiter rec. 4)"))
    if os.path.isfile(_consensus_path(sess_dir)):
        consensus_lines = _consensus_lines_or_empty(sess_dir)
        if not _declared_field(consensus_lines, "guard-finish"):
            findings.append(_finding(
                "wal-vs-guard", "medium",
                os.path.relpath(_consensus_path(sess_dir), root),
                "window-session consensus-doc lacks `guard-finish:` — "
                "finish hash carrier [A15] (anti-self-witness, consensus "
                "sess-v4-gate-arbiter rec. 4)"))
    return findings


def _brief_hash_findings(brief_rel: str, ref: str, declared, computed) -> list:
    """(b) Hash-anchor predicate (measure F-5), brief side: a declared
    ``draft-guard-kickoff-hash`` must match the independent recompute."""
    if not declared:
        return []
    actual = computed()
    if actual is not None and declared.lower() != actual:
        return [_finding(
            "wal-vs-guard", "medium", brief_rel,
            "declared `draft-guard-kickoff-hash` does not match the "
            f"independent recompute of draft/ at pin `{ref}` "
            f"(declared {declared}, recomputed {actual}) — hash anchor "
            "F-5")]
    return []


def _consensus_finish_findings(root: str, sess_dir: str, ref: str,
                               computed) -> list:
    """(b) Hash-anchor predicate (measure F-5), consensus side: a declared
    ``guard-finish`` is checked the same way."""
    consensus_path = _consensus_path(sess_dir)
    if not os.path.isfile(consensus_path):
        return []
    finish = _declared_field(_consensus_lines_or_empty(sess_dir),
                             "guard-finish")
    if not finish:
        return []
    actual = computed()
    if actual is not None and finish.lower() != actual:
        return [_finding(
            "wal-vs-guard", "medium",
            os.path.relpath(consensus_path, root),
            "declared `guard-finish` hash does not match the "
            f"independent recompute of draft/ at pin `{ref}` "
            f"(declared {finish}, recomputed {actual}) — hash anchor "
            "F-5")]
    return []


def _guard_hash_findings(root: str, sess_dir: str, brief_rel: str,
                         brief_lines: list) -> list:
    """(b) Hash-anchor predicate (measure F-5): a brief declaring
    ``draft-guard-kickoff-hash:`` must match an independent recompute of the
    draft tree at the declared ``pin:`` ref; a consensus-doc declaring
    ``guard-finish:`` is checked the same way. Silent when the recompute is
    impossible (no git, missing ref) or the fields are absent. Also extends
    (c) presence predicate [A15]: D2-legitimized window-session briefs must
    merely CARRY both guard fields (advisory medium, never-gating)."""
    ref = _declared_field(brief_lines, "pin")
    if not ref or ref.lower() in ("n/a", "none"):
        return _kickoff_presence_findings(root, sess_dir, brief_rel,
                                          brief_lines)
    computed_cache = {}

    def computed():
        if "v" not in computed_cache:
            computed_cache["v"] = _draft_tree_hash_at(root, ref)
        return computed_cache["v"]

    findings = []
    declared = _declared_field(brief_lines, "draft-guard-kickoff-hash")
    findings.extend(_brief_hash_findings(brief_rel, ref, declared, computed))
    findings.extend(_consensus_finish_findings(
        root, sess_dir, ref, computed))
    findings.extend(_kickoff_presence_findings(
        root, sess_dir, brief_rel, brief_lines))
    return findings


def _missing_wal_finding(rel: str):
    """Finding for a session-active brief whose session dir has no
    ``wal.jsonl`` at all."""
    return _finding(
        "wal-vs-guard", "medium", rel,
        "task brief is session-active but the session dir has no "
        "`wal.jsonl` — the Starter Ritual guard trace is missing "
        "(REC-4); record the pre/post transition pair")


def _read_wal_text(wal_path: str):
    """Raw wal.jsonl text, or None when unreadable (skip, never crash)."""
    try:
        with open(wal_path, encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError):
        return None


def _starter_pair_findings(rel: str, records: list) -> list:
    """Starter-ritual presence predicate: a complete pre/post pair must be
    recorded for the ``starter-ritual`` transition."""
    has_pre = any(
        r.get("transition") == "starter-ritual"
        and r.get("status") == "pre"
        for r in records
    )
    has_post = any(
        r.get("transition") == "starter-ritual"
        and r.get("status") == "post"
        for r in records
    )
    if has_pre and has_post:
        return []
    part = ""
    if has_pre and not has_post:
        part = " has only the `pre` half of the Starter Ritual pair (missing `post`)"
    elif has_post and not has_pre:
        part = " has only the `post` half of the Starter Ritual pair (missing `pre`)"
    else:
        part = " has no `starter-ritual` transition recorded"
    return [_finding(
        "wal-vs-guard", "medium", rel,
        f"task brief is session-active{part}; run the "
        f"Starter Ritual and record both `pre` and `post` transitions "
        f"in wal.jsonl (REC-4)")]


def check_wal_vs_guard(root: str) -> list:
    """Advisory: a session-active brief whose wal.jsonl lacks a complete
    pre/post *starter-ritual* pair is a silently-skipped Starter Ritual guard
    trace (BLG-sess-doc REC-4, consensus `sess-v3-r3-guard-rails`).
    Emits at most ``medium`` — never-gating."""
    findings = []
    for rel in _brief_files_under_sessions(root):
        lines = _read_brief_lines(root, rel)
        if lines is None:
            continue
        if not _has_session_provenance(lines):
            continue
        sess_dir = os.path.dirname(os.path.join(root, rel))
        findings.extend(_guard_hash_findings(root, sess_dir, rel, lines))
        wal_path = os.path.join(sess_dir, "wal.jsonl")
        if not os.path.isfile(wal_path):
            findings.append(_missing_wal_finding(rel))
            continue
        wal_text = _read_wal_text(wal_path)
        if wal_text is None:
            continue
        records = _parse_wal_lines(wal_text)
        findings.extend(_starter_pair_findings(rel, records))
        # Closure predicate (F-5): all non-starter transitions must close at
        # session end; starter-ritual is covered by the dedicated predicate
        # above (no duplicate findings).
        findings.extend(_wal_closure_findings(rel, [
            r for r in records
            if r.get("transition") != "starter-ritual"]))
    return findings