"""Link patterns and exempt-tag constants for the check-engine-sync module.

Values and comments are verbatim from the pre-split monolith
``tools/check_engine_sync.py`` (behaviour-preserving re-layout).
"""
from __future__ import annotations

import re

#: Engine-source markdown link token: a backticked path ending .md, capturing
#: an optional draft/ or ../docs/ prefix (documentation-rules §7.9 forbidden
#: forms). Conservative by design (advisory, never-gating): only backticked
#: .md tokens are inspected, so prose mentions and bare filenames are untouched.
_ENGINE_LINK_RE = re.compile(r"`((?:\.\./docs/|draft/)[A-Za-z0-9._/-]+\.md)`")

#: Bare sibling-form engine link (backticked bare filename ending .md —
#: no directory separator). Checked only against the known-engine-name set.
_BARE_LINK_RE = re.compile(r"`([A-Za-z0-9._-]+\.md)`")

#: Repo-root-absolute spec reference (canonical §7.9 form), checked resolvable.
_SPEC_REF_RE = re.compile(r"`(docs/spec/[A-Za-z0-9._/-]+\.md)`")

#: DIST-SOURCE tags whose engine tree is frozen operational history — the advisory
#: engine-links pass skips scanning them so a v1-pinned run does not false-fail on
#: known-good v1 content that legitimately carries ../docs refs (consensus
#: sess-fix-gate-preflight-links REC-1; same exempt set as check_protocol.py
#: _engine_link_source_spaces and check_gate_preflight.py).
_V1_EXEMPT_TAGS = {"v1-latest", "v1-stable", "v2-pre-dev"}