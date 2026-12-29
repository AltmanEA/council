"""Constants behind the ``classify-bump`` facade (exact pre-split values)."""
from __future__ import annotations

import os
import re

import docmeta  # noqa: F401  (REQUIRED_KEYS drives _META_KEY_LINE_RES)

#: CLI help text (exact pre-split wording).
HELP = ("Read-only diff->bump classifier: proposes patch|minor|major for a "
        "full candidate document (never writes, logs decisions only). "
        "Exit codes: 0 = classification/identical/skipped-guide/report-within-gate; "
        "2 = usage/refusal; 3 = --report escalation-rate gate exceeded.")

#: Minimum token-overlap ratio for a replace-pair to count as patch-clean.
TOKEN_OVERLAP_MIN = 0.85

#: Maximum acceptable escalation rate before the classifier itself is
#: declared wrong (HCD metric, adopted). Reference:
#: sessions/sess-doc-reliability-algo/consensus-doc.md (HCD metric, adopted).
ESCALATION_RATE_MAX = 0.20

#: Decision log, relative to the repository root.
LOG_REL = os.path.join("tools", "state", "classify_log.jsonl")

_ABSTRACTION_LINE_RE = re.compile(r"^Abstraction:[ \t]*(.*?)[ \t]*$")
_META_KEY_LINE_RES = {
    key: re.compile(r"(?m)^" + re.escape(key) + r":[ \t]*\S")
    for key in docmeta.REQUIRED_KEYS
}