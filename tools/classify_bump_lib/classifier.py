"""The pure classifier behind the ``classify-bump`` facade (exact pre-split
behaviour, exception messages, check order and result dicts; the long
classify walk is split into cohesive helpers)."""
from __future__ import annotations

import difflib
import os

import check_docs
import docmeta
import gen_manifest
from docmeta import DocMetaError

from classify_bump_lib.corpus_rules import _major_heading_removal
from classify_bump_lib.diff_rules import _classify_verdict, _escalation_block
from classify_bump_lib.errors import ClassifyError
from classify_bump_lib.frontmatter_rules import _frontmatter_major_rules
from classify_bump_lib.textio import _read_text


def _resolve_entry(root: str, doc_id: str) -> dict:
    """Manifest entry for ``doc_id``, resolved ONLY via the manifest facade
    ``build_entries`` (no blind filesystem scan); ClassifyError on manifest
    build errors or an unknown id."""
    entries, errors = gen_manifest.build_entries(root)
    if errors:
        raise ClassifyError("manifest build errors: " + "; ".join(str(e) for e in errors))
    entry = next((e for e in entries if e["id"] == doc_id), None)
    if entry is None:
        raise ClassifyError(f"unknown document id: {doc_id!r} (not in manifest entries)")
    return entry


def _result(doc_id: str, verdict: str, ambiguous: bool, escalated: bool,
            rules: list, warnings: list) -> dict:
    """Result dict {id, verdict, ambiguous, escalated, rules_triggered,
    warnings, escalation: None} (kind is added only for skipped-guide)."""
    return {"id": doc_id, "verdict": verdict, "ambiguous": ambiguous,
            "escalated": escalated, "rules_triggered": rules,
            "warnings": warnings, "escalation": None}


def _read_disk_doc(root: str, entry: dict) -> str:
    """Disk text of the entry's manifest path (newline-preserving);
    ClassifyError on a read error."""
    doc_rel = entry["path"]
    doc_abs = os.path.join(root, *doc_rel.split("/"))
    try:
        return _read_text(doc_abs)
    except OSError as exc:
        raise ClassifyError(f"cannot read manifest path {doc_rel!r}: {exc}") from exc


def _identical_verdict(doc_id: str, opcodes: list):
    """Early ``none`` verdict when the diff has no nonzero opcode."""
    if all(op[0] == "equal" for op in opcodes):
        return _result(doc_id, "none", False, False, [], [])
    return None


def _major_rules(corpus, doc_rel: str, disk_text: str, candidate_text: str) -> list:
    """Major rules in contract order: external §-referenced heading removed,
    required key removed, ``Abstraction`` changed."""
    rules = []
    major_headings = _major_heading_removal(corpus, doc_rel, disk_text, candidate_text)
    if major_headings:
        rules.append("external-heading-removed")
    rules.extend(_frontmatter_major_rules(disk_text, candidate_text))
    return major_headings, rules


def _sub_verdict(rules: list, major_headings: list, opcodes: list,
                 disk_text: str, candidate_text: str, doc_rel: str):
    """(verdict, rules_triggered, ambiguous, warnings): major when any major
    rule fired; otherwise the diff sub-verdict after a defensive candidate
    frontmatter parse check."""
    if not rules:
        # Candidate frontmatter must still be a valid parse (defensive check;
        # removed required keys are already covered by major above).
        try:
            docmeta.parse_header(candidate_text, filename=doc_rel)
        except DocMetaError as exc:
            raise ClassifyError(f"{exc.filename}: {exc.reason}") from exc
        verdict, sub_rules, ambiguous, warnings = _classify_verdict(
            opcodes, disk_text, candidate_text)
        return verdict, sub_rules, ambiguous, warnings
    warnings = [
        "removed section heading(s) referenced externally: "
        + ", ".join(repr(h) for h in major_headings)
    ] if major_headings else []
    return "major", rules, False, warnings


def _load_corpus(root: str):
    """check_docs._Corpus for ``root`` (resolver reused as-is); parked quirk:
    ``except OSError`` precedes the (shadowed) ``except FileNotFoundError``."""
    try:
        return check_docs._Corpus(root)
    except OSError as exc:
        raise ClassifyError(f"corpus read error under {root!r}: {exc}") from exc
    except FileNotFoundError as exc:  # pragma: no cover - shadowed by OSError
        raise ClassifyError(str(exc)) from exc


def classify(root: str, doc_id: str, candidate_text: str) -> dict:
    """Classify the disk->candidate diff for ``doc_id``; pure, no writes.

    For guide-type documents (type=guide in the manifest) returns an early
    skip verdict (``skipped-guide``, kind None, escalated=False).

    Returns the result dict {id, verdict, kind, ambiguous, escalated,
    rules_triggered, warnings, escalation}. Raises ClassifyError (mapped to
    exit 2 by main) on unknown id, corpus errors, or an unparsable candidate
    (the identical case is detected before candidate frontmatter validation).
    """
    entry = _resolve_entry(root, doc_id)

    # AC4: guide-type documents are skipped — not subject to bump classification.
    if entry.get("type") == "guide":
        skip = _result(doc_id, "skipped-guide", False, False, [], [])
        skip["kind"] = None
        return skip

    disk_text = _read_disk_doc(root, entry)
    opcodes = difflib.SequenceMatcher(
        None, disk_text.splitlines(keepends=True),
        candidate_text.splitlines(keepends=True)).get_opcodes()
    identical = _identical_verdict(doc_id, opcodes)
    if identical is not None:
        return identical
    # Structural sanity BEFORE classification: without an H1 the metadata
    # geometry is undefined, so positional frontmatter rules are unreliable.
    if not any(ln.startswith("# ") for ln in candidate_text.splitlines(keepends=True)):
        raise ClassifyError(f"{entry['path']}: candidate has no H1 heading (`# ` title line)")

    corpus = _load_corpus(root)
    major_headings, rules = _major_rules(corpus, entry["path"], disk_text, candidate_text)
    verdict, rules, ambiguous, warnings = _sub_verdict(
        rules, major_headings, opcodes, disk_text, candidate_text, entry["path"])

    escalated = verdict != "none" and (ambiguous or verdict == "major")
    escalation = _escalation_block(ambiguous) if escalated else None
    result = _result(doc_id, verdict, ambiguous, escalated, rules, warnings)
    result["escalation"] = escalation
    return result