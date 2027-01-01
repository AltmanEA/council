"""Structure/cap/marker/assembly tests for host-rules dist artifacts (cycle A)."""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

try:
    from tests.support import BASH, require_bash
except ImportError:
    from support import BASH, require_bash


def setUpModule():
    require_bash()

REPO = Path(__file__).resolve().parents[1]
UNIVERSAL = REPO / "dist" / "host-rules" / "universal.md"
DOCASSIST = REPO / "dist" / "host-rules" / "hosts" / "docassist.md"
HEADERS = ["## For all", "## Code Author", "## Test Author", "## Reviewer"]
UNIV_N = {"## For all": 37, "## Code Author": 28, "## Test Author": 9, "## Reviewer": 8}
DOC_N = {"## For all": 46, "## Code Author": 37, "## Test Author": 16, "## Reviewer": 15}
CAP = 50  # max body lines per section (blanks count, header line excluded)
MARKER = ("<!-- Council-seeded host coding rules: host-owned after install; "
          "Council never overwrites this file. -->")

def sections(text):
    """Split on the four allowed headers -> {header: body_lines} (blanks kept,
    headers excluded). Raises on any other ``## `` header."""
    result, current = {}, None
    for line in text.splitlines():
        if line in HEADERS:
            current, result[current] = line, []
        elif line.startswith("## "):
            raise AssertionError(f"unexpected '## ' header: {line!r}")
        elif current is not None:
            result[current].append(line)
    return result

def read(path):
    if not path.is_file():
        raise AssertionError(f"content artifact missing (red baseline): {path}")
    return path.read_text(encoding="utf-8")

def headers_of(path):
    return [l for l in read(path).splitlines() if l.startswith("## ")]

class TestUniversal(unittest.TestCase):
    """universal.md: closed structure, budget 37/28/9/8, cap 50, English."""

    def test_file_exists(self):
        self.assertTrue(UNIVERSAL.is_file(), f"missing artifact: {UNIVERSAL}")

    def test_section_order_and_count(self):
        self.assertEqual(headers_of(UNIVERSAL), HEADERS,
                         f"exactly the four headers in order, got: {headers_of(UNIVERSAL)}")

    def test_exact_section_line_counts(self):
        got = {h: len(b) for h, b in sections(read(UNIVERSAL)).items()}
        self.assertEqual(got, UNIV_N, f"counts must be {UNIV_N}, got: {got}")

    def test_section_cap(self):
        for h, body in sections(read(UNIVERSAL)).items():
            self.assertLessEqual(len(body), CAP, f"{h}: {len(body)} > cap {CAP}")

    def test_english_only_no_cyrillic(self):
        cyr = [i for i, l in enumerate(read(UNIVERSAL).splitlines(), 1) if re.search(r"[Ѐ-ӿ]", l)]
        self.assertEqual(cyr, [], f"must be ASCII-English; Cyrillic: {cyr}")


class TestDocassistMarker(unittest.TestCase):
    """docassist.md: fixed marker at top, no version/date provenance noise."""

    def test_marker_is_first_line(self):
        lines = read(DOCASSIST).splitlines()
        self.assertTrue(lines, "docassist.md must not be empty")
        self.assertEqual(lines[0], MARKER, f"line 1 must be exactly: {MARKER}; "
                                           f"got: {lines[0]}")
        self.assertEqual(lines[1], "", "line 2 must be blank after the marker")

    def test_exactly_one_comment_marker_line(self):
        opens = [i for i, l in enumerate(read(DOCASSIST).splitlines(), 1) if l.startswith("<!--")]
        self.assertEqual(opens, [1], f"exactly one '<!--' line (line 1), got: {opens}")

    def test_no_version_or_date_tokens(self):
        bad = re.findall(r"v\d|20\d\d-\d\d", read(DOCASSIST))
        self.assertEqual(bad, [], f"no version/date tokens allowed, found: {bad}")


