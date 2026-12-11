"""Contract tests for ``tools.moderator_cli`` — argparse-based CLI entry point.

Groups:
  (a) TestCLInit — init creates manifest + session.started event.
  (b) TestCLIRecordPhase — record-phase writes phase file + chained manifest.
  (c) TestCLIConsensusAllAgree — phase4 all agree → to_state 5 line.
  (d) TestCLIConsensusNoConsensus — budgeted repeat decrements budget on disk.
  (e) TestCLIBlockedRole — blocked-escalation → awaiting-operator + escalation.
  (f) TestCLIStatus — prints 10-key projection from Moderator.status().
  (g) TestCLIRecoverTampered — crash-recovery never raises, exit 0; manifest_ok False.
  (h) TestCLIFooterCost — every command prints footer-cost with three keys.

Stub pattern from test_moderator_persistence_session.py: stub the module-level
_check_local in moderator.persistence.session to always pass ext4.
"""
import unittest
import os
import json
import sys
import tempfile
import io
import contextlib


# Ensure tools/ is importable (mirror convention used in other tests)
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

# Stub the pre-flight check so SessionStore accepts our temp root.
import moderator.persistence.session as _sessmod
from moderator.persistence.preflight import PreFlight as _PF_OK
_sessmod._check_local = lambda path, **_kw: _PF_OK(ok=True, fstype="ext4")


def _make_status_statuses():
    """Return a list of role-status dicts (as moderator.layer0 expects)."""
    return [
        {"role_id": "architect", "status": "agree", "extraction": "parsed"},
        {"role_id": "security", "status": "agree", "extraction": "parsed"},
        {"role_id": "designer", "status": "agree", "extraction": "parsed"},
    ]


class TestCLInit(unittest.TestCase):
    """init subcommand creates manifest + session.started event."""

    def _run(self, *args):
        import tools.moderator_cli as cli  # noqa: E402
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(list(args))
        return rc, buf.getvalue()

    def test_init_creates_manifest(self):
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-init-test"
            clock_val = "2026-12-04T12:00:00Z"
            rc, out = self._run("--root", root, "--session", sid, "--clock",
                                clock_val, "init", "--mode", "session")
            self.assertEqual(rc, 0)
            manifest_path = os.path.join(root, sid, "manifest.json")
            self.assertTrue(os.path.exists(manifest_path))
            manifest = json.loads(open(manifest_path).read())
            self.assertEqual(manifest["session_id"], sid)
            self.assertEqual(manifest["current_phase"], 1)
            self.assertEqual(manifest["phase_state"], "active")
            self.assertEqual(manifest["no_consensus_budget"], 3)

    def test_init_emits_session_started_event(self):
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-event-test"
            rc, out = self._run("--root", root, "--session", sid, "init")
            events_path = os.path.join(root, sid, "events.jsonl")
            self.assertTrue(os.path.exists(events_path))
            lines = open(events_path).readlines()
            self.assertGreater(len(lines), 0)
            first_evt = json.loads(lines[0])
            self.assertEqual(first_evt["event_type"], "session.started")


class TestCLIRecordPhase(unittest.TestCase):
    """record-phase writes phase-N.json + updates manifest."""

    def _run(self, *args):
        import tools.moderator_cli as cli  # noqa: E402
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(list(args))
        return rc, buf.getvalue()

    def test_record_phase_writes_phase_file(self):
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-record-phase"
            self._run("--root", root, "--session", sid, "init")
            rc, _ = self._run("--root", root, "--session", sid,
                              "record-phase", "--phase", "1", "--status", "complete")
            self.assertEqual(rc, 0)
            phase_path = os.path.join(root, sid, "phase-1.json")
            self.assertTrue(os.path.exists(phase_path))
            pf = json.loads(open(phase_path).read())
            self.assertEqual(pf["phase_id"], 1)
            self.assertEqual(pf["status"], "complete")

    def test_record_phase_updates_manifest_current_phase(self):
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-chained-manifest"
            self._run("--root", root, "--session", sid, "init")
            self._run("--root", root, "--session", sid,
                      "record-phase", "--phase", "1", "--status", "complete")
            manifest = json.load(open(os.path.join(root, sid, "manifest.json")))
            self.assertEqual(manifest["current_phase"], 1)


class TestCLIConsensusAllAgree(unittest.TestCase):
    """phase4 with all-agree roles → to_state 5."""

    def _run(self, *args):
        import tools.moderator_cli as cli  # noqa: E402
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(list(args))
        return rc, buf.getvalue()

    def test_phase4_all_agree_to_state_5(self):
        statuses = _make_status_statuses()
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-consensus-all"
            self._run("--root", root, "--session", sid, "init")
            status_file = os.path.join(root, "statuses.json")
            json.dump(statuses, open(status_file, "w"))
            rc, out = self._run("--root", root, "--session", sid,
                                "phase4", "--statuses", status_file)
            self.assertEqual(rc, 0)
            lines = out.strip().splitlines()
            result_line = None
            for line in lines:
                if line.startswith("phase4-result:"):
                    result_line = line.split(":", 1)[1].strip()
                    break
            self.assertIsNotNone(result_line)
            result = json.loads(result_line)
            self.assertEqual(result.get("to_state"), 5)


