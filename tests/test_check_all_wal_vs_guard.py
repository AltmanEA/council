#!/usr/bin/env python3
"""Tests for the wal-vs-guard advisory rule.

Consensus sess-v3-r3-guard-rails (REC-4): wal.jsonl without a complete
pre/post pair of ``starter-ritual`` transitions when a task brief declares
Provenance intent → project-wide advisory ``medium``.

Fixture style mirrors tests/test_check_all_ca3_skipguard.py: build an
isolated tree with a minimal sessions/<id>/ layout, then vary reality.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_protocol  # noqa: E402

_RULE = "wal-vs-guard"

# ── Brief templates ──────────────────────────────────────────────────────────

_SESSION_ACTIVE_PROVENANCE_HEADING = """\
# Session Task Brief

## Session Provenance

- worktree-path: /home/pn/projects/council-dev
- mode: dev-dogfood
- engine: draft@abc1234
"""

_SESSION_ACTIVE_INLINE = """\
# Session Task Brief

- session: sess-x
- mode: dev-engine
- engine: v2.0.0@0229e50
"""

_TEMPLATE_BRIEF_EMPTY_PROVENANCE = """\
# Session Task Brief

## Session Provenance

- worktree-path:
- mode:
- engine:
"""

_NO_PROVENANCE = """\
# Session Task Brief