class TestDocassistAssembly(unittest.TestCase):
    """Assembled host file: universal verbatim inside the same four sections."""

    def test_same_four_headers_in_order(self):
        self.assertEqual(headers_of(DOCASSIST), HEADERS,
                         f"exactly the four headers in order, got: {headers_of(DOCASSIST)}")

    def test_assembled_section_counts(self):
        got = {h: len(b) for h, b in sections(read(DOCASSIST)).items()}
        self.assertEqual(got, DOC_N, f"counts must be {DOC_N}, got: {got}")

    def test_every_universal_line_present_verbatim(self):
        doc = read(DOCASSIST).splitlines()
        missing = [l for l in read(UNIVERSAL).splitlines()
                   if l.strip() and not l.startswith("## ") and l not in doc]
        self.assertEqual(missing, [], f"non-header universal lines missing verbatim: {missing}")


EXEMPT = "Exceptions are a legitimate language-specific implementation"
# Operator resolution 2026-12-24 (this cycle): D5's dictionary targets named
# language idioms («греп по ИМЕНАМ языковых идиом пуст» — sess-imp6-host-coding-additions
# D5 п.2), so the six words match only in their capitalized idiom form; lowercase
# conjunctions in the accepted C1 text (e.g. "either idempotent") are not idioms.
ERROR_WORDS = re.compile(r"\b(Result|Either|Panic|Throws|Raises|Exception)\b")
NEUTRALITY = ["sessions/", "fallback/", ".council", "tools/", "docassist",
              "Python", "unittest", "pytest", "Council"]
SKILL_DIR = REPO / ".agents" / "skills" / "implementation"
FORBIDDEN_SKILL = ["HOST-CODING-RULES", "## For all", "docassist"]


class TestUniversalNeutrality(unittest.TestCase):
    """universal.md: host-neutral vocabulary + single canonical error-word exemption."""

    def test_no_council_domain_words(self):
        lines = read(UNIVERSAL).splitlines()
        hits = {w: [i for i, l in enumerate(lines, 1) if w.lower() in l.lower()]
                for w in NEUTRALITY}
        hits = {w: v for w, v in hits.items() if v}
        self.assertEqual(hits, {}, f"council-domain words must not appear (line nos): {hits}")

    def test_error_dictionary_single_exemption(self):
        lines = read(UNIVERSAL).splitlines()
        # logical units: a "- " bullet plus its wrapped continuation lines, so the
        # canonical exemption phrase survives mid-sentence line wrapping in the file
        units = []
        for l in lines:
            if l.startswith("- ") or not units:
                units.append(l)
            else:
                units[-1] += " " + l.strip()
        bad = [(i, l) for i, l in enumerate(units, 1)
               if ERROR_WORDS.search(l) and EXEMPT not in " ".join(l.split())]
        self.assertEqual(bad, [],
                         f"error-dictionary hits outside the exemption unit: {bad}")
        self.assertTrue(any(EXEMPT in " ".join(l.split()) for l in units),
                        f"canonical exemption must exist: {EXEMPT!r}")


class TestDocassistNoCouncilPaths(unittest.TestCase):
    """docassist.md must carry no council-domain paths."""

    def test_no_council_paths(self):
        text = read(DOCASSIST).lower()
        found = [w for w in [".council", "sessions/", "fallback/"] if w in text]
        self.assertEqual(found, [], f"council paths must not appear: {found}")


class TestSkillDirPurity(unittest.TestCase):
    """Skill directory stays host-neutral: regression guard (may pass pre-implementation)."""

    def _files(self):
        yield SKILL_DIR / "SKILL.md"
        yield from sorted((SKILL_DIR / "roles").glob("*.md"))
        yield from sorted(p for p in (SKILL_DIR / "helpers").rglob("*") if p.is_file())

    def test_no_host_rule_references(self):
        hits = {}
        for p in self._files():
            text = p.read_text(encoding="utf-8")
            for w in FORBIDDEN_SKILL:
                if w in text:
                    hits[f"{p.relative_to(REPO)}: {w}"] = True
        self.assertEqual(hits, {}, f"skill files must be host-neutral; found: {list(hits)}")