class TestCLIConsensusNoConsensus(unittest.TestCase):
    """No-consensus outcome repeats with budget decrement."""

    def _run(self, *args):
        import tools.moderator_cli as cli  # noqa: E402
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(list(args))
        return rc, buf.getvalue()

    def test_no_consensus_decrements_budget(self):
        # All core roles report "blocked-in-scope"
        statuses = [
            {"role_id": "architect", "status": "blocked-in-scope", "extraction": "parsed"},
            {"role_id": "security", "status": "blocked-in-scope", "extraction": "parsed"},
            {"role_id": "designer", "status": "blocked-in-scope", "extraction": "parsed"},
        ]
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-no-consensus"
            self._run("--root", root, "--session", sid, "init",
                      "--roles", "architect,security,designer")
            status_file = os.path.join(root, "statuses.json")
            json.dump(statuses, open(status_file, "w"))
            rc, out = self._run("--root", root, "--session", sid,
                                "phase4", "--statuses", status_file)
            self.assertEqual(rc, 0)
            manifest = json.load(open(os.path.join(root, sid, "manifest.json")))
            self.assertEqual(manifest["no_consensus_budget"], 2)  # 3 - 1

    def test_blocked_role_sets_awaiting_operator(self):
        statuses = [
            {"role_id": "architect", "status": "blocked-escalation",
             "extraction": "parsed", "escalation_reason": "irresolvable-conflict"},
            {"role_id": "security", "status": "blocked-escalation",
             "extraction": "parsed", "escalation_reason": "irresolvable-conflict"},
            {"role_id": "designer", "status": "blocked-escalation",
             "extraction": "parsed", "escalation_reason": "irresolvable-conflict"},
        ]
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-blocked-role"
            self._run("--root", root, "--session", sid, "init")
            status_file = os.path.join(root, "statuses.json")
            json.dump(statuses, open(status_file, "w"))
            rc, out = self._run("--root", root, "--session", sid,
                                "phase4", "--statuses", status_file)
            self.assertEqual(rc, 0)
            manifest = json.load(open(os.path.join(root, sid, "manifest.json")))
            self.assertEqual(manifest["phase_state"], "awaiting-operator")
            # Check escalation file exists — contract: escalation-<id>.json
            # (moderator/persistence/escalation.py ESC_PREFIX), not a fixed name.
            esc_files = [
                f for f in os.listdir(os.path.join(root, sid))
                if f.startswith("escalation-") and f.endswith(".json")
            ]
            self.assertTrue(esc_files)


class TestCLIStatus(unittest.TestCase):
    """status prints 10-key projection from Moderator.status()."""

    def _run(self, *args):
        import tools.moderator_cli as cli  # noqa: E402
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(list(args))
        return rc, buf.getvalue()

    def test_status_prints_projection(self):
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-status"
            self._run("--root", root, "--session", sid, "init")
            rc, out = self._run("--root", root, "--session", sid, "status")
            self.assertEqual(rc, 0)
            lines = out.strip().splitlines()
            status_line = None
            for line in lines:
                if line.startswith("status:"):
                    status_line = line.split(":", 1)[1].strip()
                    break
            self.assertIsNotNone(status_line)
            proj = json.loads(status_line)
            self.assertIn("session_id", proj)
            self.assertIn("mode", proj)
            self.assertIn("current_phase", proj)
            self.assertIn("phase_state", proj)
            self.assertIn("artifacts", proj)


class TestCLIRecoverTampered(unittest.TestCase):
    """recover on tampered manifest never raises, exit 0."""

    def _run(self, *args):
        import tools.moderator_cli as cli  # noqa: E402
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(list(args))
        return rc, buf.getvalue()

    def test_recover_tampered_manifest_ok(self):
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-recover-tamper"
            self._run("--root", root, "--session", sid, "init")
            # Tamper current_phase
            manifest_path = os.path.join(root, sid, "manifest.json")
            raw = json.load(open(manifest_path))
            raw["current_phase"] = 99999
            json.dump(raw, open(manifest_path, "w"))
            rc, out = self._run("--root", root, "--session", sid, "recover")
            self.assertEqual(rc, 0)
            lines = out.strip().splitlines()
            recover_line = None
            for line in lines:
                if line.startswith("recover:"):
                    recover_line = line.split(":", 1)[1].strip()
                    break
            self.assertIsNotNone(recover_line)
            rr = json.loads(recover_line)
            self.assertIn("manifest_ok", rr)
            self.assertFalse(rr["manifest_ok"])


class TestCLIFooterCost(unittest.TestCase):
    """Every command prints footer-cost with the three keys."""

    def _run(self, *args):
        import tools.moderator_cli as cli  # noqa: E402
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(list(args))
        return rc, buf.getvalue()

    def _parse_footer_cost(self, output):
        for line in output.strip().splitlines():
            if line.startswith("footer-cost:"):
                payload = json.loads(line.split(":", 1)[1].strip())
                return payload
        return None

    def test_footer_cost_keys_init(self):
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-footer-init"
            _, out = self._run("--root", root, "--session", sid, "init")
            fc = self._parse_footer_cost(out)
            self.assertIsNotNone(fc)
            self.assertIn("phase4_duration_ms", fc)
            self.assertIn("touchpoints", fc)
            self.assertIn("replays", fc)

    def test_footer_cost_keys_phase4(self):
        statuses = _make_status_statuses()
        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cli-footer-p4"
            self._run("--root", root, "--session", sid, "init")
            status_file = os.path.join(root, "statuses.json")
            json.dump(statuses, open(status_file, "w"))
            _, out = self._run("--root", root, "--session", sid,
                               "phase4", "--statuses", status_file)
            fc = self._parse_footer_cost(out)
            self.assertIsNotNone(fc)
            self.assertIsInstance(fc["phase4_duration_ms"], float)
            self.assertIsInstance(fc["touchpoints"], int)
            self.assertIsInstance(fc["replays"], int)


if __name__ == "__main__":
    unittest.main()
