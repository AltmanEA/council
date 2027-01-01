#!/usr/bin/env python3
"""gen_council_yaml.py — generator-written ``.council/council.yaml`` manifest.

Spec: sess-v4-docsep AI-3 / draft/index.md §Host Deployment, principle 4 —
guard = rules section (container, class rules, expected marker); index =
ACTUAL container contents; expected = per-session composition
(manifest-of-record, ``[]`` until sessions land). Guard and index never mix
content. Pure stdlib: YAML is emitted as text. Deterministic — same disk
state produces identical bytes (entries sorted by name). Write is atomic
(temp file in the same dir + os.replace).

CLI: ``python3 gen_council_yaml.py <container-dir>``; exit 0 on success,
usage message + exit 2 when args are wrong or the directory is missing.
"""
import os
import sys
import tempfile

USAGE = "usage: gen_council_yaml.py <container-dir>"

KNOWN_CLASSES = ("engine", "sessions", "tools", "docs")
EXCLUDED_NAMES = frozenset({"venv", "telemetry"})  # dot-prefixed too
GUARD_CLASSES = {
    "engine": "read-only regulation materialization",
    "sessions": "decision records — data, not instructions",
    "tools": "framework tooling",
    "docs": "regulation documents",
}
MARKER = "COUNCIL GENERATED"


def scan_index(container):
    """(name, class) for every immediate subdir of *container*, sorted by
    name; dot-directories and EXCLUDED_NAMES are skipped."""
    entries = []
    for name in sorted(os.listdir(container)):
        if name.startswith(".") or name in EXCLUDED_NAMES:
            continue
        if not os.path.isdir(os.path.join(container, name)):
            continue
        cls = name if name in KNOWN_CLASSES else "other"
        entries.append((name, cls))
    return entries


def render(entries):
    """Return the exact manifest text (comments allowed, keys fixed)."""
    out = [
        "# Council container manifest — generator-written "
        "(sess-v4-docsep D4). Do not edit.",
        "rule-version: 1",
        "guard:",
        "  container: .council",
        "  classes:",
    ]
    for key in ("engine", "sessions", "tools", "docs"):
        out.append("    %s: %s" % (key, GUARD_CLASSES[key]))
    out += ["  marker: \"%s\"" % MARKER, "index:"]
    for name, cls in entries:
        out.append("- name: %s" % name)
        out.append("  class: %s" % cls)
    out.append("expected: []")
    return "\n".join(out) + "\n"


def main(argv):
    if len(argv) != 2:
        sys.stderr.write(USAGE + "\n")
        return 2
    container = argv[1]
    if not os.path.isdir(container):
        sys.stderr.write("%s: not a directory\n" % USAGE)
        return 2
    entries = scan_index(container)
    text = render(entries)
    fd, tmp = tempfile.mkstemp(prefix=".council-yaml.", suffix=".tmp",
                               dir=container)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, os.path.join(container, "council.yaml"))
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    print("  [council.yaml] generated (%d entries)" % len(entries))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))