Just a plain brief, no provenance at all.
"""


def _wal_lines(records):
    """Join list of dicts as JSONL lines."""
    return "\n".join(json.dumps(r) for r in records) + "\n"


class _Fixture:
    """Isolated repo with a single session dir holding a task brief and optionally wal.jsonl."""

    def __init__(self, brief="", *, wal=None, session="sess-demo"):
        self.root = os.path.join(tempfile.mkdtemp(), "repo")
        self.sess = os.path.join(self.root, "sessions", session)
        os.makedirs(self.sess)
        if brief:
            with open(os.path.join(self.sess, "task-brief.md"), "w") as fh:
                fh.write(brief)
        if wal is not None:
            with open(os.path.join(self.sess, "wal.jsonl"), "w") as fh:
                fh.write(wal)

    def findings(self):
        return check_protocol.check_wal_vs_guard(self.root)


class TestWalVsGuardAdvisory(unittest.TestCase):

    # ── 1. Active brief + complete pre/post pair → 0 findings ───────────

    def test_active_brief_complete_pair_zero_findings(self):
        """Test case 1: session-active brief with full starter-ritual pre/post pair → silent."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "starter-ritual", "status": "pre"},
                {"transition": "starter-ritual", "status": "post"},
            ])
        )
        self.assertEqual(fx.findings(), [])

    # ── 2. Active brief, missing starter-ritual entirely → 1 finding ───

    def test_active_brief_no_starter_ritual_at_all(self):
        """Test case 2: session-active brief, wal.jsonl has NO record for starter-ritual → exactly 1 finding."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "other-transition", "status": "done"},
            ])
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")
        self.assertIn("task-brief.md", fs[0]["file"])

    # ── 3. Pre without post → finding ──────────────────────────────────

    def test_pre_without_post(self):
        """Test case 3: wal.jsonl has pre but no post → finding."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "starter-ritual", "status": "pre"},
            ])
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")

    # ── 4. Post without pre → finding ──────────────────────────────────

    def test_post_without_pre(self):
        """Test case 4: wal.jsonl has post but no pre → finding."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "starter-ritual", "status": "post"},
            ])
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")

    # ── 5. wal.jsonl missing at all → finding ──────────────────────────

    def test_wal_jsonl_missing(self):
        """Test case 5: active brief present but no wal.jsonl → finding."""
        fx = _Fixture(brief=_SESSION_ACTIVE_PROVENANCE_HEADING, wal=None)
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")

    # ── 6. Template (empty provenance) → ignored ──────────────────────

    def test_template_brief_ignored(self):
        """Test case 6: brief with empty/missing provenance → 0 findings, even without wal.jsonl."""
        fx = _Fixture(brief=_TEMPLATE_BRIEF_EMPTY_PROVENANCE, wal=None)
        self.assertEqual(fx.findings(), [])

    # ── 7a. Garbage in wal.jsonl does NOT crash ───────────────────────

    def test_garbage_in_wal_does_not_crash(self):
        """Test case 7a: invalid lines in wal.jsonl do not crash scan."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal="this is not json\n{broken}\ngarbage\n"
        )
        self.assertIsInstance(fx.findings(), list)

    # ── 7b. Garbage + valid complete pair → 0 findings ────────────────

    def test_garbage_with_valid_pair_zero_findings(self):
        """Test case 7b: garbage mixed with a valid complete pair → 0 findings."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal="garbage\n"
                + _wal_lines([
                    {"transition": "starter-ritual", "status": "pre"},
                    {"transition": "starter-ritual", "status": "post"},
                ])
        )
        self.assertEqual(fx.findings(), [])

    # ── 8. Registration ───────────────────────────────────────────────

    def test_registered_in_rule_groups(self):
        """Test case 8: check_protocol.RULE_GROUPS['wal-vs-guard'] == {'wal-vs-guard'}."""
        self.assertIn(_RULE, check_protocol.RULE_GROUPS)
        self.assertEqual(check_protocol.RULE_GROUPS[_RULE], {_RULE})

    # ── 9. Filtered scan returns only wal-vs-guard findings ───────────

    def test_scan_dispatches_group(self):
        """Test case 9: scan(root, rules=['wal-vs-guard']) returns only wal-vs-guard findings."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([{"transition": "foo", "status": "bar"}])
        )
        findings = check_protocol.scan(fx.root, rules=[_RULE])
        # We should get exactly 1 finding from this fixture
        self.assertTrue(len(findings) >= 1)
        # All returned findings must be our rule
        self.assertTrue(all(f["rule"] == _RULE for f in findings))

    # ── 10. Other transition types don't count as starter-ritual pair ─

    def test_other_transition_no_false_positive(self):
        """Test case 10: other transition labels do not satisfy the pair predicate."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "ATOMICITY-SLOT", "status": "pre"},
                {"transition": "ATOMICITY-SLOT", "status": "post"},
            ])
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)

    # ── Inline identity-style provenance also works ───────────────────

    def test_inline_provenance_identity(self):
        """Also check that inline `- session: <val>` style makes brief active."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_INLINE,
            wal=None  # no wal → should find
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)

    # ── No sessions dir ──────────────────────────────────────────────

    def test_no_sessions_dir(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        os.makedirs(root, exist_ok=True)
        self.assertEqual(check_protocol.check_wal_vs_guard(root), [])

    # ── Unreadable brief skipped ─────────────────────────────────────

    def test_unreadable_brief_skipped(self):
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([])
        )
        self.assertEqual(len(fx.findings()), 1)  # sanity
        os.remove(os.path.join(fx.sess, "task-brief.md"))
        self.assertEqual(fx.findings(), [])

    # ── Severity ceiling medium ──────────────────────────────────────

    def test_severity_ceiling_medium(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        for sid in ("sess-a", "sess-b"):
            d = os.path.join(root, "sessions", sid)
            os.makedirs(d)
            with open(os.path.join(d, "task-brief.md"), "w") as fh:
                fh.write(_SESSION_ACTIVE_PROVENANCE_HEADING)
        fs = check_protocol.check_wal_vs_guard(root)
        self.assertEqual(len(fs), 2)
        self.assertTrue(all(f["severity"] == "medium" for f in fs))

    # ── Scan group token normalisation ───────────────────────────────

    def test_scan_group_token_normalized(self):
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=None
        )
        findings = check_protocol.scan(fx.root, rules=["wal_vs_guard"])
        self.assertTrue(any(f["rule"] == _RULE for f in findings))


# ── F-5 extensions: transition closure + draft-guard hash anchor ────────────
# Measure F-5, consensus sess-v3-wing3-frictionlog §Реестр, approved by the
# operator 2026-12-11 (gate sess-v3-gate-arbiter-g). Two additional predicates
# on the wal-vs-guard rule:
#   (a) closure — every transition name must have pre-count == post-count at
#       session close; parallel batched reviews (N pre, then N post) are
#       legitimate because totals match;
#   (b) hash anchor — a brief declaring `draft-guard-kickoff-hash:` must match
#       an independent recompute of sha256 over draft/ at the declared `pin:`
#       ref (files sorted by name; name utf-8 then content bytes; first 16
#       hex). A `guard-finish:` field in consensus-doc is checked the same
#       way. Missing pin ref / no git repo / no draft tree ⇒ silent.

_SESSION_ACTIVE_PINNED = """\
# Session Task Brief

## Session Provenance

- worktree-path: /home/pn/projects/council-dev
- MODE: dev-dogfood/v3@abc1234
- engine: draft@abc1234
- arbiter: v2.0.0@0229e50
- pin: {pin}
- draft-guard-kickoff-hash: {hash}
"""

