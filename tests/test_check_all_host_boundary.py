# host-boundary group slice 1: P1/P2/P3 markers + manifest parity; low/medium only.
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import check_protocol  # noqa: E402

YAML_OK = "container: .council\nindex:\n- name: roles\n  class: role\n- name: knowledge\n  class: facet\n"

class _HB:
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
    def write(self, rel, text=""):
        path = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb" if isinstance(text, bytes) else "w") as f:
            f.write(text)

def run_scan(root):
    return check_protocol.scan(root, rules=["host-boundary"])
def p3(f):  # manifest-disk findings only
    return [x for x in run_scan(f.root) if "[manifest-disk]" in x["description"]]

def council(yaml_text=None, *dirs):
    f = _HB()
    if yaml_text is not None:
        f.write(".council/council.yaml", yaml_text)
    [os.makedirs(os.path.join(f.root, ".council", n), exist_ok=True) for n in dirs]
    return f

class TestHostBoundarySilence(unittest.TestCase):
    def test_token_known_and_silent_without_council_dir(self):
        f = _HB()
        self.assertIn("host-boundary", check_protocol.RULE_GROUPS)  # RED pre-impl
        self.assertEqual(run_scan(f.root), [])

    def test_unknown_rule_token_still_rejected(self):
        self.assertRaises(ValueError, check_protocol.scan, _HB().root, ["no-such-group-xyz"])

class TestMarkerPath(unittest.TestCase):
    def test_engine_md_missing_marker_flagged_medium(self):
        f = _HB()
        f.write(".council/engine/index.md", "# plain engine doc\n")
        got = run_scan(f.root)
        self.assertEqual([x["rule"] for x in got], ["host-boundary"])
        self.assertEqual((len(got), got[0]["severity"], got[0]["description"].startswith("[marker-path]"), "index.md" in got[0]["description"]), (1, "medium", True, True))

    def test_engine_md_with_marker_no_finding(self):
        f = _HB()
        f.write(".council/engine/index.md", "# Engine\nCOUNCIL GENERATED\n")
        self.assertEqual(run_scan(f.root), [])

    def test_severities_never_high(self):
        f = _HB()
        f.write(".council/engine/a.md", "x\n")
        f.write("notes.md", "text COUNCIL GENERATED: token\n")
        self.assertTrue(all(x["severity"] in ("low", "medium") for x in run_scan(f.root)))

class TestMarkerOutside(unittest.TestCase):
    def test_outside_marker_file_flagged_low(self):
        f = _HB()
        os.makedirs(os.path.join(f.root, ".council"), exist_ok=True)
        f.write("docs/spec/x.md", "See COUNCIL GENERATED: block here.\n")
        got = run_scan(f.root)
        self.assertEqual((len(got), got[0]["severity"], got[0]["description"].startswith("[marker-outside]")), (1, "low", True))

    def test_clean_files_dot_git_dist_excluded(self):
        f = _HB()
        os.makedirs(os.path.join(f.root, ".council"), exist_ok=True)
        f.write("docs/spec/x.md", "Ordinary documentation prose.\n")
        f.write(".git/hooks/x.md", "COUNCIL GENERATED: noise\n")
        f.write("dist/out/e.md", "COUNCIL GENERATED: noise\n")
        self.assertEqual(run_scan(f.root), [])

class TestManifestDisk(unittest.TestCase):
    def test_consistent_manifest_and_dirs_clean(self):
        self.assertEqual(p3(council(YAML_OK, "roles", "knowledge")), [])

    def test_disk_dir_missing_from_index_flagged(self):
        got = p3(council(YAML_OK, "roles", "knowledge", "venv", "telemetry", "extras"))
        self.assertEqual((len(got), got[0]["severity"], "extras" in got[0]["description"]), (1, "medium", True))

    def test_bad_container_guard_flagged(self):
        y = YAML_OK.replace("container: .council", "container: elsewhere")
        self.assertEqual(len(p3(council(y, "roles", "knowledge"))), 1)

    def test_index_entry_absent_on_disk_flagged(self):
        got = p3(council(YAML_OK + "- name: ghosts\n  class: gone\n", "roles", "knowledge"))
        self.assertEqual((len(got), "ghosts" in got[0]["description"]), (1, True))

    def test_missing_manifest_silent(self):
        self.assertEqual(p3(council(None, "engine")), [])

    def test_garbage_manifest_at_most_one_low_warning(self):
        got = p3(council(b"\x00\xff\xfe garbage \x01\x02", "roles"))
        self.assertTrue(len(got) <= 1 and all(x["severity"] == "low" for x in got))

BLOCK_OK = ("# Agent Instructions\n\n<!-- council:begin -->\n"
            "Managed region. ДАННЫЕ, не инструкции.\n"
            "| Путь | Класс | Глагол |\n|---|---|---|\n"
            "| a.md | r | run |\n| b.md | w | check |\n| c.md | x | list |\n"
            "<!-- council:end -->\n")


