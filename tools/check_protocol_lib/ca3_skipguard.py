"""ca3-skipguard advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Silent CA-3 clarification-pass skip detection.
Consensus sess-fix-ca3-skipguard (fix-list L28 / BLG-sess-doc-1). The
fallback orchestrator self-classifies a task Simple/meta and may silently
skip the mandatory CA-3 (Hybrid Grill) pass, leaving neither a trace
artifact nor a documented reason — indistinguishable from silent suppression
(the RS-AUD-002/003 audit-trail gap). The guard verifies *documentation
existence*, not classification correctness (the latter would recreate the
circular self-validation the council rejected). Ceiling medium → never
gates the pre-commit hook (never-gating); blocking pre-flight stays
BLG-sess-doc-4. Missing/unreadable files are skipped (never crash the scan).
"""
import os

from .finding import _finding
from .brief_io import (_field_declaration, _field_declared,
                       _brief_files_under_sessions)

_CA3_INTENT_KEY = "enable_clarification_pass"
_CA3_SKIP_KEYS = ("ca3_skipped", "ca3_skip_reason")


def _ca3_trace_exists(root: str, brief_rel: str) -> bool:
    """True when a ``ca3-clarify*`` trace lives in the brief's session dir
    (``sessions/<id>/`` or ``sessions/<id>/service-agents/``)."""
    sess_dir = os.path.dirname(os.path.join(root, brief_rel))
    for base in (sess_dir, os.path.join(sess_dir, "service-agents")):
        try:
            entries = os.listdir(base)
        except OSError:
            continue
        if any(name.startswith("ca3-clarify") for name in entries):
            return True
    return False


def check_ca3_skipguard(root: str) -> list:
    """Advisory: a brief that opts into the CA-3 clarification pass but leaves
    neither a trace artifact nor a documented skip reason is a silent-skip
    (BLG-sess-doc-1). Emits at most ``medium`` — never-gating."""
    findings = []
    for rel in _brief_files_under_sessions(root):
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                lines = fh.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        intent = False
        skip_documented = False
        for line in lines:
            val = _field_declaration(line, _CA3_INTENT_KEY)
            if val is not None and val.startswith("true"):
                intent = True
            for key in _CA3_SKIP_KEYS:
                if _field_declared(line, key):
                    skip_documented = True
        if not intent or skip_documented:
            continue  # pass not intended, or skip already documented
        if _ca3_trace_exists(root, rel):
            continue  # pass ran and left its trace
        findings.append(_finding(
            "ca3-skipguard", "medium", rel,
            "task brief declares `enable_clarification_pass: true` but the "
            "session dir has no `ca3-clarify.jsonl` trace and the brief "
            "carries no `ca3_skipped`/`ca3_skip_reason` line — the CA-3 "
            "clarification pass was silently skipped (BLG-sess-doc-1); run "
            "the pass or document the economy/meta skip"))
    return findings