_FULL_PAIRS_WAL = _wal_lines([
    {"transition": "starter-ritual", "status": "pre"},
    {"transition": "starter-ritual", "status": "post"},
    {"transition": "review-architect", "status": "pre"},
    {"transition": "review-architect", "status": "post"},
    {"transition": "consensus-doc", "status": "pre"},
    {"transition": "consensus-doc", "status": "post"},
])


def _expected_draft_hash(files):
    """Reference implementation of the guard formula (spec, not copied code):
    sha256 over files sorted by name; per file: name (utf-8) then content."""
    import hashlib
    h = hashlib.sha256()
    for name in sorted(files):
        h.update(name.encode("utf-8"))
        h.update(files[name])
    return h.hexdigest()[:16]


class _GitFixture:
    """Isolated git repo with draft/ committed at tag, plus one session dir."""

    def __init__(self, files, pin="draft-freeze-test", session="sess-demo",
                 brief=None, consensus=None, wal=_FULL_PAIRS_WAL):
        self.root = os.path.join(tempfile.mkdtemp(), "repo")
        self.draft = os.path.join(self.root, "draft")
        os.makedirs(self.draft)
        for name, content in files.items():
            with open(os.path.join(self.draft, name), "wb") as fh:
                fh.write(content)
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "freeze point")
        self.git("tag", "-a", pin, "-m", "freeze")
        self.sess = os.path.join(self.root, "sessions", session)
        os.makedirs(self.sess)
        if brief:
            with open(os.path.join(self.sess, "task-brief.md"), "w") as fh:
                fh.write(brief)
        if consensus:
            with open(os.path.join(self.sess, "consensus-doc.md"), "w") as fh:
                fh.write(fh_consensus_text(consensus))
        if wal is not None:
            with open(os.path.join(self.sess, "wal.jsonl"), "w") as fh:
                fh.write(wal)

    def git(self, *args):
        import subprocess
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, check=True)

    def findings(self):
        return check_protocol.check_wal_vs_guard(self.root)


def fh_consensus_text(text):
    return text


_CONSENSUS_TEMPLATE = """\
# Consensus Document

- pin: {pin}
- guard-finish: {hash}

## Decision
ok
"""


class TestTransitionClosure(unittest.TestCase):
    """(a) pre/post totals per transition must match at session close."""

    def test_balanced_batch_zero_findings(self):
        """3 pre for parallel reviews then 3 post — totals match → silent."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "starter-ritual", "status": "pre"},
                {"transition": "starter-ritual", "status": "post"},
                {"transition": "review-architect", "status": "pre"},
                {"transition": "review-reliability-security", "status": "pre"},
                {"transition": "review-human-centric", "status": "pre"},
                {"transition": "review-architect", "status": "post"},
                {"transition": "review-reliability-security", "status": "post"},
                {"transition": "review-human-centric", "status": "post"},
            ]))
        self.assertEqual(fx.findings(), [])

    def test_unclosed_transition_finding(self):
        """pre with no matching post → closure finding (beyond starter pair)."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "starter-ritual", "status": "pre"},
                {"transition": "starter-ritual", "status": "post"},
                {"transition": "review-architect", "status": "pre"},
            ]))
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")
        self.assertIn("review-architect", fs[0]["description"])


