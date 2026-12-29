"""Core compliance rules of the check-all module: rule-1 line-count,
rule-2 changelog-existence, rule-4 cross-ref-anchors, rule-6
manifest-parity, plus the naming and schema checks.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Logic, message strings, severities and rule ids copied verbatim
from the pre-split monolith; oversized bodies split into cohesive
helpers with identical control flow and ordering.
"""
import difflib
import os
import re

import docmeta
import gen_manifest
import tests_helpers

from .constants import (LINE_LIMIT, _MD_LINK_RE, _PATH_REF_RE,
                        _BACKTICK_REF_RE, _FENCE_RE, _KEBAB_RE)
from .corpus import _visible_lines
from .finding import _finding


def check_rule1_line_count(corpus: "_Corpus") -> list:
    """rule-1 line-count (high): content lines <= 200, documentation-rules §7.3."""
    findings = []
    for rel in corpus.docs:
        n = tests_helpers.content_line_count(corpus.texts[rel])
        if n > LINE_LIMIT:
            findings.append(_finding(
                "line-count", "high", rel,
                f"rule-1 line-count: {n} content lines exceed the {LINE_LIMIT}-line "
                f"limit (documentation-rules §7.3) — split or condense"))
    return findings


def check_rule2_changelog(corpus: "_Corpus") -> list:
    """rule-2 changelog-existence: delegated to docmeta.validate."""
    findings = []
    for rel, header in corpus.headers.items():
        for f in docmeta.validate(header, file=rel, root=corpus.root):
            if f["rule"] in ("changelog-path-missing", "changelog-path-location"):
                findings.append(f)
    return findings


def check_rule4_cross_refs(corpus: "_Corpus") -> list:
    """rule-4 cross-ref-anchors (see module docstring for resolver posture)."""
    findings = []
    for rel in corpus.docs:
        for idx, line in _visible_lines(corpus.lines[rel]):
            findings.extend(_refs_from_line(corpus, rel, idx, line))
    # dedupe identical (rule, severity, file, description) tuples
    seen, deduped = set(), []
    for f in findings:
        key = (f["rule"], f["severity"], f["file"], f["description"])
        if key not in seen:
            seen.add(key)
            deduped.append(f)
    return deduped


def _refs_from_line(corpus: "_Corpus", rel: str, idx: int, line: str) -> list:
    out = []
    out.extend(_markdown_link_refs(corpus, rel, idx, line))
    out.extend(_path_ref_findings(corpus, rel, idx, line))
    # (c) Cross-References sections: canonical identifiers `dir/file.md` or
    #     bare kebab ids that are not paths. References to existing
    #     implementation files (AGENTS.md §1.6: fallback/, .agents/, tools/)
    #     are legal and not flagged. References SITTING in implementation
    #     territory that do not resolve are capped to LOW `exempt-reference`
    #     (WIP Batch 2, consensus sess-document-state-check): the target is
    #     deliberately outside docs/ (frozen or workspace-local), so its
    #     unresolvability is permanent noise; real broken doc→doc links
    #     remain high.
    if _in_cross_references_section(corpus, rel, idx):
        out.extend(_backtick_ref_findings(corpus, rel, idx, line))
        out.extend(_bullet_id_findings(corpus, rel, idx, line))
    # (d) §Name references: full resolver cascade (see _Corpus.section_findings).
    out.extend(corpus.section_findings(rel, idx, line))
    return out


