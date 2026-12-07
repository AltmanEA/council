#!/usr/bin/env python3
"""Question-gate core: deterministic layer for operator-message validation."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_all  # noqa: E402 — canonical gloss constants

MIN_CYRILLIC_SHARE = 0.30

# ── Precompiled helpers ──────────────────────────────────────────────

_URL_RE = re.compile(r"https?://\S+")
# Канонический regex заголовка «Термины» из target-task §Проверка (г):
# допускает #... с произвольным \s, **bold**, полноширинное ：, отсутствие пробела после решёток.
_TERMS_HEADING_RE = re.compile(r"^\s{0,3}(?:#{1,6}\s*)?(?:\*\*)?Термины(?:\*\*)?\s*[:：]?\s*(?:\*\*)?\s*$")
# «Другой заголовок» — тоже с ведущими \s как в каноне.
_ANOTHER_MK_HEADING_1 = re.compile(r"^\s{0,3}#{1,6}\s+\S")
_ANOTHER_MK_HEADING_2 = re.compile(r"^\s*\*\*[^*]+\*\*:\s*$")
_OPERATOR_REQ_RE = re.compile(r"(?iu)что\s+требуется\s+от\s+оператора")


def _build_composite_lines(question_text, options=None):
    """Return a list of lines: question_text first, then label/pros/cons from all options."""
    lines = list(question_text.splitlines())
    if options is None:
        return lines
    for opt in options:
        if isinstance(opt, dict):
            lbl = opt.get("label", "")
            if isinstance(lbl, str):
                lines.append(lbl)
            # Унифицированная обработка pros/cons: строк или список → каждая строка
            for field_name in ("pros", "cons"):
                value = opt.get(field_name)
                lines.extend(_extract_value_as_list(value))
    return lines


def _check_cyrillic_share(composite_lines):
    """Return None if PASS, else a reason dict."""
    combined = "\n".join(composite_lines)
    # Remove T1/T2 tokens and URLs
    text = _URL_RE.sub("", combined)
    text = check_all._REVIEW_T1_RE.sub("", text)
    text = check_all._REVIEW_T2_RE.sub("", text)
    cyr = len(check_all._CYRILLIC_RE.findall(text))
    lat = len(re.findall(r"[A-Za-z]", text))
    if cyr + lat == 0:
        return {"check": "cyrillic-share", "detail": "пустой или безбуквенный текст"}
    share = cyr / (cyr + lat)
    if share < MIN_CYRILLIC_SHARE:
        return {
            "check": "cyrillic-share",
            "detail": f"доля кириллицы {share:.4f} порога {MIN_CYRILLIC_SHARE}",
        }
    return None


def _check_gloss(composite_lines):
    """Reproduce check_all's gloss predicate line-by-line, dedup by token across call scope.
    Returns a list of reason dicts ordered by first appearance.

    Каноническое правило дедупа: «glossed anywhere wins» — если токен хотя бы на одной
    строке прошёл предикат глосса, он не флаговится нигде. Первый проход определяет, какие
    токены оглоссированы где-либо; второй проход собирает причины в порядке первого появления.
    """
    # ── Pass 1: find every unique token with its first position and determine
    #     whether it was ever glossed on any line. ──
    token_first_pos = {}   # tok → earliest start position across all lines
    token_ever_glossed = set()  # toks that passed the gloss-predicate on ≥1 line

    for line in composite_lines:
        matches = []
        for m in check_all._REVIEW_T1_RE.finditer(line):
            matches.append((m.group(), m.start()))
        for m in check_all._REVIEW_T2_RE.finditer(line):
            matches.append((m.group(), m.start()))
        seen_on_line = {}
        for tok, pos in matches:
            if tok not in seen_on_line:
                seen_on_line[tok] = pos
        for tok, pos in sorted(seen_on_line.items(), key=lambda x: x[1]):
            if tok not in token_first_pos:
                token_first_pos[tok] = pos
            # Apply the gloss predicate for THIS occurrence
            suffix_start = pos + len(tok)
            if suffix_start >= len(line):
                continue  # end-of-line → cannot be glossed, don't set anything yet
            rest = line[suffix_start:].lstrip(" ")
            if not rest:
                continue  # only whitespace remains → not glossed
            ch = rest[0]
            if not check_all._is_gloss_delim(ch):
                continue  # no delimiter → not glossed
            if check_all._CYRILLIC_RE.search(line[pos:]):
                token_ever_glossed.add(tok)

    # ── Pass 2: collect reasons in first-appearance order, skipping glossed tokens. ──
    flagged_order = []
    flagged_set = set()
    for tok, pos in sorted(token_first_pos.items(), key=lambda x: x[1]):
        if tok in flagged_set or tok in token_ever_glossed:
            continue  # already flagged elsewhere, or glossed somewhere → skip (dedup)
        flagged_set.add(tok)
        flagged_order.append(tok)

    reasons = []
    for tok in flagged_order:
        reasons.append({"check": "gloss", "detail": f"{tok}: unglossed"})
    return reasons


def _extract_value_as_list(value):
    """Normalize a value to a list of strings for composite-text inclusion."""
    if isinstance(value, list):
        return [str(v) for v in value if v is not None]
    if isinstance(value, str):
        return [value] if value else []
    return []


def _validate_options(options):
    """Validate options. Return list of reason dicts (first fail wins)."""
    if not isinstance(options, list) or len(options) == 0:
        return [
            {"check": "options-pros-cons", "detail": "нет ни одного варианта"}
        ]

    reasons = []
    for idx, opt in enumerate(options):
        if not isinstance(opt, dict):
            reasons.append(
                {"check": "options-pros-cons", "detail": f"вариант #{idx} не является словарём"}
            )
            continue

        # label: mandatory non-empty string
        lbl = opt.get("label", "")
        if not isinstance(lbl, str) or not lbl.strip():
            reasons.append(
                {"check": "options-pros-cons", "detail": f"вариант #{idx} ({lbl}): поле 'label' пустое или отсутствует"}
            )

        # pros
        if _field_not_filled(opt.get("pros")):
            field_label = lbl.strip() if isinstance(lbl, str) else f"вариант #{idx}"
            reasons.append(
                {"check": "options-pros-cons",
                 "detail": f"{field_label}: поле 'pros' незаполнено"}
            )

        # cons
        if _field_not_filled(opt.get("cons")):
            field_label = lbl.strip() if isinstance(lbl, str) else f"вариант #{idx}"
            reasons.append(
                {"check": "options-pros-cons",
                 "detail": f"{field_label}: поле 'cons' незаполнено"}
            )

    return reasons


def _field_not_filled(value):
    """Check if a field value is considered empty/unfilled."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, list):
        if len(value) == 0:
            return True
        return all(not isinstance(s, str) or not s.strip() for s in value)
    return False


