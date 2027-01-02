"""brief-header advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Provenance header sanity checks for session task briefs
(sess-v3-debt-fix4 / fix-list L29). Advisory, medium ceiling, never-gating.
Three mandatory invariants:
  1. exempt-before-parse — no worktree-path declaration → skip entirely
  2. header-only extraction — fields parsed only from Provenance block
  3. distinct finding namespaces — every id prefixed "brief-header*"
"""
import os
import re

from .finding import _finding
from .constants import _KNOWN_PIN_ALIASES
from .brief_io import _field_declaration, _brief_files_under_sessions

#: Regex matching a canonical pin value: semver@sha7+ or draft@sha7+.
_canonical_re = re.compile(r"^(v?\d+\.\d+\.\d+|draft)@[0-9a-fA-F]{7,}$")

#: Recognized modes; a declared mode token must equal one of these or be
#: followed by `/` (form suffix: `operational/v5.0.0`, `dev-dogfood/v3@<sha>`,
#: `dev-engine`, `fallback`). Note: `dev-moderator` was retired with the D4
#: code-Moderator closure (consensus sess-v4-fallback-primary,
#: operator-approved 2026-12-12); historical briefs carrying that mode are
#: flagged low by this advisory rule only (never-gating).
_KNOWN_MODES = ("operational", "dev-engine", "dev-dogfood", "fallback")

#: Exact reason-marker WORD TOKENS that justify analyzer_enabled=false even
#: when Classification demands truthy (T1(2), consensus sess-v4-gate-arbiter
#: rec. 3: substring matching was spoofable — "meta" inside "metamorphosis"
#: passed; tokens are lowercased and split on hyphens/parens, membership is
#: exact word equality, never substring). Single source of truth for Check C.
_REASON_MARKERS = [
    "because",
    "meta",
    "economy",
    "simple",
    "operator",
]

#: Keys extracted from the Provenance header block (header-only extraction,
#: invariant #2); lower-cased with spaces mapped to underscores on store.
_PROVENANCE_KEYS = ("worktree-path", "engine", "arbiter", "pin", "mode",
                    "rollback-anchor", "classification", "analyzer_enabled")


def _provenance_wp_index(lines: list):
    """Index of the first ``worktree-path:`` declaration line, or None."""
    for i, line in enumerate(lines):
        if _field_declaration(line, "worktree-path") is not None:
            return i
    return None


def _rollback_anchor_declaration(line: str):
    """Value of a ``rollback-anchor:`` declaration line, or None. Its
    ``<tag> = <full sha>`` form carries spaces and ``=`` so the single-token
    :func:`_field_declaration` rejects it; accepted here as a plain field so
    the Provenance block parse does not stop at it."""
    cleaned = line.strip()
    comment_at = cleaned.find("<!--")
    if comment_at != -1:
        cleaned = cleaned[:comment_at]
    cleaned = cleaned.lstrip("-*+ \t").strip()
    cleaned = cleaned.replace("**", "").replace("`", "").strip()
    head, sep, tail = cleaned.partition(":")
    if not sep or head.strip().lower() != "rollback-anchor":
        return None
    return tail.strip() or None


def _provenance_field(line: str, result: dict):
    """Store a known-key field declaration from ``line`` into ``result``;
    return the stored (normalized) key, or None when the line declares none."""
    anchor = _rollback_anchor_declaration(line)
    if anchor is not None:
        result["rollback-anchor"] = anchor
        return "rollback-anchor"
    for key in _PROVENANCE_KEYS:
        val = _field_declaration(line, key)
        if val is not None:
            found_key = key.lower().replace(" ", "_")
            result[found_key] = val
            return found_key
    return None


def _parse_provenance_block(lines: list) -> dict[str, str]:
    """Extract field values from the Provenance header block only.

    The block starts at the first ``worktree-path:`` declaration and extends
    downward while lines are blank, field declarations, or ATX headings
    (``## ...`` / ``### ...``).  Parsing stops on the first "prose" line.

    Returns a flat dict mapping lower-cased key → normalised value token.
    An empty dict means no field was extracted from the block.
    """
    # Step 1 – find the worktree-path declaration index
    wp_idx = _provenance_wp_index(lines)
    if wp_idx is None:
        return {}
    result: dict[str, str] = {}
    i = wp_idx
    while i < len(lines):
        stripped = lines[i].strip()
        # blank line? keep going but note we may stop soon
        if stripped == "":
            i += 1
            continue
        # ATX heading? keep going within the block scope
        if stripped.startswith("## ") or stripped.startswith("### "):
            i += 1
            continue
        # field declaration from a known key?
        if _provenance_field(lines[i], result) is not None:
            i += 1
            continue
        # Any other non-blank, non-heading, non-field line = end of block
        break
    return result


def _pin_token(value: str) -> str:
    """First token of a pin field value, or "" when absent/n/a-skipped."""
    if value == "":
        return ""  # absent → not a finding (narrow scope)
    # Strip backticks etc already done by _field_declaration;
    # take the first token.
    token = value.split()[0] if value.strip() else ""
    # n/a → legaly skipped for non-gate sessions
    if not token or token.lower().startswith("n/a"):
        return ""
    return token


