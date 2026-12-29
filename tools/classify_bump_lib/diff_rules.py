"""Diff patch/minor/ambiguous verdict rules and the escalation payload behind
the ``classify-bump`` facade (exact pre-split messages; the long verdict walk
is split into cohesive helpers)."""
from __future__ import annotations

import difflib
import re

import tests_helpers

from classify_bump_lib.constants import TOKEN_OVERLAP_MIN


def _pair_ratio(a: str, b: str) -> float:
    """Token-overlap ratio between two lines (tokens = line.split())."""
    return difflib.SequenceMatcher(None, a.split(), b.split()).ratio()


def _is_touched_by_patch_rule(line: str) -> bool:
    """True when ``line`` disqualifies a replace-pair from patch purity:
    ATX heading, fence delimiter, or markdown marker line. Frontmatter
    membership is positional and checked by the caller."""
    stripped = line.strip()
    if tests_helpers.ATX_RE.match(line):
        return True
    if stripped.startswith("```") or stripped.startswith("~~~"):
        return True
    return bool(re.match(r"^\s*(?:[-*+]\s|>\s|\|)", line))


def _replace_pair_is_clean(a_lines: list, b_lines: list, i1: int, j1: int,
                           disk_span, cand_span) -> bool:
    """True when a replace-pair keeps patch purity: equal block length, every
    line pair over TOKEN_OVERLAP_MIN, and no heading/fence/marker line or
    frontmatter line touched."""
    if len(a_lines) != len(b_lines):
        return False
    for k, (a, b) in enumerate(zip(a_lines, b_lines)):
        if _pair_ratio(a, b) < TOKEN_OVERLAP_MIN:
            return False
        if (tests_helpers.ATX_RE.match(a) or tests_helpers.ATX_RE.match(b)
                or _is_touched_by_patch_rule(a) or _is_touched_by_patch_rule(b)
                or disk_span[0] <= i1 + k < disk_span[1]
                or cand_span[0] <= j1 + k < cand_span[1]):
            return False
    return True


def _replace_pairs_are_clean(nonzero: list, old_lines: list, new_lines: list) -> bool:
    """True when every replace opcode in ``nonzero`` is patch-clean; disk/
    candidate metadata spans bound the frontmatter lines (exact pre-split
    semantics: first dirty pair aborts the whole scan)."""
    disk_span = tests_helpers.meta_block_span(old_lines)
    cand_span = tests_helpers.meta_block_span(new_lines)
    for tag, i1, i2, j1, j2 in nonzero:
        if tag != "replace":
            continue
        if not _replace_pair_is_clean(old_lines[i1:i2], new_lines[j1:j2],
                                      i1, j1, disk_span, cand_span):
            return False
    return True


def _classify_verdict(opcodes, disk_text: str, candidate_text: str) -> tuple:
    """Apply rules 2-4 (patch / minor / ambiguous) to nonzero opcodes.

    First rule match wins: pure replace-pair diff that is patch-clean ->
    token-overlap-patch; insert/delete opcodes with only patch-clean
    replaces -> structural-minor; any dirty replace-pair (low ratio, unequal
    replace block, heading/fence/marker/frontmatter line) -> the diff is not
    confidently classifiable -> ambiguous default minor.

    Returns (verdict, rules_triggered, ambiguous, warnings).
    """
    nonzero = [op for op in opcodes if op[0] != "equal"]
    if not nonzero:
        return "none", [], False, []
    has_insdel = any(op[0] in ("insert", "delete") for op in nonzero)
    patch_clean = _replace_pairs_are_clean(
        nonzero, disk_text.splitlines(), candidate_text.splitlines())
    if patch_clean and not has_insdel:
        return "patch", ["token-overlap-patch"], False, []
    if patch_clean and has_insdel:
        return "minor", ["structural-minor"], False, []
    warning = ("ambiguous diff: defaulting to minor per documentation-rules §7.5 "
               "(never silent patch) — operator must confirm the kind")
    return "minor", ["ambiguous-default-minor"], True, [warning]


def _escalation_block(ambiguous: bool) -> dict:
    """Deterministic §6-format escalation payload for escalated outcomes."""
    if ambiguous:
        return {
            "options": [
                "option 1: minor — safe default per consensus (never silent patch)",
                "option 2: review the diff manually and select patch or major explicitly",
            ],
            "recommendation": "minor (per consensus default), operator confirms",
        }
    return {
        "options": [
            "option 1: major — external section references break, "
            "headings must be re-anchored",
            "option 2: keep heading names, apply changes as minor",
        ],
        "recommendation": "major",
    }