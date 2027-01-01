"""guarantee-marker advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  Presence-only check of documentation-rules §7.10 output-surface
markers (consensus sess-v3-sel-2-markers).  Exact messages, wording,
``pre-defer`` skip and the ``(ME)`` warning copied verbatim from the
pre-split monolith.
"""
import os

from .finding import _finding

# guarantee-marker: audit point for documentation-rules §7.10 Guarantee
# Enforceability Marking. REGISTERED STUB at consensus sess-v3-sel-1-closure;
# ACTIVATED PRESENCE-ONLY at consensus sess-v3-sel-2-markers (operator approve
# of packet B; consumer-event = first live-marker dogfood per operator Q2=C
# "earlier of the two", fulfilled by sessions/sess-v3-sel-2-markers/
# selector-SEL-SEL2-001.md). Presence-only precedent: ca3-skipguard — the
# predicate certifies that the §7.10 operator-facing surfaces CARRY a class
# token where their contracts mandate one, plus one fallback-mode guard
# (operator Q2=A): an `(ME)` token on a Selector audit under a fallback session
# is a warning, because a fallback session has no code executor and `(ME)`
# there would reproduce the BLG-sess-sel-1 defect class. It deliberately does
# NOT validate class correctness (marker-vs-reality) — that needs the
# deterministic code consumer and stays gated on BLG-sess-sel-2; emulating it
# in prose would be circular self-validation (the sel-1 defect again).
# Never-gating; ceilings low/medium.
#
# Carriers read (documentation-rules §7.10, sole owners): PRE-FLIGHT line +
# WAL actionability line live in draft/index.md (or fallback/index.md in the
# operational workspace); Selector audit records are sessions/*/selector-*.md.
_GUARANTEE_CLASS_TOKENS = ("(PP)", "(ME)", "(LS)")
# Honest-limitation clause mandated alongside the token (Q3=A canonical EN form).
_GUARANTEE_HONESTY_CLAUSE = "no independent machine verifier"


def _is_format_line(line: str) -> bool:
    """True for the operator-facing contract lines: the PRE-FLIGHT format
    line or the WAL actionability line."""
    is_preflight = "PRE-FLIGHT" in line and "`PRE-FLIGHT ·" in line
    is_actionable = line.strip().startswith(
        "- **Actionability line") or (
        "Resume <session-id>" in line and "await-approve" in line)
    return is_preflight or is_actionable


def _protocol_missing_token(proto_lines: list, protocol_rel: str) -> list:
    """(a) Protocol-carrier predicate: PRE-FLIGHT / WAL-actionability format
    lines must carry a §7.10 class token in the forward window; findings
    LOW (split helper for check_guarantee_marker, exact original wording)."""
    findings = []
    checked = 0
    for idx, line in enumerate(proto_lines, start=1):
        if not _is_format_line(line):
            continue
        # the contract line itself may span a blockquote/backtick block;
        # scan a small window forward for the closing format sample
        window = "\n".join(proto_lines[idx - 1:idx + 3])
        checked += 1
        if not any(tok in window for tok in _GUARANTEE_CLASS_TOKENS):
            findings.append(_finding(
                "guarantee-marker", "low", protocol_rel,
                f"operator-facing format line at line {idx} (PRE-FLIGHT / "
                f"WAL actionability) carries no `(PP)`/`(ME)`/`(LS)` "
                f"§7.10 class token (presence-only; documentation-rules "
                f"§7.10, consensus sess-v3-sel-2-markers)"))
    findings.extend(_protocol_honesty_findings(proto_lines, protocol_rel,
                                               checked))
    return findings


def _protocol_honesty_findings(proto_lines: list, protocol_rel: str,
                               checked: int) -> list:
    """(a) companion predicate: a protocol carrier that deploys class tokens
    must also carry the honest-limitation clause (LOW)."""
    if not checked:
        return []
    if any(_GUARANTEE_HONESTY_CLAUSE in l for l in proto_lines):
        return []
    return [_finding(
        "guarantee-marker", "low", protocol_rel,
        "protocol carrier deploys §7.10 class tokens but no "
        f"honest-limitation clause (`{_GUARANTEE_HONESTY_CLAUSE}`) is "
        "present on the marked lines")]


