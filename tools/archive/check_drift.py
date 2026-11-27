#!/usr/bin/env python3
"""check_drift.py — Deterministic EN↔RU structural comparison tool.

Usage:
    python3 tools/check_drift.py <en_path> <ru_path> [--json]
    python3 tools/check_drift.py --files docs/en/scenario/index.md docs/ru/scenario/index-RU.md
    python3 tools/check_drift.py --phase4 <en_path> <ru_path> --report <run_report.json>
        --glossary <glossary.md|none> [--json]

Exit codes (per check_all contract):
    0  no findings (or vacuous gate)
    1  findings present
    2  usage error (stderr line prefixed `ERROR:`, check_all.py convention)
       or internal error (fail loud)
"""
from __future__ import annotations

import json
import os
import re
import sys

DETERMINISTIC_RULES = {
    "heading-count": ("high", "headings count mismatch"),
    "heading-depth": ("high", "heading depth at position mismatch"),
    "table-row-count": ("high", "table row count mismatch"),
    "table-blocks": ("high", "table block count mismatch"),
    "code-fence-count": ("high", "code fence count mismatch"),
    "code-fence-pos": ("high", "code fence position mismatch"),
    "list-marker": ("high", "list marker missing in RU"),
    "inline-code-count": ("high", "inline code span count mismatch"),
    "inline-code-set": ("high", "inline code set mismatch"),
    "hr-count": ("high", "hr count mismatch"),
    "hr-pos": ("high", "hr position mismatch"),
    "metadata-fingerprint": ("high", "metadata line mismatch"),
    "en-leakage": ("medium", "Cyrillic absence in RU body text"),
    "glossary-format": ("medium", "glossary entry violates contract grammar"),
}

# T-1: Latin content in RU body lines that is NOT untranslated English.
# Identifier tails (tracing-ID line continuations such as 'OQ-6).') and short
# all-caps markers ('OQ', 'EN', 'RU', 'AI', 'TBD') are references/markers, not
# prose.  Real leakage words are alphabetic runs of >=3 letters remaining after
# identifier-shaped spans are removed ('TODO', 'Section', 'Overview').
_IDENTIFIER_SPAN_RE = re.compile(
    r'\b(?:[A-Za-z]{1,10}-\d+[.)\]]*'              # ID tails: OQ-6).  ADR-014  F-3)
    r'|[A-Za-z]+\.\d+[\w.]*'                        # versions: v0.1.0
    r'|[A-Za-z][\w-]*\.(?:md|py|sh|json|ya?ml|txt|html?)\b'  # file.ext (check_drift.py)
    r'|\b[A-Z]{1,2}\b'                             # short all-caps markers: OQ EN RU
    r')'
)


def _latin_is_prose(s):
    """True if the line's Latin content looks like untranslated English prose.

    Identifier-shaped spans (ID-numbered references, file names, 1-2 letter
    all-caps markers) are stripped first; a run of >=3 letters that survives is
    treated as leakage prose (TODO, Section, Overview).
    """
    stripped = _IDENTIFIER_SPAN_RE.sub(' ', s)
    return bool(re.search(r'[A-Za-z]{3,}', stripped))

# Glossary entry lines may be bare (``**Term** (рус.)``) or markdown list
# items (``- **Term** (рус.)``); an optional list marker (+/*/-) is accepted.
# Host glossaries commonly use bulleted lists; the old '^\\*\\*' anchor
# parsed 0 terms from them, making gate 4 vacuous-by-error.  Same contract
# as the engine's load_glossary (vendor/techdoc-translator, list-format fix).
GLOSSARY_ENTRY_RE = re.compile(r'^(?:[-*+]\s+)?\*\*([^*]+)\*\*\s*\(([^)]+)\)')


def parse_glossary_terms(glossary_path):
    """Parse ``**term** (рус. эквивалент)`` entries from a glossary file.

    Entries may be bare lines or markdown list items ('- ', '* ', '+ ').
    Returns dict {term: ru_equivalent}.  Caller validates file existence.
    """
    terms = {}
    with open(glossary_path, "r", encoding="utf-8") as f:
        for line in f:
            m = GLOSSARY_ENTRY_RE.match(line.strip())
            if m:
                terms[m.group(1).strip()] = m.group(2).strip()
    return terms


