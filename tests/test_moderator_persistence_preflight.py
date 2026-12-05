"""Contract tests for ``moderator.persistence.preflight`` — filesystem check.

Groups:
  (a) TestPreflightWhitelistAccept — ext4, xfs, btrfs, zfs pass.
  (b) TestPreflightRejectNonWhitelist — nfs, cifs, fuse*, overlay fail ok=False.
  (c) TestRemoteFlagDetection — NFS → remote_flag=True; local block device → False.
  (d) TestEREMOTE_EXDEV_Flag — simulate errno EREMOTE/EXDEV -> remote_flag=True in detail.
  (e) TestPreflightErrorOnFailure — SessionStore must raise PreflightError when ok=False.

Note: implementations do not exist yet → these tests fail on import.
That is correct Baseline behaviour (anti-reversed-TDD).
"""
import unittest
import os
import tempfile


# ---------------------------------------------------------------------------
# Helpers for mocking /proc/mounts parsing
# ---------------------------------------------------------------------------

def _make_proc_mounts(entries):
    """Build a fake /proc/mounts string from list of (mountpoint, fstype, device) tuples."""
    lines = []
    for mp, fstype, dev in entries:
        lines.append(f"{dev} {mp} {fstype} rw,nosuid,nodev,relatime 0 0")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# (a) TestPreflightWhitelistAccept
# ---------------------------------------------------------------------------

class TestPreflightWhitelistAccept(unittest.TestCase):
    """Local filesystems (ext4, xfs, btrfs, zfs) are accepted."""

    def test_ext4_accepted(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "ext4", "/dev/sda1")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertTrue(result.ok)
            self.assertEqual(result.fstype, "ext4")
            self.assertFalse(result.remote_flag)

    def test_xfs_accepted(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "xfs", "/dev/sdb1")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertTrue(result.ok)

    def test_btrfs_accepted(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "btrfs", "/dev/sdc1")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertTrue(result.ok)

    def test_zfs_accepted(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "zfs", "tank/data")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertTrue(result.ok)

    def test_local_device_no_remote_flag(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "ext4", "/dev/sda1")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertFalse(result.remote_flag)


# ---------------------------------------------------------------------------
# (b) TestPreflightRejectNonWhitelist
# ---------------------------------------------------------------------------

class TestPreflightRejectNonWhitelist(unittest.TestCase):
    """Non-whitelisted fstypes are rejected (ok=False)."""

    def test_nfs_rejected(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "nfs", "server:/export")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertFalse(result.ok)
            self.assertTrue(result.remote_flag)

    def test_nfs4_rejected(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "nfs4", "server:/export")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertFalse(result.ok)

    def test_cifs_rejected(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "cifs", "//server/share")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertFalse(result.ok)

    def test_fuse_rejected(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "fuse.gcsfuse", "gcs")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertFalse(result.ok)
            self.assertTrue(result.remote_flag)

    def test_overlay_rejected(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "overlay", "overlay")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertFalse(result.ok)
            self.assertTrue(result.remote_flag)

    def test_unknown_fstype_rejected(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "exfat", "/dev/sdd1")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertFalse(result.ok)


# ---------------------------------------------------------------------------
# (c) TestRemoteFlagDetection
# ---------------------------------------------------------------------------

class TestRemoteFlagDetection(unittest.TestCase):
    """remote_flag=True for remote/nfs/fuse/overlay mounts."""

    def test_nfs_sets_remote_flag_true(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "nfs", "server:/data")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertTrue(result.remote_flag)

    def test_fuse_sets_remote_flag_true(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "fuse.fhdfs", "fhdfs")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertTrue(result.remote_flag)


# ---------------------------------------------------------------------------
# (d) TestEREMOTE_EXDEV_Flag
# ---------------------------------------------------------------------------

class TestEREMOTE_EXDEV_Flag(unittest.TestCase):
    """When statfs returns EREMOTE or EXDEV, remote_flag=True and noted in detail."""

    def test_emote_enough_flag_in_detail(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "ext4", "/dev/sda1")])
            result = check_local_filesystem(
                td,
                proc_mounts_source=mounts,
                simulated_errno=75,  # EREMOTE
            )
            self.assertTrue(result.remote_flag)
            self.assertIn("EREMOTE", result.detail)

    def test_exdev_enough_flag_in_detail(self):
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "ext4", "/dev/sda1")])
            result = check_local_filesystem(
                td,
                proc_mounts_source=mounts,
                simulated_errno=18,  # EXDEV
            )
            self.assertTrue(result.remote_flag)
            self.assertIn("EXDEV", result.detail)


# ---------------------------------------------------------------------------
# (e) TestPreflightErrorOnFailure
# ---------------------------------------------------------------------------

