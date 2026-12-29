"""Frontmatter major rules behind the ``classify-bump`` facade (exact
pre-split logic)."""
from __future__ import annotations

import docmeta
import tests_helpers

from classify_bump_lib.constants import _ABSTRACTION_LINE_RE, _META_KEY_LINE_RES


def _meta_key_present(text: str, key: str) -> bool:
    """True when a `Key: value` line occurs inside the canonical metadata
    block span of ``text`` (geometry from tests_helpers.meta_block_span)."""
    lines = text.splitlines()
    start, end = tests_helpers.meta_block_span(lines)
    return any(_META_KEY_LINE_RES[key].match(ln) for ln in lines[start:end])


def _abstraction_value(text: str):
    """Value of the `Abstraction:` line inside the metadata block, or None
    when the key line is absent."""
    lines = text.splitlines()
    start, end = tests_helpers.meta_block_span(lines)
    for ln in lines[start:end]:
        m = _ABSTRACTION_LINE_RE.match(ln)
        if m:
            return m.group(1)
    return None


def _frontmatter_major_rules(disk_text: str, candidate_text: str) -> list:
    """Major rules b/c evaluated on frontmatter lines BEFORE strict parsing
    of the candidate (a removed required key would otherwise surface as an
    unparsable-candidate refusal instead of a major verdict)."""
    rules = []
    for key in docmeta.REQUIRED_KEYS:
        if _meta_key_present(disk_text, key) and not _meta_key_present(candidate_text, key):
            rules.append("required-key-removed")
            break
    disk_abstraction = _abstraction_value(disk_text)
    cand_abstraction = _abstraction_value(candidate_text)
    if (disk_abstraction is not None and cand_abstraction is not None
            and disk_abstraction != cand_abstraction):
        rules.append("abstraction-changed")
    return rules