def _markdown_link_refs(corpus: "_Corpus", rel: str, idx: int, line: str) -> list:
    """(a) markdown links [text](target): unresolved path (medium) and
    missing anchor (medium); split helper for _refs_from_line."""
    out = []
    for m in _MD_LINK_RE.finditer(line):
        target = m.group(1)
        path_part, _, fragment = target.partition("#")
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", path_part):
            continue  # external scheme (http:, mailto:)
        if path_part:
            resolved = corpus.resolve_file(path_part, rel)
            if resolved is None:
                out.append(_finding(
                    "unresolved-reference", "medium", rel,
                    f"rule-4 cross-ref-anchors: link target {path_part!r} on line "
                    f"{idx + 1} does not resolve to a file under docs/en"))
                continue
            if fragment and fragment not in corpus.slugs(resolved):
                out.append(_finding(
                    "broken-anchor", "medium", rel,
                    f"rule-4 cross-ref-anchors: anchor {fragment!r} on line {idx + 1} "
                    f"not found among ATX-heading slugs of {resolved}"))
        else:
            if fragment and fragment not in corpus.slugs(rel):
                out.append(_finding(
                    "broken-anchor", "medium", rel,
                    f"rule-4 cross-ref-anchors: same-file anchor {fragment!r} on "
                    f"line {idx + 1} not found among ATX-heading slugs"))
    return out


def _path_ref_findings(corpus: "_Corpus", rel: str, idx: int, line: str) -> list:
    """(b) docs/<tree>/<path>.md mentions (inline code or plain path) —
    high if missing; split helper for _refs_from_line."""
    out = []
    for m in _PATH_REF_RE.finditer(line):
        token = m.group(1)
        if corpus.resolve_file(token, rel) is None:
            out.append(_finding(
                "missing-reference", "high", rel,
                f"rule-4 cross-ref-anchors: referenced file {token!r} on line "
                f"{idx + 1} does not exist under docs/en"))
    return out


def _backtick_ref_findings(corpus: "_Corpus", rel: str, idx: int, line: str) -> list:
    """(c) Cross-References backticked canonical identifiers: exempt LOW for
    implementation territory, missing-reference HIGH otherwise; split helper
    for _refs_from_line (exact original control flow preserved)."""
    out = []
    for m in _BACKTICK_REF_RE.finditer(line):
        token = m.group(1)
        if token.startswith("docs/en/") or "/" not in token:
            continue
        if not token.startswith(("docs/", "CHANGELOGS/", "tools/", "tests/")):
            if (corpus.resolve_file(token, rel) is None
                    and not corpus.exists_anywhere(token, rel)):
                if corpus.in_impl_territory(token):
                    out.append(_finding(
                        "exempt-reference", "low", rel,
                        f"rule-4 cross-ref-anchors: canonical identifier "
                        f"{token!r} on line {idx + 1} sits in implementation "
                        f"territory (AGENTS.md §1.6) and is exempt from "
                        f"docs/ resolution"))
                else:
                    out.append(_finding(
                        "missing-reference", "high", rel,
                        f"rule-4 cross-ref-anchors: canonical identifier "
                        f"{token!r} on line {idx + 1} does not resolve to a "
                        f"file under docs/en"))
    return out


def _bullet_id_findings(corpus: "_Corpus", rel: str, idx: int, line: str) -> list:
    """(c) Bullet-list cross-reference identifier check (restored per audit
    contract): bare kebab-id like `- `foo`` must be a known doc id — host
    manifest first; when --core-root is set, core frontmatter ids are
    accepted too; split helper for _refs_from_line."""
    stripped = line.strip()
    m = re.match(r"^\s*[-*]\s+`([\w][\w-]*)`\s*$", stripped)
    if not m:
        return []
    ident = m.group(1)
    known_ids = corpus.manifest_ids() | corpus.core_doc_ids()
    if ident in known_ids:
        return []
    return [_finding(
        "missing-reference", "high", rel,
        f"rule-4 cross-ref-anchors: cross-reference identifier "
        f"{ident!r} on line {idx + 1} is not a known document id")]


def _in_cross_references_section(corpus: "_Corpus", rel: str, idx: int) -> bool:
    """True when line idx sits under a heading containing 'cross-reference'."""
    for i in range(idx - 1, -1, -1):
        line = corpus.lines[rel][i]
        if _FENCE_RE.match(line):
            continue
        m = tests_helpers.ATX_RE.match(line)
        if m:
            return "cross-reference" in m.group(2).lower()
    return False


