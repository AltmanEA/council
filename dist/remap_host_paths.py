#!/usr/bin/env python3
"""remap_host_paths.py — build-time host path remapping for the dist channel.

The source repo's AGENTS.md and the shipped Documentation Worker / Selector
skills describe the SOURCE-REPO layout: tools live under ``tools/``, framework
specs under ``docs/spec/<id>/``, skills under ``.agents/skills/``.  On a host
the whole framework is isolated under ``.council/`` (consensus
``sess-dist-isolated-install-2026-11-22``), so those paths do not resolve and
agents end up "missing" ``tools/`` and ``docs/spec/documentation-rules/``.

This script rewrites the staged copies (AGENTS.md.template and the shipped
skill SKILL.md files) so every FRAMEWORK path carries the ``.council/``
prefix and every audit/manifest command carries explicit dual-root flags.
HOST-OWNED paths deliberately stay at the host root and are NOT prefixed:
host ``docs/spec/<id>/`` documents (except the shipped framework IDs), root
``docs-manifest.yaml``, ``CHANGELOGS/``.

Spec+Guide model (consensus sess-dist-spec-guide-migration, C-1): the shipped
framework corpus lives under ``docs/spec/``; the RU guides under
``docs/guide/`` are NOT shipped (Option X), but the bifurcated prefix map
below keeps the ``docs/guide/`` branch present-and-empty so a later Option-Y
opt-in is additive, not a rewrite.

Document-home skill (VA1, 2026-12-31): the documentation SKILL.md now comes
from the council-docs tag (vendored tree, see build.sh stage_docs_home).  The
home copy carries home-specific wording (a Home adaptation note, AGENTS.md
§2/§3 references, ``Council `...` `` qualifiers); on a host the Council canon
sits under ``.council/docs/spec/`` and the AGENTS.md template keeps its
§1.6/§1.7 guards, so those forms are normalised back to host wording before
the generic path rewrites.

Usage: python3 remap_host_paths.py <file> [<file> ...] [--host-note AGENTS]

Idempotent: already-prefixed paths are not double-prefixed (negative
lookbehind on the framework-root tokens).
"""
import re
import sys

# Document-home skill host adaptation (VA1): strip the home-only adaptation
# note and reverse the home-specific section/qualifier wording.  Applied
# before the generic path rewrites.
DOC_HOME_SKILL_REWRITES = [
    (re.compile(r"\n\n\*\*Home adaptation note \(council-docs\)\.\*\*"
                r".*?\n\n---\n", re.S), "\n\n---\n"),
    (re.compile(r"Council `docs/spec/"), "`docs/spec/"),
    (re.compile(r"Council `fallback/"), "`fallback/"),
    (re.compile(r"Council `tests/"), "`tests/"),
    (re.compile(r"Council `AGENTS\.md` §2"), "`AGENTS.md` §2"),
    (re.compile(r"per `AGENTS\.md` §2 \(exemptions\)"),
     "per `AGENTS.md` §1.6 (Documentation Separation)"),
    (re.compile(r"- `AGENTS\.md` \(§2, §3\) — write rule and home boundaries"),
     "- `AGENTS.md` (§1.6, §1.7) — documentation/tooling separation guards"),
    (re.compile(r"`AGENTS\.md` §3"), "`AGENTS.md` §1.7"),
]

# Framework docs shipped into .council/ (build.sh copy_core list), keyed by
# tree prefix.  Only these ids get the prefix; host-authored docs/spec/<id>/
# stays at root.  The docs/guide/ branch is deliberately empty under Option X
# (no guides shipped); it is preserved so Option-Y opt-in adds ids here only.
FRAMEWORK_DOC_PATHS = {
    "docs/spec/": (
        "documentation-rules",
        "documenter-service",
        "protocol-core",
        "glossary",
        "operator-communication",
        "council-workspace",
        "project-boundaries",
        "archive",
    ),
    "docs/guide/": (),
}

# Command forms that need explicit flags because the tools' default --root
# is the parent of the script (= .council/ on a host), which would audit or
# rewrite the CORE corpus instead of the host corpus.
COMMAND_REWRITES = [
    (re.compile(r"python3 tools/check_docs\.py\b"),
     "python3 .council/tools/check_docs.py --root . --core-root .council"),
    (re.compile(r"python3 tools/check_protocol\.py\b"),
     "python3 .council/tools/check_protocol.py --root ."),
    (re.compile(r"python3 tools/gen_manifest\.py (?=--write|--check)"),
     "python3 .council/tools/gen_manifest.py --root . "),
    (re.compile(r"python3 tools/bump_version\.py\b"),
     "python3 .council/tools/bump_version.py --root ."),
    (re.compile(r"python3 tools/classify_bump\.py\b"),
     "python3 .council/tools/classify_bump.py --root ."),
]

# Generic framework-root tokens.  (?<![\w./-]) keeps already-prefixed
# occurrences (.council/tools/) untouched and avoids matching inside words.
GENERIC_REWRITES = [
    (re.compile(r"(?<![\w./-])/?\.agents/skills/"), ".council/skills/"),
    (re.compile(r"(?<![\w./-])tools/"), ".council/tools/"),
]
for _prefix, _ids in FRAMEWORK_DOC_PATHS.items():
    if _ids:
        GENERIC_REWRITES.append(
            (re.compile(r"(?<![\w./-])(%s(?:%s)\b)"
                        % (_prefix, "|".join(_ids))), r".council/\1"))
GENERIC_REWRITES += [
    (re.compile(r"(?<![\w./-])fallback/"), ".council/fallback/"),
]

HOST_NOTE = """
---

## Host layout note (dist install)

The Council framework is isolated under `.council/` (consensus
`sess-dist-isolated-install-2026-11-22`): every `tools/`, framework
`docs/spec/<framework-id>/`, `.agents/skills/` and `fallback/` path in this
file resolves under `.council/` (e.g. `.council/tools/check_protocol.py`,
`.council/docs/spec/documentation-rules/index.md`). Host-owned paths stay at
the host root: your own `docs/spec/<your-id>/` documents, the root
`docs-manifest.yaml`, and `CHANGELOGS/`. Because the tools' default `--root`
is the parent of their own location (`.council/`), always pass explicit roots
for host work:
`python3 .council/tools/check_docs.py --root . --core-root .council`
(plus `python3 .council/tools/check_protocol.py --root .`) and
`python3 .council/tools/gen_manifest.py --root . --write`.

Next steps: start with the framework glossary at
`.council/docs/spec/glossary/index.md` before using domain terms; Russian
guides follow post-upgrade (not yet shipped under Option X).
"""


def remap(text: str) -> str:
    for pat, repl in DOC_HOME_SKILL_REWRITES:
        text = pat.sub(repl, text)
    for pat, repl in COMMAND_REWRITES:
        text = pat.sub(repl, text)
    for pat, repl in GENERIC_REWRITES:
        text = pat.sub(repl, text)
    return text


def main(argv):
    files = [a for a in argv if not a.startswith("--")]
    host_note = "--host-note" in argv
    if not files:
        print("usage: remap_host_paths.py <file>... [--host-note]", file=sys.stderr)
        return 2
    for path in files:
        with open(path, encoding="utf-8") as f:
            original = f.read()
        updated = remap(original)
        if host_note and "Host layout note (dist install)" not in updated:
            updated = updated.rstrip("\n") + "\n" + HOST_NOTE
        if updated != original:
            with open(path, "w", encoding="utf-8") as f:
                f.write(updated)
            print(f"  [transform] host path remap: {path}")
        else:
            print(f"  [transform] host path remap: {path} (no changes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