def _pin_token_findings(rel: str, pin_field: str, token: str) -> list:
    """Alias / placeholder / canonical / malformed checks for one pin token."""
    findings = []
    # Alias check
    at_pos = token.find("@")
    if at_pos != -1:
        alias = token[:at_pos]
        if alias in _KNOWN_PIN_ALIASES:
            findings.append(_finding(
                "brief-header-alias", "medium", rel,
                f"{pin_field} value {token!r} uses forbidden alias "
                f"{alias!r}; use a canonical semver tag"))
            return findings
    # Placeholder check
    if token == "draft@9662fb7":
        findings.append(_finding(
            "brief-header-placeholder", "medium", rel,
            f"{pin_field} value {token!r} is a COPY-ME stub; "
            f"fill in the real engine pin"))
        return findings
    # Canonical check
    if _canonical_re.match(token):
        return findings  # valid: e.g. v2.0.0@0229e50, draft@23a8186
    # Otherwise: malformed pin form (no @, or bad format)
    if "@" not in token:
        findings.append(_finding(
            "brief-header-pin-form", "medium", rel,
            f"{pin_field} value {token!r} lacks a sha suffix; "
            f"use semver@sha7+ form"))
    else:
        findings.append(_finding(
            "brief-header-pin-form", "medium", rel,
            f"{pin_field} value {token!r} does not match "
            f"canonical pin form semver@sha7+"))
    return findings


def _pin_form_findings(rel: str, headers: dict) -> list:
    """Check A: pin form — engine/arbiter fields of one brief header."""
    findings = []
    for pin_field in ("engine", "arbiter"):
        token = _pin_token(headers.get(pin_field, ""))
        if token:
            findings.extend(_pin_token_findings(rel, pin_field, token))
    return findings


def _mode_findings(rel: str, headers: dict) -> list:
    """Check B: mode — unknown mode (exact known mode or known mode
    followed by ``/`` with a form suffix; a bare lookalike prefix such as
    ``operationalXYZ`` is rejected)."""
    mode_val = headers.get("mode", "")
    if not mode_val:
        return []
    mode_token = mode_val.split()[0] if mode_val.strip() else ""
    if mode_token and not any(
            mode_token == prefix or mode_token.startswith(prefix + "/")
            for prefix in _KNOWN_MODES):
        return [_finding(
            "brief-header-mode", "low", rel,
            f"mode {mode_token!r} does not match any "
            f"known mode ({', '.join(_KNOWN_MODES)})")]
    return []


def _analyzer_raw_line(lines: list) -> str:
    """First line declaring ``analyzer_enabled`` ("" when none)."""
    for line in lines:
        if _field_declaration(line, "analyzer_enabled") is not None:
            return line
    return ""


def _analyzer_val_portion(raw_analyzer_line: str) -> str:
    """Value portion (after ":") of the raw analyzer declaration line."""
    cleaned = raw_analyzer_line.strip()
    cleaned = cleaned.lstrip("-*+ \t").strip()
    cleaned = cleaned.replace("**", "").replace("`", "").strip()
    head, sep, tail = cleaned.partition(":")
    if sep:
        return tail.strip()
    return ""


def _analyzer_reason(val_portion: str) -> bool:
    """T1(2) (sess-v4-gate-arbiter rec. 3): EXACT-token membership —
    parens/hyphens are delimiters, a reason word must equal a
    _REASON_MARKERS token; substring inclusion is spoofable."""
    # Tokenise value tokens: first must be true/false; rest are reason.
    val_tokens = val_portion.split()
    if len(val_tokens) <= 1:
        return False
    reason_words = re.split(r"[^a-z0-9]+",
                            " ".join(val_tokens[1:]).lower())
    return any(w in _REASON_MARKERS for w in reason_words if w)


def _analyzer_findings(rel: str, headers: dict, lines: list) -> list:
    """Check C: analyzer↔Classification consistency."""
    class_val = headers.get("classification", "")
    analyzer_val = headers.get("analyzer_enabled", "")
    if not (class_val and analyzer_val):
        return []
    is_complex = "complex" in class_val.lower()
    is_moderate = "moderate" in class_val.lower()
    is_false = analyzer_val.startswith("false")
    # _field_declaration already normalises the primary token; anything
    # beyond it on the same line is the reason suffix.
    has_reason = _analyzer_reason(
        _analyzer_val_portion(_analyzer_raw_line(lines)))
    if is_complex and is_false and not has_reason:
        return [_finding(
            "brief-header-analyzer", "medium", rel,
            f"Classification Complex requires analyzer_enabled true, "
            f"but got {analyzer_val!r}")]
    if is_moderate and is_false and not has_reason:
        return [_finding(
            "brief-header-analyzer", "low", rel,
            f"Classification Moderate recommends analyzer_enabled true, "
            f"but got {analyzer_val!r}")]
    return []


def check_brief_header(root: str) -> list:
    """Advisory: sanity-check the Provenance header block of session task
    briefs.  Emits at most ``medium`` — never-gating.

    Checks performed:
      A. pin form — alias, placeholder, malformed pin syntax
      B. mode — unknown mode prefix
      C. analyzer↔Classification consistency
    """
    findings: list[dict] = []
    for rel in _brief_files_under_sessions(root):
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                lines = fh.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        # Invariant #1: exempt-before-parse — no worktree-path → skip
        has_wp = any(
            _field_declaration(line, "worktree-path") is not None
            for line in lines
        )
        if not has_wp:
            continue
        # Invariant #2: header-only extraction
        headers = _parse_provenance_block(lines)
        if not headers:
            continue
        findings.extend(_pin_form_findings(rel, headers))
        findings.extend(_mode_findings(rel, headers))
        findings.extend(_analyzer_findings(rel, headers, lines))
    return findings