def _check_terms_block(question_text):
    """Check the 'Термины' block. Return reason dict or None."""
    # Must find at least one heading
    headings = []
    for i, line in enumerate(question_text.splitlines()):
        if _TERMS_HEADING_RE.match(line):
            headings.append(i)

    if not headings:
        return {"check": "terms-block", "detail": "блок Термины отсутствует"}

    last_heading_idx = headings[-1]
    after_lines = question_text.splitlines()[last_heading_idx + 1:]

    # Check for non-empty content
    has_content = any(line.strip() for line in after_lines)
    if not has_content:
        return {"check": "terms-block", "detail": "блок Термины пуст"}

    # Check that no other markdown heading follows (block must be terminal).
    # Skip lines that are themselves terms headings (could be duplicate headings).
    for line in after_lines:
        if _TERMS_HEADING_RE.match(line):
            continue  # nested/second terms heading — treat as content area start
        if _ANOTHER_MK_HEADING_1.match(line) or _ANOTHER_MK_HEADING_2.match(line):
            return {"check": "terms-block", "detail": "блок Термины не завершающий"}

    return None


def _check_operator_request(question_text):
    """Check for the required operator request line. Return reason dict or None."""
    if not _OPERATOR_REQ_RE.search(question_text):
        return {
            "check": "operator-request",
            "detail": "отсутствует строка «что требуется от оператора»",
        }
    return None


def evaluate_question(question_text, options):
    """Evaluate a question message against gate checks.

    Args:
        question_text: Question message text.
        options: List of option dicts with label/pros/cons.

    Returns:
        dict with keys 'verdict' ('PASS'|'FAIL') and 'reasons' (list).

    Raises:
        TypeError: If inputs have wrong types.
    """
    if not isinstance(question_text, str):
        raise TypeError("question_text must be str")
    if not isinstance(options, list):
        raise TypeError("options must be list")

    composite_lines = _build_composite_lines(question_text, options)

    # Alphabetical order of check names:
    # cyrillic-share, gloss, operator-request, options-pros-cons, terms-block
    reasons = []

    r = _check_cyrillic_share(composite_lines)
    if r:
        reasons.append(r)

    g_reasons = _check_gloss(composite_lines)
    reasons.extend(g_reasons)

    r = _check_operator_request(question_text)
    if r:
        reasons.append(r)

    o_reasons = _validate_options(options)
    reasons.extend(o_reasons)

    r = _check_terms_block(question_text)
    if r:
        reasons.append(r)

    verdict = "PASS" if len(reasons) == 0 else "FAIL"
    return {"verdict": verdict, "reasons": reasons}


def main():
    """CLI entry point: read JSON from stdin, write result to stdout."""
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="Read JSON from stdin")
    args = parser.parse_args()

    if not args.json:
        print("Usage: python3 tools/question_gate.py --json", file=sys.stderr)
        sys.exit(2)

    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        err = {"verdict": "FAIL", "reasons": [{"check": "input", "detail": "invalid JSON input"}]}
        print(json.dumps(err, ensure_ascii=False))
        sys.exit(2)

    if not isinstance(data, dict):
        err = {"verdict": "FAIL", "reasons": [{"check": "input", "detail": "JSON root is not an object"}]}
        print(json.dumps(err, ensure_ascii=False))
        sys.exit(2)

    qt = data.get("question_text")
    opts = data.get("options")
    if qt is None or opts is None:
        err = {"verdict": "FAIL", "reasons": [{"check": "input", "detail": "missing required keys 'question_text' or 'options'"}]}
        print(json.dumps(err, ensure_ascii=False))
        sys.exit(2)

    try:
        result = evaluate_question(qt, opts)
    except TypeError as exc:
        err = {"verdict": "FAIL", "reasons": [{"check": "input", "detail": str(exc)}]}
        print(json.dumps(err, ensure_ascii=False))
        sys.exit(2)

    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