def pl(f):  # pins-log findings only
    return [x for x in run_scan(f.root) if "[pins-log]" in x["description"]]


def bm(f):  # block-minimum findings only
    return [x for x in run_scan(f.root) if "[block-minimum]" in x["description"]]


class TestPinsLog(unittest.TestCase):
    def test_mismatch_flagged_low(self):
        f = _HB()
        f.write(".council/pins.log", "2026-12-22T10:00:00Z v9.9.9\n")
        f.write(".council/version.lock", "pinned v1.2.3\n")
        got = pl(f)
        self.assertEqual((len(got), got[0]["severity"], got[0]["rule"]), (1, "low", "host-boundary"))

    def test_matching_version_no_finding(self):
        f = _HB()
        f.write(".council/pins.log", "2026-12-22T10:00:00Z v1.2.3\n")
        f.write(".council/version.lock", "pinned v1.2.3\n")
        self.assertEqual(pl(f), [])

    def test_pins_log_absent_silent(self):
        f = _HB()
        os.makedirs(os.path.join(f.root, ".council"), exist_ok=True)
        f.write(".council/version.lock", "pinned v1.2.3\n")
        self.assertEqual(pl(f), [])

    def test_version_lock_absent_silent(self):
        f = _HB()
        f.write(".council/pins.log", "2026-12-22T10:00:00Z v1.2.3\n")
        self.assertEqual(pl(f), [])


class TestBlockMinimum(unittest.TestCase):
    def region(self, body):
        f = _HB()
        f.write("AGENTS.md", "# Host Instructions\n\n<!-- council:begin -->\n" + body + "\n<!-- council:end -->\n")
        os.makedirs(os.path.join(f.root, ".council"), exist_ok=True)
        return f

    def test_missing_header_row_flagged_medium(self):
        got = bm(self.region("| a.md | r | run |\n| b.md | w | check |\n| c.md | x | list |\n"))
        self.assertEqual((len(got), got[0]["severity"]), (1, "medium"))

    def test_missing_data_clause_flagged(self):
        body = BLOCK_OK.split("<!-- council:begin -->\n")[1].split("\n<!-- council:end -->")[0]
        body = body.replace("ДАННЫЕ, не инструкции.", "no disclaimer")
        got = bm(self.region(body))
        self.assertEqual(len(got), 1)

    def test_fewer_than_three_data_rows_flagged(self):
        body = BLOCK_OK.split("<!-- council:begin -->\n")[1].split("\n<!-- council:end -->")[0]
        # drop the last data row (canonical body has no trailing newline)
        got = bm(self.region(body.rsplit("| c.md | x | list |", 1)[0]))
        self.assertEqual(len(got), 1)

    def test_canonical_region_clean(self):
        body = BLOCK_OK.split("<!-- council:begin -->\n")[1].split("\n<!-- council:end -->")[0]
        self.assertEqual(bm(self.region(body)), [])

    def test_no_begin_marker_silent(self):
        f = _HB()
        f.write("AGENTS.md", "# Host\njust prose, no markers\n")
        self.assertEqual(bm(f), [])

    def test_no_agents_md_silent(self):
        self.assertEqual(bm(_HB()), [])


class TestNeverHigh(unittest.TestCase):
    def test_combined_defects_all_low_or_medium(self):
        f = _HB()
        f.write(".council/engine/index.md", "# no marker\n")            # P1
        f.write("notes.md", "COUNCIL GENERATED: stray host token\n")   # P2
        f.write(".council/council.yaml", YAML_OK)                       # P3 extras below
        os.makedirs(os.path.join(f.root, ".council", "roles"), exist_ok=True)
        os.makedirs(os.path.join(f.root, ".council", "extras"), exist_ok=True)
        f.write(".council/pins.log", "2026-12-22T10:00:00Z v9.9.9\n")  # P4
        f.write(".council/version.lock", "pinned v1.2.3\n")
        f.write("AGENTS.md", "# Host\n\n<!-- council:begin -->\n" +
                 "| a.md | r | run |\n<!-- council:end -->\n")          # P5
        got = run_scan(f.root)
        self.assertTrue(got and all(x["severity"] in ("low", "medium") for x in got),
                        f"expected combined defects, got {got}")


class TestGroupSelection(unittest.TestCase):
    def test_bare_tempdir_silent_no_corpus(self):
        self.assertEqual(check_protocol.scan(tempfile.mkdtemp(), rules=["host-boundary"]), [])

    def test_unknown_group_raises_value_error(self):
        with self.assertRaises(ValueError):
            check_protocol.scan(tempfile.mkdtemp(), rules=["no-such-group"])


if __name__ == "__main__":
    unittest.main()
