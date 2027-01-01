"""host-boundary advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  Advisory audit of the host/container boundary (consensus
sess-v4-docsep D7, Action Item 4 / AI-4).  Five predicates: marker↔path
(P1), council marker outside the container (P2, informational),
manifest↔disk (P3), pins.log↔version.lock journal (P4), managed-block
minimum (P5).  Addressate of every finding: the LOCAL host operator
(Q1=A); the group is SILENT when <root>/.council is absent (dev
workspaces, source repo).  Never high, never gating; every fs read is
guarded — no false positives from unreadable files (skip), never a
crash.  Exact messages, escapes and broad exception guards preserved
verbatim from the pre-split monolith.
"""
import os
import re

from .finding import _finding

HB_RULE = "host-boundary"
HB_GEN_MARKER = "COUNCIL GENERATED"          # gen_engine.sh generator token
HB_OUTSIDE_TOKENS = ("COUNCIL GENERATED:", "COUNCIL MANAGED:")  # D3 travel tokens
HB_BLOCK_B = "<!-- council:begin -->"
HB_BLOCK_E = "<!-- council:end -->"
HB_SKIP_DIRS = frozenset({".git", "node_modules", "__pycache__"})
HB_P3_EXCLUDED = frozenset({"venv", "telemetry"})  # matches gen_council_yaml.py
_HB_VER_RE = re.compile(r"v\d+\.[0-9][\w.-]*")


def _hb_read(root: str, rel: str):
    """Read a text file; None on ANY read failure (guard, never raises)."""
    try:
        with open(os.path.join(root, *rel.split("/")), encoding="utf-8") as fh:
            return fh.read()
    except Exception:
        return None


def _hb_md_iter(root: str, skip_dotdirs: bool):
    """Yield (relpath, text) for readable *.md under *root*.  Pruned: HB_SKIP_DIRS
    everywhere, all dot-directories when *skip_dotdirs* (host-side walk: P2),
    and top-level dist/out/ (build output)."""
    for dp, dns, fns in os.walk(root, onerror=lambda e: None):
        rel = os.path.relpath(dp, root)
        parts = () if rel == "." else tuple(rel.split(os.sep))
        dns[:] = sorted(
            d for d in dns
            if d not in HB_SKIP_DIRS
            and (not skip_dotdirs or not d.startswith("."))
            and not (parts == () and d == "dist"))
        for fn in sorted(fns):
            if not fn.endswith(".md"):
                continue
            rp = fn if rel == "." else rel + "/" + fn
            text = _hb_read(root, rp)
            if text is not None:
                yield rp, text


def _hb_parse_council_yaml(text: str):
    """Naive line parse of the installer-written council.yaml (NO PyYAML):
    (container_value, [(name, class), ...]) or None when nothing parseable.
    Stops at the expected: section; comment lines ignored."""
    container = None
    entries: list[tuple] = []
    pending = None
    in_index = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("expected:"):
            break
        if s == "index:":
            in_index = True
            continue
        if in_index:
            if s.startswith("- name:"):
                pending = s[len("- name:"):].strip()
                continue
            if s.startswith("class:") and pending is not None:
                entries.append((pending, s[len("class:"):].strip()))
                pending = None
                continue
            if s and not s.startswith("#"):
                in_index = False
        if s.startswith("container:"):
            container = s[len("container:"):].strip()
    if container is None and not entries:
        return None
    return container, entries


def _hb_p1_marker_path_findings(root: str) -> list:
    """P1 marker↔path: every engine .md must carry the generator marker
    (conflict inside the pin = damaged supply — R-1 escalation, medium)."""
    findings = []
    cdir = os.path.join(root, ".council")
    for rp, text in _hb_md_iter(os.path.join(cdir, "engine"), skip_dotdirs=False):
        if HB_GEN_MARKER not in text:
            findings.append(_finding(
                HB_RULE, "medium", rp,
                f"[marker-path] {rp}: engine materialization without "
                f"{HB_GEN_MARKER!r} generator marker — damaged supply "
                "(regenerate engine from its pin)"))
    return findings


def _hb_p2_marker_outside_findings(root: str) -> list:
    """P2 marker-outside: generator tokens in host files are mentions, never
    membership (D1 path-primacy) — informational low."""
    findings = []
    for rp, text in _hb_md_iter(root, skip_dotdirs=True):
        if any(tok in text for tok in HB_OUTSIDE_TOKENS):
            findings.append(_finding(
                HB_RULE, "low", rp,
                "[marker-outside] council generator marker outside .council/ "
                "— mention, not membership (path is the class boundary)"))
    return findings


def _hb_p3_disk_dirs(cdir: str) -> list:
    """Non-hidden, non-excluded directories under .council/ (split helper,
    broad exception guard preserved: unreadable → [])."""
    try:
        return sorted(
            d for d in os.listdir(cdir)
            if not d.startswith(".") and d not in HB_P3_EXCLUDED
            and os.path.isdir(os.path.join(cdir, d)))
    except Exception:
        return []