def check_rule6_manifest_parity(corpus: "_Corpus") -> list:
    """rule-6 manifest-parity: regenerate-and-diff + orphan detection."""
    findings = []
    entries, errors = gen_manifest.build_entries(corpus.root)
    if errors:
        findings.append(_finding(
            "parity-skipped", "medium", "docs-manifest.yaml",
            "rule-6 manifest-parity: skipped — corpus has parse errors "
            f"({len(errors)} file(s)); fix frontmatter findings first"))
    else:
        generated = gen_manifest.render(entries)
        disk_path = os.path.join(corpus.root, "docs-manifest.yaml")
        on_disk = ""
        if os.path.exists(disk_path):
            with open(disk_path, encoding="utf-8") as fh:  # OSError -> exit 2
                on_disk = fh.read()
        if generated != on_disk:
            diff_lines = list(difflib.unified_diff(
                on_disk.splitlines(), generated.splitlines(),
                fromfile="docs-manifest.yaml (on disk)",
                tofile="docs-manifest.yaml (generated)"))
            findings.append(_finding(
                "manifest-drift", "high", "docs-manifest.yaml",
                f"rule-6 manifest-parity: on-disk manifest differs from generated "
                f"output ({len(diff_lines)} diff lines) — run "
                f"`python3 tools/gen_manifest.py --write`"))
    findings.extend(_orphan_findings(corpus, entries))
    return findings


def _orphan_findings(corpus: "_Corpus", entries: list) -> list:
    """Orphan detection: docs/en .md files absent from generated entries and
    not covered by an allow_non_index_paths parent index
    (documentation-rules §2.1); split helper for check_rule6_manifest_parity."""
    findings = []
    listed = {e["path"] for e in entries}
    for rel in corpus.docs:
        if rel in listed:
            continue
        parent_index = os.path.dirname(rel) + "/index.md"
        parent = corpus.headers.get(parent_index)
        if parent is not None and parent.fields.get("allow_non_index_paths") is True:
            continue
        findings.append(_finding(
            "orphan", "high", rel,
            "rule-6 manifest-parity: file under docs/en is not present in the "
            "generated manifest and not covered by an allow_non_index_paths "
            "parent index"))
    return findings


def check_naming(corpus: "_Corpus") -> list:
    """naming/schema (documentation-rules §7.1): kebab-case folders, index.md convention."""
    findings = []
    bad_dirs = set()
    for rel in corpus.docs:
        segments = rel.split("/")
        for seg in segments[2:-1]:  # folders under docs/en
            if seg in bad_dirs:
                continue
            if not _KEBAB_RE.match(seg):
                bad_dirs.add(seg)
                findings.append(_finding(
                    "naming", "high", rel,
                    f"naming (documentation-rules §7.1): folder segment {seg!r} under docs/en "
                    f"is not kebab-case (^[a-z0-9]+(-[a-z0-9]+)*$)"))
    for rel in corpus.docs:
        parent_index = os.path.dirname(rel) + "/index.md"
        if rel.endswith("/index.md") or parent_index in set(corpus.docs):
            continue  # canonical index, or sibling index governs the folder
        parent = corpus.headers.get(parent_index)
        if parent is None or parent.fields.get("allow_non_index_paths") is not True:
            findings.append(_finding(
                "naming", "high", rel,
                "naming (documentation-rules §7.1): non-index document in a folder without an "
                "index.md carrying allow_non_index_paths: true"))
    return findings


def check_schema(corpus: "_Corpus") -> list:
    """naming/schema: frontmatter findings via docmeta.validate + parse errors.

    changelog-* findings are delegated to check_rule2_changelog and filtered
    here to avoid duplicates.
    """
    findings = []
    for rel, reason in sorted(corpus.parse_errors.items()):
        findings.append(_finding(
            "frontmatter", "high", rel,
            f"schema: header parse error (DocMetaError): {reason}"))
    for rel, header in corpus.headers.items():
        for f in docmeta.validate(header, file=rel, root=corpus.root):
            if f["rule"] in ("changelog-path-missing", "changelog-path-location"):
                continue  # rule-2 owns these
            findings.append(f)
    return findings