class TestInstallerSeeding(unittest.TestCase):
    """TA-3: install seeds host-rules/hosts/<PROJECT>.md -> HOST-CODING-RULES.md at
    host root (copy-once) + a `host_rules:` pointer in council.local.yaml.
    Drives the real dist/install.sh against a minimal archive stub."""

    HOST_RULE = "HOST-CODING-RULES.md"
    POINTER = "host_rules: HOST-CODING-RULES.md"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.arch = self.tmp / "dist"
        for rel in ("core/tools/check_protocol.py", "core/update.sh", "version.txt",
                    "core/docs/spec/documentation-rules/index.md",
                    "templates/AGENTS.md"):
            p = self.arch / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# stub\n", encoding="utf-8")
        sec = self.arch / "components/install.d/10-council.sh"
        sec.parent.mkdir(parents=True)
        shutil.copy2(REPO / "dist/components/install.d/10-council.sh", sec)
        shutil.copy2(REPO / "dist/install.sh", self.arch / "install.sh")
        self.host = self.tmp / "host"

    def _install(self, project="foo"):
        return subprocess.run(
            [BASH, "install.sh", "--target", str(self.host), "--mode", "init",
             "--project-name", project, "--skip-deps-check"],
            cwd=self.arch, capture_output=True, text=True)

    def _add_host_template(self, name="foo"):
        p = self.arch / "host-rules" / "hosts" / f"{name}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(MARKER + "\n\n- rule body\n", encoding="utf-8")

    def _pointer_lines(self):
        p = self.host / "council.local.yaml"
        if not p.is_file():
            return []
        return [l for l in p.read_text(encoding="utf-8").splitlines()
                if l.startswith("host_rules:")]

    def test_seed_creates_root_file_and_pointer(self):
        self._add_host_template()
        r = self._install()
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        root = self.host / self.HOST_RULE
        self.assertTrue(root.is_file(), f"no seed at host root:\n{r.stdout[-1500:]}")
        self.assertEqual(root.read_text(encoding="utf-8").splitlines()[0], MARKER)
        self.assertFalse((self.host / ".council" / self.HOST_RULE).exists(),
                         "seed must NOT live under .council/")
        self.assertEqual(self._pointer_lines(), [self.POINTER])

    def test_seed_skips_existing_host_file(self):
        self._add_host_template()
        self.host.mkdir(parents=True)
        keep = b"HOST BYTES - never overwritten\n"
        (self.host / self.HOST_RULE).write_bytes(keep)
        r = self._install()
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual((self.host / self.HOST_RULE).read_bytes(), keep,
                         "install must not touch a pre-existing host file")
        self.assertEqual(self._pointer_lines(), [self.POINTER])

    def test_no_seed_without_host_template(self):
        r = self._install("unknownproj")
        self.assertEqual(r.returncode, 0, f"install must succeed: {r.stderr[-2000:]}")
        self.assertFalse((self.host / self.HOST_RULE).exists(),
                         "no seed when hosts/<PROJECT_NAME>.md is absent")

    def test_pointer_append_preserves_bytes(self):
        self._add_host_template()
        for orig in ("project: foo\nlevel: 2\n", "project: foo\nlevel: 2"):
            with self.subTest(trailing_nl=orig.endswith("\n")):
                self.host.mkdir(parents=True, exist_ok=True)
                cfg = self.host / "council.local.yaml"
                cfg.write_text(orig, encoding="utf-8")
                r = self._install()
                self.assertEqual(r.returncode, 0, r.stderr[-2000:])
                got = cfg.read_text(encoding="utf-8")
                self.assertTrue(got.startswith(orig), f"bytes not preserved: {got!r}")
                self.assertEqual(self._pointer_lines(), [self.POINTER])

    def test_pointer_idempotent(self):
        self._add_host_template()
        root = self.host / self.HOST_RULE
        r = self._install()
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertTrue(root.is_file(), "seed missing after first install")
        seeded = root.read_bytes()
        r = self._install()
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual(root.read_bytes(), seeded, "re-install must not touch host file")
        self.assertEqual(self._pointer_lines(), [self.POINTER])


if __name__ == "__main__":
    unittest.main()