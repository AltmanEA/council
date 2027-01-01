"""Corpus heading/§-reference major rule behind the ``classify-bump`` facade
(exact pre-split logic; the check_docs._Corpus resolver is reused as-is, never
forked)."""
from __future__ import annotations

import check_docs
import tests_helpers


def _heading_and_bold_texts_of(text: str) -> list:
    """ATX headings + bold pseudo-headings for an in-memory text, built with
    the same primitives check_docs._Corpus.heading_and_bold_texts uses (its
    resolver logic is reused as-is; only the source is in-memory here)."""
    lines = text.splitlines()
    texts = tests_helpers.heading_texts(lines)
    in_fence = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for bm in check_docs._BOLD_LEAD_RE.finditer(line):
            label = bm.group(1).strip()
            if label:
                texts.append(label)
    return texts


def _heading_key(corpus: check_docs._Corpus, heading: str) -> str:
    """Normalization key identical to the corpus heading index key form
    (check_docs._Corpus._ensure_corpus_indexes): joined _hit_tokens."""
    return " ".join(corpus._hit_tokens(heading.strip().strip("*_`")))


def _external_section_refs(corpus: check_docs._Corpus, target_rel: str,
                           heading_texts: list) -> list:
    """External §-references resolving to ``target_rel``: tuples
    (source_rel, line_number, section_name).

    Reuses the check_docs._Corpus resolver as-is: visible lines from
    check_docs._visible_lines, name extraction via Corpus._section_name, hit
    testing via Corpus._name_hit against the target's heading/bold texts.
    Only lines from OTHER docs/en files (rel != target_rel) are considered.
    """
    refs = []
    for rel in corpus.docs:
        if rel == target_rel:
            continue
        for idx, line in check_docs._visible_lines(corpus.lines[rel]):
            if "§" not in line:
                continue
            for m in check_docs._SECTION_REF_RE.finditer(line):
                name = corpus._section_name(line[m.end():])
                if name is None:
                    continue
                if corpus._name_hit(name, heading_texts):
                    refs.append((rel, idx + 1, name))
    return refs


def _major_heading_removal(corpus, target_rel: str, disk_text: str,
                           candidate_text: str) -> list:
    """Major rule a: a disk heading/bold pseudo-heading removed (or renamed
    away) in the candidate that carries an external §-reference from another
    corpus document. Returns the removed headings that are referenced."""
    disk_headings = corpus.heading_and_bold_texts(target_rel)
    refs = _external_section_refs(corpus, target_rel, disk_headings)
    if not refs:
        return []
    cand_keys = {_heading_key(corpus, h) for h in _heading_and_bold_texts_of(candidate_text)}
    hit = []
    for h in disk_headings:
        if _heading_key(corpus, h) in cand_keys:
            continue
        if any(corpus._name_hit(name, [h]) for _, _, name in refs):
            hit.append(h)
    return hit