class TestPreflightErrorOnFailure(unittest.TestCase):
    """SessionStore.create_session raises PreflightError on non-local fs."""

    def test_preflight_error_raises_on_reject(self):
        from moderator.persistence.session import SessionStore  # noqa: E402
        import moderator.persistence.session as _sessmod
        from moderator.persistence.preflight import PreFlight as _PF

        # Self-contained: force a NON-LOCAL fs verdict so create_session must raise
        # PreflightError, independent of host fs and of the session/events module-level stub.
        _orig = _sessmod._check_local
        _sessmod._check_local = lambda path, **_kw: _PF(
            ok=False, fstype="nfs", remote_flag=True, detail="Remote fs type: nfs")
        try:
            with tempfile.TemporaryDirectory() as root:
                sid = "sess-preflight-fail"
                store = SessionStore(root, sid, clock=lambda: "2026-12-04T00:00:00Z")
                with self.assertRaises(Exception) as ctx:
                    store.create_session({
                        "mode": "moderator",
                        "scenario_id": "sc-x",
                        "task_ref": "task.md",
                        "excluded_core_roles": [],
                        "no_consensus_budget": 3,
                        "phase_state": "active",
                        "active_roles": ["architect"],
                        "pending_operator_action": None,
                        "configuration_source": "auto_generated",
                        "role_agent_config": {},
                        "artifacts": {},
                    })
                self.assertIn("preflight", str(ctx.exception).lower())
        finally:
            _sessmod._check_local = _orig


# ---------------------------------------------------------------------------
# (f) TestConditionalFSTypes — new keyword argument durability_probe=
#     Conditional fstypes (v9fs, 9p, virtiofs) admitted only when
#     a passing durability probe is provided; rejected otherwise.
# ---------------------------------------------------------------------------


class TestConditionalFSTypes(unittest.TestCase):
    """New keyword argument ``durability_probe=`` — conditional fstype handling."""

    def test_v9fs_with_probe_true(self):
        """v9fs mounted path admitted when durability_probe=True."""
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "v9fs", "/dev/virtio")])
            result = check_local_filesystem(
                td, proc_mounts_source=mounts, durability_probe=True)
            self.assertTrue(result.ok)

    def test_9p_with_probe_true(self):
        """9p type admitted with probe True."""
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "9p", "virtiofs-srv")])
            result = check_local_filesystem(
                td, proc_mounts_source=mounts, durability_probe=True)
            self.assertTrue(result.ok)

    def test_virtiofs_with_callable_probe(self):
        """Callable probe receiving (path) returns truthy .ok -> admitted."""
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        class _FakeProbeResult:
            ok = True

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "virtiofs", "virtiofs-root")])
            result = check_local_filesystem(
                td, proc_mounts_source=mounts,
                durability_probe=lambda p: _FakeProbeResult())
            self.assertTrue(result.ok)

    def test_v9fs_with_probe_false(self):
        """v9fs rejected when durability_probe=False."""
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "v9fs", "/dev/virtio")])
            result = check_local_filesystem(
                td, proc_mounts_source=mounts, durability_probe=False)
            self.assertFalse(result.ok)

    def test_v9fs_with_none_unprobed_detail(self):
        """durability_probe=None -> reject, detail mentions unprobed + fstype."""
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "v9fs", "/dev/virtio")])
            result = check_local_filesystem(
                td, proc_mounts_source=mounts, durability_probe=None)
            self.assertFalse(result.ok)
            self.assertIn("unprobed", result.detail.lower())
            self.assertIn("v9fs", result.detail)

    def test_remote_flag_still_rejects_conditional(self):
        """remote_flag=True means no probe needed — still rejected regardless of probe."""
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "nfs", "server:/export")])
            result = check_local_filesystem(
                td, proc_mounts_source=mounts, durability_probe=True)
            self.assertFalse(result.ok)

    def test_ext4_unchanged_by_durability_probe(self):
        """ext4 always accepted regardless of durability_probe value."""
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "ext4", "/dev/sda1")])
            r_probe = check_local_filesystem(
                td, proc_mounts_source=mounts, durability_probe=True)
            r_no_probe = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertTrue(r_probe.ok)
            self.assertTrue(r_no_probe.ok)

    def test_backwards_compat_no_kwarg(self):
        """Existing callers that omit durability_probe get original behaviour."""
        from moderator.persistence.preflight import check_local_filesystem  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            mounts = _make_proc_mounts([(td, "ext4", "/dev/sda1")])
            result = check_local_filesystem(td, proc_mounts_source=mounts)
            self.assertTrue(result.ok)


if __name__ == "__main__":
    unittest.main()