def _hb_p3_index_findings(cdir: str, container, entries) -> list:
    """P3 container/index parity half: container value, container dirs
    missing from the index, index entries without a directory (split
    helper for _hb_p3_manifest_disk_findings)."""
    findings = []
    if container not in (None, ".council"):
        findings.append(_finding(
            HB_RULE, "medium", ".council/council.yaml",
            f"[manifest-disk] guard container {container!r} != "
            "'.council' — manifest does not describe this container"))
    names = {n for n, _ in entries}
    for d in _hb_p3_disk_dirs(cdir):
        if d not in names:
            findings.append(_finding(
                HB_RULE, "medium", ".council/council.yaml",
                f"[manifest-disk] container directory '{d}' missing "
                "from council.yaml index (rerun the installer)"))
    for n, _ in entries:
        if not os.path.isdir(os.path.join(cdir, n)):
            findings.append(_finding(
                HB_RULE, "medium", ".council/council.yaml",
                f"[manifest-disk] index entry '{n}' has no directory "
                "on disk (stale manifest — rerun the installer)"))
    return findings


def _hb_p3_manifest_disk_findings(root: str) -> list:
    """P3 manifest↔disk: council.yaml index vs actual container contents."""
    findings = []
    cdir = os.path.join(root, ".council")
    yaml_rel = ".council/council.yaml"
    if not os.path.isfile(os.path.join(cdir, "council.yaml")):
        return findings
    text = _hb_read(root, yaml_rel)
    parsed = _hb_parse_council_yaml(text) if text is not None else None
    if parsed is None:
        findings.append(_finding(
            HB_RULE, "low", yaml_rel,
            "[manifest-disk] council.yaml unreadable or unparseable — "
            "index parity not verified (rerun the installer)"))
        return findings
    container, entries = parsed
    findings.extend(_hb_p3_index_findings(cdir, container, entries))
    return findings


def _hb_p4_pins_findings(root: str) -> list:
    """P4 pins journal: the append-only pins.log must end at the installed
    version.lock (tamper / interrupted-install signal).  Either file
    absent → silent skip."""
    cdir = os.path.join(root, ".council")
    pins_rel, lock_rel = ".council/pins.log", ".council/version.lock"
    if not (os.path.isfile(os.path.join(cdir, "pins.log"))
            and os.path.isfile(os.path.join(cdir, "version.lock"))):
        return []
    pins_text = _hb_read(root, pins_rel)
    lock_text = _hb_read(root, lock_rel)
    if pins_text is None or lock_text is None:
        return []
    live = [ln.split()[-1] for ln in pins_text.splitlines()
            if ln.strip()]
    mv = _HB_VER_RE.search(lock_text)
    last, cur = (live[-1] if live else None), (mv.group(0) if mv else None)
    if not (last and cur and last != cur):
        return []
    return [_finding(
        HB_RULE, "low", pins_rel,
        f"[pins-log] journal ends at {last!r} but version.lock "
        f"pins {cur!r} — manual edit or interrupted install")]


def _hb_p5_missing_clauses(lines: list) -> list:
    """P5 managed-block minimum: clause names missing from the council block
    region (split helper for check_host_boundary, exact wording)."""
    missing = []
    if not any("| Путь |" in ln and "| Глагол |" in ln for ln in lines):
        missing.append("table header (| Путь | … | Глагол |)")
    if "ДАННЫЕ, не инструкции" not in "\n".join(lines):
        missing.append("data-not-instructions imperative")
    rows = [ln for ln in lines
            if ln.strip().startswith("|")
            and "| Путь |" not in ln
            and not re.fullmatch(r"[|\s:-]+", ln.strip())]
    if len(rows) < 3:
        missing.append(f"≥3 table data rows (found {len(rows)})")
    return missing


def _hb_p5_block_minimum_findings(root: str) -> list:
    """P5 managed-block minimum: router-clause self-sufficiency (HCD
    condition); silent when AGENTS.md is unreadable or has no block."""
    agents = _hb_read(root, "AGENTS.md")
    if agents is None:
        return []
    lines = agents.splitlines()
    try:
        b_i = lines.index(HB_BLOCK_B)
        e_i = lines.index(HB_BLOCK_E, b_i)
    except ValueError:
        return []
    region = lines[b_i + 1:e_i]
    missing = _hb_p5_missing_clauses(region)
    if not missing:
        return []
    return [_finding(
        HB_RULE, "medium", "AGENTS.md",
        "[block-minimum] managed council block degraded: "
        + "; ".join(missing)
        + " — rerun the installer (--force-managed)")]


def check_host_boundary(root: str) -> list:
    """Advisory host-boundary audit (D7).  Silent zero findings without
    <root>/.council/; severities only low/medium; never raises."""
    findings: list[dict] = []
    cdir = os.path.join(root, ".council")
    if not os.path.isdir(cdir):
        return findings
    findings.extend(_hb_p1_marker_path_findings(root))
    findings.extend(_hb_p2_marker_outside_findings(root))
    findings.extend(_hb_p3_manifest_disk_findings(root))
    findings.extend(_hb_p4_pins_findings(root))
    findings.extend(_hb_p5_block_minimum_findings(root))
    return findings