class TestGuardHashAnchor(unittest.TestCase):
    """(b) declared kickoff/finish hash must match independent recompute."""

    def setUp(self):
        self.files = {"index.md": b"ENGINE RULES", "notes.md": b"aux"}
        self.expected = _expected_draft_hash(self.files)

    def test_matching_kickoff_silent(self):
        fx = _GitFixture(self.files,
                         brief=_SESSION_ACTIVE_PINNED.format(
                             pin="draft-freeze-test", hash=self.expected))
        self.assertEqual(fx.findings(), [])

    def test_mismatching_kickoff_finding(self):
        fx = _GitFixture(self.files,
                         brief=_SESSION_ACTIVE_PINNED.format(
                             pin="draft-freeze-test",
                             hash="0" * 16))
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertIn("kickoff", fs[0]["description"])
        self.assertEqual(fs[0]["severity"], "medium")

    def test_missing_pin_silent(self):
        """pin: n/a — cannot recompute → no hash predicate, no false positive."""
        brief = _SESSION_ACTIVE_PINNED.format(
            pin="does-not-exist", hash="0" * 16)
        fx = _GitFixture(self.files, brief=brief)
        self.assertEqual(fx.findings(), [])

    def test_finish_mismatch_finding(self):
        brief = _SESSION_ACTIVE_PINNED.format(
            pin="draft-freeze-test", hash=self.expected)
        consensus = _CONSENSUS_TEMPLATE.format(
            pin="draft-freeze-test", hash="f" * 16)
        fx = _GitFixture(self.files, brief=brief, consensus=consensus)
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertIn("consensus-doc.md", fs[0]["file"])
        self.assertIn("finish", fs[0]["description"])

    def test_finish_match_silent(self):
        brief = _SESSION_ACTIVE_PINNED.format(
            pin="draft-freeze-test", hash=self.expected)
        consensus = _CONSENSUS_TEMPLATE.format(
            pin="draft-freeze-test", hash=self.expected)
        fx = _GitFixture(self.files, brief=brief, consensus=consensus)
        self.assertEqual(fx.findings(), [])

    def test_no_git_repo_silent(self):
        """Plain (non-git) fixture tree → hash predicate stays silent."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PINNED.format(
                pin="draft-freeze-test", hash="0" * 16),
            wal=_FULL_PAIRS_WAL)
        self.assertEqual(fx.findings(), [])


# ── [A15] presence-predicates for window-session guard-chain carriers ───────
# Target task T2(WIP), sess-v4-gate-arbiter rek. 4 (anti-self-witness): an
# in-scope brief — mode startswith ``dev-dogfood``, engine ^draft@[0-9a-f]{7,},
# non-empty pin — must carry both draft-guard fields; silent absence is no
# longer compensated by post-hoc recompute. Findings are marked ``kickoff-hash
# presence [A15]`` / ``finish hash carrier [A15]`` to tell them apart from
# hash-anchor findings (same rule id); values stay unexamined here.

_KICKOFF_PAIRS_WAL = _wal_lines(
    {"transition": "starter-ritual", "status": s} for s in ("pre", "post"))


def _presence_brief(mode="dev-dogfood", engine="draft@abc1234", *, pin=None,
                    kickoff=None):
    """Minimal session-provenance brief with optional pin/kickoff lines."""
    text = f"# Session Task Brief\n\n## Session Provenance\n\n- worktree-path: /home/pn/projects/council-dev\n- mode: {mode}\n- engine: {engine}\n"
    if pin is not None:
        text += f"- pin: {pin}\n"
    if kickoff is not None:
        text += f"- draft-guard-kickoff-hash: {kickoff}\n"
    return text


class TestKickoffHashPresence(unittest.TestCase):
    """(c) Presence of the kickoff/finish hash carriers on D2-legitimized
    window-session briefs (scope: dev-dogfood + draft@<hex> + declared pin)."""

    def setUp(self):
        self.root = os.path.join(tempfile.mkdtemp(), "repo")
        self.sess = os.path.join(self.root, "sessions", "sess-demo")
        os.makedirs(self.sess)

    def build(self, brief, consensus=None, wal=_KICKOFF_PAIRS_WAL):
        for name, content in (("task-brief.md", brief), ("consensus-doc.md",
                              consensus), ("wal.jsonl", wal)):
            if content is not None:
                with open(os.path.join(self.sess, name), "w") as fh:
                    fh.write(content)

    def presence_findings(self):
        """Keep only [A15]-marked findings — the contract puts the distinction
        from hash-anchor siblings in the description."""
        return [f for f in check_protocol.check_wal_vs_guard(self.root)
                if "[a15]" in f.get("description", "").lower()]

    def test_scope_kickoff_missing_fires(self):
        """In-scope brief without `draft-guard-kickoff-hash:` → exactly 1
        presence finding (rule wal-vs-guard, severity medium, file=brief)."""
        self.build(_presence_brief(pin="draft-freeze-test"))
        fs = self.presence_findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual((fs[0]["rule"], fs[0]["severity"]), (_RULE, "medium"))
        self.assertIn("task-brief.md", fs[0]["file"])
        self.assertIn("kickoff-hash presence [A15]", fs[0]["description"])

    def test_scope_kickoff_present_silent(self):
        """16-hex kickoff hash + complete wal pair → all predicates silent."""
        self.build(_presence_brief(pin="draft-freeze-test", kickoff="a" * 16))
        self.assertEqual(check_protocol.check_wal_vs_guard(self.root), [])

    def test_scope_finish_missing_fires(self):
        """Kickoff present, consensus-doc exists but lacks `guard-finish:` →
        1 presence finding pointing at consensus-doc.md."""
        self.build(_presence_brief(pin="draft-freeze-test", kickoff="a" * 16),
                   consensus="# Consensus Document\n\n## Decision\nok\n")
        fs = self.presence_findings()
        self.assertEqual(len(fs), 1)
        self.assertIn("consensus-doc.md", fs[0]["file"])
        self.assertIn("finish hash carrier [A15]", fs[0]["description"])
        self.assertEqual((fs[0]["rule"], fs[0]["severity"]), (_RULE, "medium"))

    def test_scope_finish_present_silent(self):
        """Kickoff + `guard-finish:` (16 hex) in consensus → 0 presence."""
        self.build(_presence_brief(pin="draft-freeze-test", kickoff="a" * 16),
                   consensus=_CONSENSUS_TEMPLATE.format(
                       pin="draft-freeze-test", hash="b" * 16))
        self.assertEqual(self.presence_findings(), [])

    def test_out_scope_mode_engine_silent(self):
        """mode dev-engine + semver engine, no kickoff, no pin → out of scope."""
        self.build(_presence_brief(mode="dev-engine", engine="v3.0.0@3b7ea06"))
        self.assertEqual(self.presence_findings(), [])

    def test_out_scope_no_pin_silent(self):
        """dogfood+draft@ but no `pin:` line → historical exempt by scope."""
        self.build(_presence_brief(kickoff="a" * 16))
        self.assertEqual(self.presence_findings(), [])

    def test_kickoff_garbage_not_presence_concern(self):
        """kickoff value 'zzz' (not 16 hex) → presence stays silent; the
        value is checked by the hash-anchor predicate (its territory)."""
        self.build(_presence_brief(pin="draft-freeze-test", kickoff="zzz"))
        self.assertEqual(self.presence_findings(), [])

    def test_no_consensus_silent(self):
        """In scope + kickoff present, consensus-doc absent → 0 presence."""
        self.build(_presence_brief(pin="draft-freeze-test", kickoff="a" * 16))
        self.assertEqual(self.presence_findings(), [])


class TestOperationalProvenance(unittest.TestCase):
    """Operational v5 briefs carry provenance under ``## Provenance (...)``
    with ``MODE: operational/<version>`` / ``engine: <version>@<sha>`` (and
    sometimes as a top-level header without a heading). Both forms must
    activate wal-vs-guard; commented template examples must not."""

    _OPERATIONAL_HEADING = """\