def _add(finding_list, rule, file, description):
    finding_list.append({
        "rule": rule,
        "severity": DETERMINISTIC_RULES.get(rule, ("high", ""))[0],
        "file": file,
        "description": description,
    })


def _read_lines(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.readlines()


def _strip_nl(line):
    r"""Strip trailing newline(s) but keep the line for comparison."""
    return line.rstrip("\n").rstrip("\r")


def _is_body_line(line):
    s = _strip_nl(line).strip()
    return bool(s) and not _is_structural(line)


def _is_structural(line):
    s = _strip_nl(line).strip()
    if not s: return True
    if s.startswith("#"): return True
    if re.match(r'^-{3,}\s*$', s): return True
    if re.match(r'^\|', s) and '-' in s: return True
    if s.startswith('```') or s.startswith('~~~'): return True
    if s.startswith('|') and set(s.lstrip()) <= set('|-: '): return True
    return False


def _is_structural_strict(line):
    """Strict phase4 parity: only blank/heading/hr/fence/TABLE-SEP are structural.
    Table body rows with prose or hyphens in text are NOT structural."""
    s = _strip_nl(line).strip()
    if not s: return True
    if s.startswith("#"): return True
    if re.match(r'^-{3,}\s*$', s): return True
    if s.startswith('```') or s.startswith('~~~'): return True
    if s.startswith('|') and set(s.lstrip()) <= set('|-: '): return True
    return False


def _is_meta_line(line, known_keys):
    s = _strip_nl(line).strip()
    for key in known_keys:
        if s.startswith(key):
            return True
    return False


def _check_heading_count(en_lines, ru_lines, findings, en_file, ru_file):
    """Rule 1: heading counts and depth hierarchy at matching positions."""
    def get_headings(lines):
        headings = []
        in_fence = False
        for line in lines:
            s = _strip_nl(line).strip()
            if s.startswith("```") or s.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            m = re.match(r'^(#{1,6})\s+', _strip_nl(line))
            if m:
                headings.append((len(m.group(1)), _strip_nl(line)))
        return headings

    en_h = get_headings(en_lines)
    ru_h = get_headings(ru_lines)

    if len(en_h) != len(ru_h):
        _add(findings, "heading-count", ru_file,
             f"headings count: EN={len(en_h)}, RU={len(ru_h)}")
        return

    for i, ((depth_e, _), (depth_r, _)) in enumerate(zip(en_h, ru_h)):
        if depth_e != depth_r:
            _add(findings, "heading-depth", ru_file,
                 f"heading depth at position {i}: EN=#{depth_e}, RU=#{depth_r}")


def _check_table_rows(en_lines, ru_lines, findings, ru_file):
    """Rule 2: table row counts and table block counts."""
    def count_table_lines(lines):
        rows = []
        blocks = []
        in_table = False
        block_start = 0
        for i, line in enumerate(lines):
            s = _strip_nl(line).strip()
            if s.startswith("```") or s.startswith("~~~"):
                if in_table:
                    blocks.append((block_start, i))
                    in_table = False
                continue
            if s.startswith('|') and i + 1 < len(lines):
                next_s = _strip_nl(lines[i + 1]).strip()
                if re.match(r'^\|[\s:-]+$', next_s) or s.count('|') >= 2:
                    if not in_table:
                        block_start = i
                        in_table = True
                    rows.append(i)
                    continue
            if in_table and not s.startswith('|'):
                blocks.append((block_start, i - 1))
                in_table = False

        if in_table:
            blocks.append((block_start, len(lines) - 1))

        return len(rows), len(blocks)

    en_rows, en_blocks = count_table_lines(en_lines)
    ru_rows, ru_blocks = count_table_lines(ru_lines)

    if en_rows != ru_rows:
        _add(findings, "table-row-count", ru_file,
             f"table rows: EN={en_rows}, RU={ru_rows}")
    if en_blocks != ru_blocks:
        _add(findings, "table-blocks", ru_file,
             f"table blocks: EN={en_blocks}, RU={ru_blocks}")


def _check_code_fences(lines, label, findings, ru_file):
    """Rule 3: code fence count and positions."""
    positions = []
    in_fence = False
    for i, line in enumerate(lines):
        s = _strip_nl(line).strip()
        if s.startswith("```") or s.startswith("~~~"):
            if not in_fence:
                positions.append(i)
            in_fence = not in_fence

    return positions


def _check_list_markers(en_lines, ru_lines, findings, ru_file):
    """Rule 4: list markers on same lines."""
    list_re = re.compile(r'^(\s*)([-*+]|\d+\.)\s')

    for i, (en_line, ru_line) in enumerate(zip(en_lines, ru_lines)):
        en_match = list_re.match(en_line)
        ru_match = list_re.match(ru_line)

        if en_match and not ru_match:
            _add(findings, "list-marker", ru_file,
                 f"line {i+1}: EN has list marker, RU does not")


def _check_inline_code(en_lines, ru_lines, findings, ru_file):
    """Rule 5: inline-code span count and identity.
    Extracted per-line, only OUTSIDE code fences (fences are structural
    and must not contribute pseudo-spans from joined text)."""
    inline_re = re.compile(r'`([^`]+)`')

    def collect(lines):
        spans = []
        in_fence = False
        for line in lines:
            s = _strip_nl(line)
            if s.lstrip().startswith('```') or s.lstrip().startswith('~~~'):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            spans.extend(inline_re.findall(s))
        return spans

    en_spans = collect(en_lines)
    ru_spans = collect(ru_lines)
    en_set, ru_set = set(en_spans), set(ru_spans)

    if len(en_spans) != len(ru_spans):
        _add(findings, "inline-code-count", ru_file,
             f"inline code spans: EN={len(en_spans)}, RU={len(ru_spans)}")

    diff_missing = en_set - ru_set
    diff_extra = ru_set - en_set
    if diff_missing or diff_extra:
        parts = []
        if diff_missing:
            parts.append(f"missing EN: {', '.join(sorted(diff_missing)[:5])}")
        if diff_extra:
            parts.append(f"extra RU: {', '.join(sorted(diff_extra)[:5])}")
        _add(findings, "inline-code-set", ru_file,
             f"inline code set mismatch: {'; '.join(parts)}")


def _check_hr(en_lines, ru_lines, findings, ru_file):
    """Rule 6: horizontal rule count and positions."""
    def get_hr_positions(lines):
        positions = []
        in_fence = False
        for i, line in enumerate(lines):
            s = _strip_nl(line).strip()
            if s.startswith("```") or s.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if re.match(r'^-{3,}\s*$', s):
                positions.append(i)
        return positions

    en_pos = get_hr_positions(en_lines)
    ru_pos = get_hr_positions(ru_lines)

    if len(en_pos) != len(ru_pos):
        _add(findings, "hr-count", ru_file,
             f"hr count: EN={len(en_pos)}, RU={len(ru_pos)}")
        return

    for i, (ep, rp) in enumerate(zip(en_pos, ru_pos)):
        if ep != rp:
            _add(findings, "hr-pos", ru_file,
                 f"hr position at {i}: EN line {ep+1}, RU line {rp+1}")


def _check_metadata(en_lines, ru_lines, known_keys, findings, ru_file):
    """Rule 7: metadata fingerprint (EN metadata lines must be identical in RU)."""
    extra_meta_keys = ("has_translation:",)  # translation-specific additions

    all_keys = known_keys + extra_meta_keys

    en_meta_lines = []
    for line in en_lines:
        s = _strip_nl(line).strip()
        if _is_meta_line(line, all_keys):
            en_meta_lines.append(s)

    for meta_line in en_meta_lines:
        found = False
        for line in ru_lines:
            if _strip_nl(line).strip() == meta_line:
                found = True
                break
        if not found:
            _add(findings, "metadata-fingerprint", ru_file,
                 f"metadata missing in RU: {meta_line[:80]}")


def _check_en_leakage(ru_lines, known_keys, findings, ru_file):
    """Rule 8: EN-leakage — body lines in RU with no Cyrillic characters.
    Lines inside code fences are structural content and are exempt."""
    has_cyrillic = re.compile(r'[\u0400-\u04FF\u0500-\u052F]')
    in_fence = False

    for i, line in enumerate(ru_lines):
        s = _strip_nl(line).strip()
        if s.startswith('```') or s.startswith('~~~'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not s:
            continue
        if _is_structural(line):
            continue
        if _is_meta_line(line, known_keys):
            continue
        if not has_cyrillic.search(s):
            # Check: line might contain only inline-code, URL, numbers
            # If it has any Latin text that isn't inline-code/URL/number → finding
            has_text = bool(re.search(r'[A-Za-z]{2,}', s)) and _latin_is_prose(s)
            has_inline_code = '`' in s
            has_url = bool(re.search(r'https?://', s))
            if has_text and not has_inline_code and not has_url:
                _add(findings, "en-leakage", ru_file,
                     f"line {i+1} has no Cyrillic: {s[:80]}")


def _collect_body_lines(lines, known_keys):
    """Return body line indices (0-based) for lines that are body content.

    Body = non-blank, non-structural, non-metadata, outside code fences.
    """
    in_fence = False
    body_indices = []
    for i, line in enumerate(lines):
        s = _strip_nl(line).strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not s:
            continue
        if _is_structural(line):
            continue
        if _is_meta_line(line, known_keys):
            continue
        body_indices.append(i)
    return body_indices


def _check_phase4_fail(report_path, ru_file):
    """Gate: phase4-fail — report JSON fail field must be 0."""
    if not os.path.isfile(report_path):
        print(f"ERROR: report file not found: {report_path}", file=sys.stderr)
        return 2, None
    try:
        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)
    except (json.JSONDecodeError, OSError):
        print(f"ERROR: could not parse report: {report_path}", file=sys.stderr)
        return 2, None

    if not isinstance(report, dict) or "fail" not in report:
        print("ERROR: report missing 'fail' field", file=sys.stderr)
        return 2, None

    fail = report["fail"]
    if not isinstance(fail, int) or isinstance(fail, bool):
        print("ERROR: report 'fail' field must be integer", file=sys.stderr)
        return 2, None

    findings = []
    if fail > 0:
        _add(findings, "phase4-fail", ru_file,
             f"fail={fail} (expected 0)")
    return 0, findings


def _check_phase4_parity(en_lines, ru_lines, ru_file):
    """Gate: phase4-parity — 1:1 line parity between EN and RU."""
    findings = []
    if len(en_lines) != len(ru_lines):
        _add(findings, "phase4-parity", ru_file,
             f"line count: EN={len(en_lines)}, RU={len(ru_lines)}")
        # STOP: no positional checks when lengths differ
        return None, findings  # None = stop flag

    # Equal lengths: check structural divergence (strict)
    structural_mismatches = []
    for i, (en_line, ru_line) in enumerate(zip(en_lines, ru_lines)):
        en_struct = _is_structural_strict(en_line)
        ru_struct = _is_structural_strict(ru_line)
        if en_struct != ru_struct:
            structural_mismatches.append(i + 1)  # 1-based

    if structural_mismatches:
        lines_str = ", ".join(str(n) for n in structural_mismatches[:5])
        _add(findings, "phase4-parity", ru_file,
             f"structural divergence at lines: {lines_str}")

    return 0, findings  # 0 = continue


def _check_phase4_identity(en_lines, ru_lines, known_keys, ru_file):
    """Gate: phase4-identity — all body lines identical → EN copy detection."""
    findings = []

    en_body = _collect_body_lines(en_lines, known_keys)
    ru_body = _collect_body_lines(ru_lines, known_keys)

    if not en_body:
        return findings  # zero body → no finding

    if len(en_body) != len(ru_body):
        return findings  # different count → can't compare positionally

    # Compare body lines positionally
    en_body_texts = [en_lines[i].strip() for i in en_body]
    ru_body_texts = [ru_lines[i].strip() for i in ru_body]

    all_identical = all(e == r for e, r in zip(en_body_texts, ru_body_texts))
    any_differ = any(e != r for e, r in zip(en_body_texts, ru_body_texts))

    if all_identical and not any_differ:
        _add(findings, "phase4-identity", ru_file,
             "candidate is an EN copy")
    # Partial identity → NO finding

    return findings


def _ru_equiv_stems(ru_equiv):
    """Stems to require in the RU body for a glossary entry's equivalent.

    Only the translation segment is checked: a '; ...' tail is a gloss
    (category / link-name / note such as '; human', '; AI agent',
    '; связь «опора»'), not a word the translation must contain.  Tokens
    are reduced to their letters (guillemets, parentheses, punctuation
    stripped) before stemming, so an attached '«' does not poison the stem.
    """
    translation = ru_equiv.split(';')[0]
    stems = []
    for tok in re.findall(r'\w+', translation, re.UNICODE):
        stem = tok.lower()[:min(4, max(1, len(tok) - 1))]
        stems.append(stem)
    return stems


def _check_phase4_glossary(en_lines, ru_lines, known_keys,
                           glossary_path, ru_file):
    """Gate: phase4-glossary — EN-body terms must have RU equivalents (stem-prefix).

    NOTE: The caller must validate that glossary_path exists and is readable.
    This function assumes a valid file is passed.
    """
    findings = []

    terms = parse_glossary_terms(glossary_path)

    en_body_idx = _collect_body_lines(en_lines, known_keys)
    ru_body_idx = _collect_body_lines(ru_lines, known_keys)
    _ic = lambda s: re.sub(r'`[^`]+`', '', s)  # strip inline code
    en_body_text = " ".join(_ic(en_lines[i].strip()) for i in en_body_idx).lower()
    ru_body_text = " ".join(_ic(ru_lines[i].strip()) for i in ru_body_idx).lower()

    missing = []
    for term, ru_equiv in terms.items():
        word_re = re.compile(r'(?:^|\s)' + re.escape(term) + r'(?:$|\s|[^\w-])', re.IGNORECASE)
        if not word_re.search(en_body_text):
            continue
        all_match = True
        for stem in _ru_equiv_stems(ru_equiv):
            if not re.search(r'\b' + re.escape(stem), ru_body_text):
                all_match = False
                break
        if not all_match:
            missing.append(term)

    if missing:
        _add(findings, "phase4-glossary", ru_file,
             f"glossary terms untranslated: {', '.join(missing[:5])}")
    return findings


# ── Glossary format validation (documentation-rules §4.1) ─────────────────
# Contract grammar (translation-project contract.md §Glossary Input Format):
#   **English term** (Russian equivalent) — description
# The parenthesized group is the Russian equivalent ONLY: the engine's
# enforce_glossary substitutes its full contents verbatim into RU output, so
# ';'-annotations, '—' glosses, '/' synonyms or «guillemets» INSIDE the
# parentheses leak raw into translations.  Entries without a parenthesized
# equivalent parse ru=None and are silently skipped by the engine.

_ANNOTATION_HINT_RE = re.compile(r'[;—/]')
_GLOSS_PAREN_RE = re.compile(
    r'^(?:[-*+]\s+)?\*\*([^*]+)\*\*\s*(?:(\([^)]*\))|([^\s(][^\n]*))?')


def validate_glossary(glossary_path):
    """Deterministic glossary format check. Returns (findings, provenance).

    findings: list of finding dicts (rule=glossary-format), malformed entries.
    provenance: dict with path/terms/malformed/skipped counts.

    A bolded line counts as an entry when followed by a parenthesized group
    or by a capitalized/annotated remainder; lowercase remainder is prose
    (e.g. intro sentences like '**Term** are protocol concepts…').
    """
    findings = []
    terms = 0
    malformed = 0
    skipped = 0
    with open(glossary_path, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            s = line.strip()
            m = _GLOSS_PAREN_RE.match(s)
            if not m:
                continue
            en_term = m.group(1).strip()
            paren = m.group(2)
            tail = m.group(3)
            if paren is None and tail is not None:
                rest = tail.strip()
                if rest and rest[0].islower():
                    continue  # prose sentence with a bolded lead-in
            terms += 1
            if paren is not None:
                content = paren[1:-1].strip()
                problems = []
                if not content:
                    problems.append("empty Russian equivalent")
                else:
                    if _ANNOTATION_HINT_RE.search(content):
                        problems.append(
                            "annotation inside parentheses (engine force-"
                            "apply substitutes it verbatim)")
                    if not re.search(r'[\u0400-\u04FF\u0500-\u052F]',
                                     content.split(';')[0]):
                        problems.append("Russian equivalent has no Cyrillic")
                if problems:
                    malformed += 1
                    _add(findings, "glossary-format", glossary_path,
                         f"line {lineno}: entry '{en_term}': "
                         + "; ".join(problems))
            else:
                # entry without (...) equivalent: engine parses ru=None
                # and skips it silently — provenance-only signal.
                skipped += 1
    provenance = {"path": os.path.realpath(glossary_path),
                  "terms": terms, "malformed": malformed, "skipped": skipped}
    return findings, provenance


def check_drift(en_path, ru_path, known_keys, json_output=False):
    """Run all drift checks. Returns (findings_list, coverage_dict)."""
    try:
        en_lines = _read_lines(en_path)
        ru_lines = _read_lines(ru_path)
    except OSError as e:
        print(f"ERROR: could not read files: {e}", file=sys.stderr)
        return None, None

    findings = []
    en_file = en_path
    ru_file = ru_path

    _check_heading_count(en_lines, ru_lines, findings, en_file, ru_file)
    _check_table_rows(en_lines, ru_lines, findings, ru_file)
    _check_list_markers(en_lines, ru_lines, findings, ru_file)
    _check_inline_code(en_lines, ru_lines, findings, ru_file)
    _check_hr(en_lines, ru_lines, findings, ru_file)
    _check_metadata(en_lines, ru_lines, known_keys, findings, ru_file)
    _check_en_leakage(ru_lines, known_keys, findings, ru_file)

    # Code fences: check both count and position
    en_fences = _check_code_fences(en_lines, "en", findings, ru_file)
    ru_fences = _check_code_fences(ru_lines, "ru", findings, ru_file)
    if len(en_fences) != len(ru_fences):
        _add(findings, "code-fence-count", ru_file,
             f"code fences: EN={len(en_fences)}, RU={len(ru_fences)}")
    else:
        for i, (ep, rp) in enumerate(zip(en_fences, ru_fences)):
            if ep != rp:
                _add(findings, "code-fence-pos", ru_file,
                     f"code fence position at {i}: EN line {ep+1}, RU line {rp+1}")

    coverage = {
        "deterministic": [
            "heading-count", "heading-depth",
            "table-row-count", "table-blocks",
            "code-fence-count", "code-fence-pos",
            "list-marker",
            "inline-code-count", "inline-code-set",
            "hr-count", "hr-pos",
            "metadata-fingerprint",
            "en-leakage",
        ],
        "ai_reserved": [
            "line-parity(Phase4)",
            "glossary",
            "abstraction",
        ],
    }

    return findings, coverage


def print_results(findings, coverage, json_output):
    """Print findings in human-readable or JSON format."""
    if json_output:
        for f in findings:
            print(json.dumps(f, ensure_ascii=False))
    else:
        if findings:
            for f in findings:
                print(f"rule={f['rule']} severity={f['severity']} "
                      f"file={f['file']} {f['description']}")

        print()
        det = ", ".join(coverage["deterministic"])
        ai = ", ".join(coverage["ai_reserved"])
        print(f"coverage: deterministic=({det})")
        print(f"coverage: ai_reserved=({ai})")


def print_results_phase4(findings, gate_rules, json_output):
    """Print findings in human-readable or JSON format for phase4 mode."""
    if json_output:
        for f in findings:
            print(json.dumps(f, ensure_ascii=False))
    else:
        if findings:
            for f in findings:
                print(f"rule={f['rule']} severity={f['severity']} "
                      f"file={f['file']} {f['description']}")

        print()
        print(f"coverage: deterministic=({', '.join(gate_rules)})")


def _run_phase4(en_path, ru_path, report_path, glossary_path, json_output):
    """Run the four phase4 gate rules.

    glossary_path must be validated by the caller (main or wrapper).
    If glossary_path == "none", gate 4 is skipped (vacuous).
    """
    # Import KNOWN_KEYS (same as drift mode)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from docmeta import KNOWN_KEYS
    except ImportError:
        KNOWN_KEYS = ("id", "Version", "Status", "Abstraction", "changelog-path",
                      "title", "has_translation", "references",
                      "allow_non_index_paths", "Last Modified")

    try:
        en_lines = _read_lines(en_path)
        ru_lines = _read_lines(ru_path)
    except OSError as e:
        print(f"ERROR: could not read files: {e}", file=sys.stderr)
        return 2, None

    findings = []
    ru_file = ru_path

    # Provenance state (filled during gate 4 processing)
    provenance_path = "none"
    provenance_terms = 0
    provenance_matched = 0
    provenance_status = "vacuous"

    is_vacuous = (glossary_path == "none")

    # Gate 1: phase4-fail
    err, gate_findings = _check_phase4_fail(report_path, ru_file)
    if err == 2:
        return 2, None
    findings.extend(gate_findings)

    # Gate 2: phase4-parity
    stop, gate_findings = _check_phase4_parity(en_lines, ru_lines, ru_file)
    if stop is None:
        # Length mismatch → STOP further checks (no identity/glossary)
        findings.extend(gate_findings)
        print_results_phase4(findings, ["phase4-fail", "phase4-parity"], json_output)
        _print_provenance(provenance_path, provenance_terms,
                          provenance_matched, provenance_status, json_output)
        return 1 if findings else 0, findings
    findings.extend(gate_findings)

    # Gate 3: phase4-identity
    findings.extend(_check_phase4_identity(en_lines, ru_lines, KNOWN_KEYS, ru_file))

    # Gate 4: phase4-glossary (only if not vacuous)
    if not is_vacuous:
        # Collect EN body text for matched count
        _ic = lambda s: re.sub(r'`[^`]+`', '', s)
        en_body_idx = _collect_body_lines(en_lines, KNOWN_KEYS)
        en_body_text = " ".join(_ic(en_lines[i].strip()) for i in en_body_idx).lower()

        # Parse glossary terms (shared parser, list-format tolerant)
        terms = parse_glossary_terms(glossary_path)
        provenance_path = os.path.realpath(glossary_path)
        provenance_terms = len(terms)
        for term in terms:
            word_re = re.compile(r'(?:^|\s)' + re.escape(term) + r'(?:$|\s|[^\w-])', re.IGNORECASE)
            if word_re.search(en_body_text):
                provenance_matched += 1
        provenance_status = "checked"

        gate_findings = _check_phase4_glossary(en_lines, ru_lines, KNOWN_KEYS, glossary_path, ru_file)
        findings.extend(gate_findings)

    gate_rules = ["phase4-fail", "phase4-parity", "phase4-identity"]
    if not is_vacuous:
        gate_rules.append("phase4-glossary")
    print_results_phase4(findings, gate_rules, json_output)
    _print_provenance(provenance_path, provenance_terms,
                      provenance_matched, provenance_status, json_output)
    return 1 if findings else 0, findings


def _print_provenance(path, terms, matched, status, json_output):
    """Print the provenance line."""
    provenance_line = f"glossary: path={path} | terms={terms} | matched={matched} | status={status}"
    if json_output:
        print(provenance_line, file=sys.stderr)
    else:
        print(provenance_line)


def main():
    args = sys.argv[1:]

    if args and args[0] == "--validate-glossary":
        # Glossary format validation mode
        args = args[1:]
        vg_json = "--json" in args
        if vg_json:
            args.remove("--json")
        if len(args) != 1:
            print("ERROR: Usage: check_drift.py --validate-glossary <glossary.md> "
                  "[--json]", file=sys.stderr)
            sys.exit(2)
        path = args[0]
        if not os.path.isfile(path):
            print(f"ERROR: glossary file not found: {path}", file=sys.stderr)
            sys.exit(2)
        findings, prov = validate_glossary(path)
        if vg_json:
            for f in findings:
                print(json.dumps(f, ensure_ascii=False))
            print(json.dumps({"rule": "glossary-format-provenance",
                              "severity": "low", "file": prov["path"],
                              "description": "terms={terms}, malformed={malformed}, "
                                             "skipped={skipped}".format(**prov)},
                             ensure_ascii=False), file=sys.stderr)
        else:
            for f in findings:
                print(f"rule={f['rule']} severity={f['severity']} "
                      f"file={f['file']} {f['description']}")
            print(f"glossary: path={prov['path']} | terms={prov['terms']} | "
                  f"malformed={prov['malformed']} | skipped={prov['skipped']}")
        sys.exit(1 if findings else 0)

    if args and args[0] == "--phase4":
        # Phase 4 mode
        args = args[1:]

        phase4_json_output = "--json" in args
        if phase4_json_output:
            args.remove("--json")

        report_path = None
        glossary_path = None

        i = 0
        while i < len(args):
            if args[i] == "--report" and i + 1 < len(args):
                report_path = args.pop(i + 1)
                args.pop(i)
            elif args[i] == "--glossary" and i + 1 < len(args):
                glossary_path = args.pop(i + 1)
                args.pop(i)
            else:
                i += 1

        if len(args) != 2:
            print("ERROR: Usage: check_drift.py --phase4 <en_path> <ru_path> "
                  "--report <report.json> --glossary <glossary.md|none> [--json]",
                  file=sys.stderr)
            sys.exit(2)

        en_path, ru_path = args

        if report_path is None:
            print("ERROR: --report is required in --phase4 mode", file=sys.stderr)
            sys.exit(2)

        if not glossary_path:
            print("ERROR: --glossary is required in --phase4 mode", file=sys.stderr)
            sys.exit(2)

        # Resolve and validate glossary path (before running gates)
        if glossary_path != "none":
            if not os.path.isfile(glossary_path):
                print(f"ERROR: glossary file not found: {glossary_path}", file=sys.stderr)
                sys.exit(2)
            try:
                # Validate readable + parse terms (shared parser)
                terms = parse_glossary_terms(glossary_path)

            except OSError:
                print(f"ERROR: cannot read glossary file: {glossary_path}", file=sys.stderr)
                sys.exit(2)

            # Re-read EN lines to check for non-empty body
            try:
                en_check_lines = _read_lines(en_path)
                # Re-import for this check
                try:
                    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                    from docmeta import KNOWN_KEYS as _KK
                except ImportError:
                    _KK = ("id", "Version", "Status", "Abstraction", "changelog-path",
                           "title", "has_translation", "references",
                           "allow_non_index_paths", "Last Modified")
                en_body_idx = _collect_body_lines(en_check_lines, _KK)
                _ic = lambda s: re.sub(r'`[^`]+`', '', s)
                en_body_text = " ".join(_ic(en_check_lines[i].strip()) for i in en_body_idx).lower()
                has_en_body = bool(en_body_text.strip())
                if not terms and has_en_body:
                    print(f"ERROR: glossary has 0 parsed terms but EN body is non-empty: {glossary_path}",
                          file=sys.stderr)
                    sys.exit(2)
            except OSError as e:
                print(f"ERROR: could not read files: {e}", file=sys.stderr)
                sys.exit(2)
            except ImportError:
                # docmeta not available, skip 0-term check (fallback)
                pass

        exit_code, _ = _run_phase4(en_path, ru_path, report_path, glossary_path,
                                   phase4_json_output)
        sys.exit(exit_code)

    # Existing drift mode (unchanged)
    if "--json" in args:
        args.remove("--json")
        json_output = True
    else:
        json_output = False

    if args and args[0] == "--files":
        args = args[1:]

    if len(args) != 2:
        print(f"ERROR: Usage: {sys.argv[0]} <en_path> <ru_path> [--json]",
              file=sys.stderr)
        sys.exit(2)

    en_path, ru_path = args

    # Import KNOWN_KEYS from docmeta (with fallback for testing)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from docmeta import KNOWN_KEYS
    except ImportError:
        # Fallback: known metadata keys (must stay in sync)
        KNOWN_KEYS = ("id", "Version", "Status", "Abstraction", "changelog-path",
                      "title", "has_translation", "references",
                      "allow_non_index_paths", "Last Modified")

    findings, coverage = check_drift(en_path, ru_path, KNOWN_KEYS, json_output)

    if findings is None:
        print("ERROR: internal error during drift check", file=sys.stderr)
        sys.exit(2)

    print_results(findings, coverage, json_output)

    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