def _protocol_carrier_findings(root: str, protocol_rel: str) -> list:
    """(a) Protocol carrier: prefer draft/index.md, fall back to
    fallback/index.md; [] when neither exists or is readable."""
    try:
        with open(os.path.join(root, protocol_rel), encoding="utf-8") as fh:
            proto_lines = fh.read().splitlines()
    except (OSError, UnicodeDecodeError):
        proto_lines = []
    return _protocol_missing_token(proto_lines, protocol_rel)


def _find_protocol_carrier(root: str):
    """Relative path of the protocol carrier document (draft/index.md
    preferred; fallback/index.md as operational fallback), or None."""
    for cand in ("draft/index.md", "fallback/index.md"):
        if os.path.isfile(os.path.join(root, cand)):
            return cand
    return None


def _selector_findings(root: str, rel: str) -> list:
    """(b)+(c) Selector audit artifact predicate (split helper): missing
    class token LOW; an ``(ME)`` token under a fallback session WARNING.
    Documented pre-defer artifacts (retroactive annotation per consensus
    sess-v3-sel-1-closure Action Item 4) are exempt — evidence immutability,
    Commit audit as primary error control."""
    try:
        with open(os.path.join(root, rel), encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError):
        return []
    if "pre-defer" in text:
        return []
    has_token = any(tok in text for tok in _GUARANTEE_CLASS_TOKENS)
    if not has_token:
        return [_finding(
            "guarantee-marker", "low", rel,
            "Selector audit artifact carries no `(PP)`/`(ME)`/`"
            "(LS)` §7.10 guarantee-class token (presence-only "
            "advisory; documentation-rules §7.10)")]
    if "(ME)" in text:
        return [_finding(
            "guarantee-marker", "warning", rel,
            "Selector audit under a fallback session carries an "
            "`(ME)` token — no deterministic code executor exists "
            "on this path, so the claim exceeds the honest class "
            "(BLG-sess-sel-1 defect class; operator Q2=A guard)")]
    return []


def _selector_audit_findings(root: str) -> list:
    """(b)+(c) Selector audit artifacts under sessions/: every
    ``selector-*.md`` is audited (split helper for check_guarantee_marker)."""
    findings = []
    sessions_dir = os.path.join(root, "sessions")
    if not os.path.isdir(sessions_dir):
        return findings
    for sess in sorted(os.listdir(sessions_dir)):
        sess_dir = os.path.join(sessions_dir, sess)
        if not os.path.isdir(sess_dir):
            continue
        for fn in sorted(os.listdir(sess_dir)):
            if not (fn.startswith("selector-") and fn.endswith(".md")):
                continue
            rel = os.path.join("sessions", sess, fn)
            findings.extend(_selector_findings(root, rel))
    return findings


def check_guarantee_marker(root: str) -> list:
    """Presence-only check of documentation-rules §7.10 output-surface markers.

    Surfaces audited (their contracts in draft/index.md / Selector SKILL.md
    mandate the token once deployed — consensus sess-v3-sel-2-markers):
    (a) the PRE-FLIGHT format lines and the WAL actionability format line in
        the protocol document (draft/index.md preferred; fallback/index.md as
        operational fallback) MUST carry a class token — missing token: LOW
        advisory;
    (b) every Selector audit artifact under sessions/ (selector-*.md) MUST
        carry a class token — missing token: LOW advisory;
    (c) fallback-mode guard (operator Q2=A): an `(ME)` token in a
        sessions/*/selector-*.md audit is a WARNING — a fallback session has
        no deterministic executor, so `(ME)` claims more than the call path
        can honestly compute (BLG-sess-sel-1 class).
    Returns at most ``medium``; never-gating.
    """
    findings = []
    # (a) protocol-carrier format lines: PRE-FLIGHT + WAL actionability.
    protocol_rel = _find_protocol_carrier(root)
    if protocol_rel is not None:
        findings.extend(_protocol_carrier_findings(root, protocol_rel))
    # (b)+(c) Selector audit artifacts under sessions/.
    findings.extend(_selector_audit_findings(root))
    return findings