# Session Task Brief

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** C:\\workspace\\council
- **MODE:** operational/v5.0.0
- **engine:** v5.0.0@9205a99
- **arbiter:** n/a (meta, no gate)
"""

    _OPERATIONAL_TOP_LEVEL = """\
# Session Task Brief

MODE: operational/v5.0.0
engine: v5.0.0@9205a99
arbiter: n/a (meta, no gate)
"""

    _TEMPLATE_WITH_COMMENTED_COPY_ME = """\
# Session Task Brief

## Provenance (mandatory, copied to consensus-doc header)
<!-- COPY-ME (commented example):
MODE: dev-dogfood/v3@9662fb7
engine: draft@9662fb7
arbiter: v0.6.1@3d29792 -->
- **worktree-path:**
- **MODE:**
- **engine:**
"""

    def test_operational_heading_form_is_active(self):
        fx = _Fixture(brief=self._OPERATIONAL_HEADING, wal=None)
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")

    def test_operational_heading_form_with_pair_is_silent(self):
        fx = _Fixture(
            brief=self._OPERATIONAL_HEADING,
            wal=_wal_lines([
                {"transition": "starter-ritual", "status": "pre"},
                {"transition": "starter-ritual", "status": "post"},
            ]))
        self.assertEqual(fx.findings(), [])

    def test_operational_top_level_header_is_active(self):
        fx = _Fixture(brief=self._OPERATIONAL_TOP_LEVEL, wal=None)
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)

    def test_commented_template_copy_me_not_active(self):
        fx = _Fixture(brief=self._TEMPLATE_WITH_COMMENTED_COPY_ME, wal=None)
        self.assertEqual(fx.findings(), [])

    def test_operational_header_without_engine_not_active(self):
        fx = _Fixture(
            brief="# Session Task Brief\n\nMODE: operational/v5.0.0\n",
            wal=None)
        self.assertEqual(fx.findings(), [])

    def test_heading_with_arbiter_only_not_active(self):
        fx = _Fixture(
            brief=("# Session Task Brief\n\n## Provenance\n\n"
                   "- arbiter: n/a (meta)\n"),
            wal=None)
        self.assertEqual(fx.findings(), [])


if __name__ == "__main__":
    unittest.main()
