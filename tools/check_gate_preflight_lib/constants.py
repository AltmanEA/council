"""Exempt-tag set and §7.9 link patterns for the check-gate-preflight module.

Values and comments are verbatim from the pre-split monolith
``tools/check_gate_preflight.py`` (behaviour-preserving re-layout; conscious
copy of documentation-rules §7.9 patterns, sole owner is the rule text).
"""
from __future__ import annotations

import re

#: DIST-SOURCE tags whose engine tree is frozen operational history — exempt from
#: the gate pre-flight (same set as check_protocol.py _engine_link_source_spaces and the
#: check_engine_sync v1-exempt pass; consensus sess-fix-engine-links Q3 / §1.5).
_V1_EXEMPT_TAGS = {"v1-latest", "v1-stable", "v2-pre-dev"}

#: Forbidden engine-source markdown link token (documentation-rules §7.9): a
#: backticked .md path carrying a ../docs/ or draft/ prefix — resolves in NEITHER
#: the source dir nor the materialized engine tree. Conscious copy of the §7.9
#: pattern (sole owner is the rule text; see facade docstring).
_ENGINE_FORBIDDEN_LINK_RE = re.compile(
    r"`((?:\.\./docs/|draft/)[A-Za-z0-9._/-]+\.md)`"
)

#: Repo-root-absolute spec reference (canonical §7.9 form): broken when the path
#: does not exist under the repo root. Conscious copy of the §7.9 pattern.
_SPEC_REF_RE = re.compile(r"`(docs/spec/[A-Za-z0-9._/-]+\.md)`")