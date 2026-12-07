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

# Operator-request marker family patterns (case-insensitive).
# Each pattern must match the line's content after stripping leading decor.
_OPER_REQ_PATTERNS = [
    r"(?iu)^что\s+требуется\s+от\s+тебя\b",
    r"(?iu)^что\s+требуется\s+от\s+оператора\b",
    r"(?iu)^жду\s+решения\b",
    r"(?iu)^жду\s+ответа\b",
    r"(?iu)^выбери\s+вариант\b",
    r"(?iu)^awaiting\s+operator\s+action\b",
]
_OPER_REQ_COMPILED = [re.compile(p) for p in _OPER_REQ_PATTERNS]

# Numbered option declaration line.  Captures just the digit.
_NUMBERED_DECLARATION_RE = re.compile(r"^(\d+)\s*[.)]\s")

# Pros / Minus labels (case-insensitive, allowing ** wrappers and ： or :).
_LABEL_PLUS_RE = re.compile(r"(?iu)(?:\*\*)?(?:плюсы|про+)\s*[:：]\s*(.*)", re.DOTALL)
_LABEL_MINUS_RE = re.compile(r"(?iu)(?:\*\*)?(?:минусы|конс|контра)\s*[:：]\s*(.*)", re.DOTALL)

# Weight declaration.
_WEIGHT_OPTION_RE = re.compile(
    r"(?i)^\s*(?:\*\*)?Вес[:：]\s*(?:\*\*)?\s*(рутинный|решающий)\s*$"
)

# Rekomendy pattern.
_RECOMMEND_RE = re.compile(
    r"(?iu)рекомендую\s*[:：]\s*(\d+)[-–—,:：]\s*(.+)", re.DOTALL
)


def _normalize_for_label(s):
    """Remove non-alphanumeric characters (incl. quotes, asterisks, spaces), lower-case."""
    if not isinstance(s, str):
        return ""
    return re.sub(r"[^a-zA-Zа-яёА-ЯЁ0-9]", "", s).lower()


def _normalize_content(s):
    """Lower-case, remove spaces and punctuation . , for placeholder checks."""
    if not isinstance(s, str):
        return ""
    return re.sub(r"\s+", "", re.sub(r"[.,]", "", s.lower()))


_PLACEHOLDER_SET = frozenset({
    "", "—", "-", "--", "–", "ok", "ок", "нет", "н/д", "n/a", "none",
    "смвыше", "смниже", "+", "x",
})


def _is_placeholder(raw, norm_label):
    """Return True if raw content is a placeholder."""
    if not isinstance(raw, str):
        return True
    n = _normalize_content(raw)
    cleaned = raw.strip().strip("*_()")
    if cleaned in _PLACEHOLDER_SET:
        return True
    if n == "":
        return True
    if len(n) < 4:
        return True
    if n == norm_label:
        return True
    return False


# ── Composite-text helper (UNCHANGED behaviour) ─────────────────────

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
            for field_name in ("pros", "cons"):
                value = opt.get(field_name)
                if isinstance(value, list):
                    lines.extend(str(v) for v in value if v is not None)
                elif isinstance(value, str):
                    if value:
                        lines.append(value)
    return lines


# ── Check: cyrillic-share (UNCHANGED logic) ─────────────────────────

def _check_cyrillic_share(composite_lines):
    """Return None if PASS, else a reason dict."""
    combined = "\n".join(composite_lines)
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


# ── Check: operator-request (family of markers) ─────────────────────

def _check_operator_request(question_text):
    """Check for required operator-request marker family."""
    lines = question_text.splitlines()
    fence_depth = 0

    for line in lines:
        raw_stripped = line.strip()

        # Fence tracking
        if raw_stripped.startswith("```"):
            fence_depth += 1
            continue
        if fence_depth % 2 == 1:
            continue  # inside fenced code block

        # Exception: starts with '>' (quote)
        if raw_stripped.startswith(">"):
            continue
        # Exception: starts with '-' or '|' (list/table)
        if raw_stripped.startswith("-") or raw_stripped.startswith("|"):
            continue

        # Check inline-code exclusion: find backtick-delimited regions on this line
        # If any marker form appears ONLY inside backticks → skip this line.
        has_backtick_region = False
        backtick_regions = []
        i = 0
        in_backtick = False
        bt_start = -1
        while i < len(line):
            if line[i] == '`':
                if not in_backtick:
                    in_backtick = True
                    bt_start = i
                else:
                    in_backtick = False
                    backtick_regions.append((bt_start, i))
            i += 1
        if in_backtick:
            backtick_regions.append((bt_start, len(line)))

        if backtick_regions:
            has_backtick_region = True

        if has_backtick_region:
            marker_only_in_bt = True
            # Check if ANY marker form appears OUTSIDE backtick regions
            clean_line = line
            for bt_s, bt_e in backtick_regions:
                # Replace backtick region with spaces so we don't match inside it
                clean_line = clean_line[:bt_s] + ' ' * (bt_e - bt_s) + clean_line[bt_e:]
            for pat in _OPER_REQ_COMPILED:
                for bm in pat.finditer(clean_line):
                    marker_only_in_bt = False
                    break
            if marker_only_in_bt:
                continue  # All markers are inside backticks — exclude

        # Strip leading decor: # * [ and whitespace, multi-pass
        decorated = raw_stripped.lstrip("#* \t[")
        decorated = decorated.lstrip("#* \t[")
        if not decorated:
            continue

        # Check against marker patterns
        for pat in _OPER_REQ_COMPILED:
            if pat.search(decorated):
                return None  # Found!

    return {
        "check": "operator-request",
        "detail": "отсутствует маркер финального блока "
                  "(что требуется от тебя / жду решения / "
                  "выбери вариант / [AWAITING OPERATOR ACTION])",
    }


# ── Helpers for options-blank ───────────────────────────────────────

def _find_decl_index(lines, norm_lbl):
    """Find the first declaration line whose body contains norm_lbl as a substring.

    Declaration line must start with ``^\\d+[.)] \\s``.  The body is everything after
    the declaration prefix (e.g. "1. ") — checked after stripping non-alphanumeric
    characters and lower-casing (same normalisation as _normalize_for_label).

    Returns the zero-based line index of the declaration line, or None if no match.
    """
    for li, line in enumerate(lines):
        m = _NUMBERED_DECLARATION_RE.match(line)
        if m is None:
            continue
        # Body = content after "N. " / "N) " etc.
        body = line[m.end():]
        if norm_lbl and norm_lbl in _normalize_for_label(body):
            return li
    return None


def _get_segment_lines(question_text, norm_lbl):
    """Get the lines belonging to the segment for an option identified by its label.

    Returns list of lines from the declaration line up to the next declaration
    or end of text, or None if no matching declaration found.
    """
    lines = question_text.splitlines()
    decl_idx = _find_decl_index(lines, norm_lbl)

    if decl_idx is None:
        return None

    # Find next declaration line (any number)
    next_idx = len(lines)
    for li in range(decl_idx + 1, len(lines)):
        if _NUMBERED_DECLARATION_RE.match(lines[li]):
            next_idx = li
            break

    return lines[decl_idx:next_idx]


def _extract_pros_minus(segment_text):
    """Extract Плюсы and Минусы content from segment text.

    Handles three layouts:
      1. Standalone label lines:   Плюсы: X  /  Минуси: Y  (separate lines)
      2. Compact inline single line: ... Плюси: X. Минуси: Y ...
      3. Compact inline wrapped: *(Плюси: X. Минуси: Y)*
    When both labels appear on the same line, content is split at the
   Minusi label boundary.
    """
    result = {"plus": None, "minus": None}

    # Collect (label_type, line_index, group_num_for_content, match_obj)
    plus_matches = []
    minus_matches = []

    for li, line in enumerate(segment_text.splitlines()):
        for m in _LABEL_PLUS_RE.finditer(line):
            plus_matches.append((li, m))
        for m in _LABEL_MINUS_RE.finditer(line):
            minus_matches.append((li, m))

    if not plus_matches and not minus_matches:
        return result

    # Try to pair plus+minus on the same line (compact form)
    for pli, pm in plus_matches:
        for mli, mm in minus_matches:
            if pli == mli:
                # Both on same line — split content at minus start
                plus_raw = line[pm.end():mm.start()].strip().rstrip(".").strip()
                minus_raw = line[mm.end():].strip().rstrip(".")
                # Clean up trailing parens/asterisks from content
                plus_raw = plus_raw.rstrip("* ()").strip()
                minus_raw = minus_raw.rstrip("* () .").strip()
                if not result["plus"]:
                    result["plus"] = plus_raw
                if not result["minus"]:
                    result["minus"] = minus_raw

    # Handle standalone (different lines or only one label type)
    for pli, pm in plus_matches:
        val = pm.group(1).strip()
        if val.endswith("."):
            val = val[:-1].rstrip(".").strip("() * ")
        # Check if this value contains embedded Minusi text (same-line fallback)
        inner_mm = _LABEL_MINUS_RE.search(val)
        if inner_mm:
            val = val[:inner_mm.start()].strip().rstrip(".").strip()
        if not result["plus"]:
            result["plus"] = val

    for mli, mm in minus_matches:
        val = mm.group(1).strip()
        if val.endswith("."):
            val = val[:-1].rstrip(".").strip("() * ")
        if not result["minus"]:
            result["minus"] = val

    return result


# ── Check: options-blank ────────────────────────────────────────────

def _check_options_blank(question_text, options):
    """Check options blank: numbered segment → Плюсы/Минусы → recommend → weight."""
    reasons = []

    valid_labels = {}  # option_number -> label string

    for idx, opt in enumerate(options):
        option_num = idx + 1

        if not isinstance(opt, dict):
            reasons.append({
                "check": "options-blank",
                "option": option_num,
                "detail": "вариант #{o} не является словарём".format(o=option_num),
            })
            continue

        lbl = opt.get("label", "")
        if not isinstance(lbl, str) or not lbl:
            reasons.append({
                "check": "options-blank",
                "option": option_num,
                "detail": "вариант #{o}: поле 'label' пустое или отсутствует".format(o=option_num),
            })
            continue

        norm_lbl = _normalize_for_label(lbl)
        if not norm_lbl:
            reasons.append({
                "check": "options-blank",
                "option": option_num,
                "detail": "вариант #{o}: label пуст после нормализации".format(o=option_num),
            })
            continue

        valid_labels[option_num] = lbl

    # Per-valid-option checks
    for idx, opt in enumerate(options):
        if not isinstance(opt, dict):
            continue
        lbl = opt.get("label", "")
        if not isinstance(lbl, str) or not lbl:
            continue

        option_num = idx + 1
        norm_lbl = _normalize_for_label(lbl)

        segment_lines = _get_segment_lines(question_text, norm_lbl)

        if segment_lines is None:
            reasons.append({
                "check": "options-blank",
                "option": option_num,
                "detail": "вариант {n} ({l}): в тексте вопроса нет пронумерованного блока варианта".format(
                    n=option_num, l=lbl),
            })
            continue

        segment_text = "\n".join(segment_lines)
        pros_min = _extract_pros_minus(segment_text)

        # --- Плюсы check ---
        if pros_min["plus"] is None:
            reasons.append({
                "check": "options-blank",
                "option": option_num,
                "token": option_num,
                "detail": "{}: нет строки «Плюсы:»".format(lbl),
            })
        else:
            raw_plus = pros_min["plus"]
            if _is_placeholder(raw_plus, norm_lbl):
                reasons.append({
                    "check": "options-blank",
                    "option": option_num,
                    "token": option_num,
                    "detail": '{}: "{}": заглушка'.format(lbl, raw_plus),
                })

        # --- Минусы check ---
        if pros_min["minus"] is None:
            reasons.append({
                "check": "options-blank",
                "option": option_num,
                "token": option_num,
                "detail": "{}: нет строки «Минусы:»".format(lbl),
            })
        else:
            raw_minus = pros_min["minus"]
            if _is_placeholder(raw_minus, norm_lbl):
                reasons.append({
                    "check": "options-blank",
                    "option": option_num,
                    "token": option_num,
                    "detail": '{}: "{}": заглушка'.format(lbl, raw_minus),
                })

    # --- Recomendy check ---
    _check_recommend(reasons, question_text, valid_labels)

    # --- Weight check ---
    _check_weight(reasons, question_text, valid_labels, options)

    return reasons


def _check_recommend(reasons, question_text, valid_labels):
    """Check for 'Рекомендую' line in the question text."""
    found_recommend = False
    recommend_number = None
    recommend_reason_raw = None

    for line in question_text.splitlines():
        m = _RECOMMEND_RE.search(line)
        if m:
            found_recommend = True
            try:
                recommend_number = int(m.group(1))
            except (ValueError, IndexError):
                recommend_number = None
                continue
            rt = m.group(2).strip().rstrip(".").strip("() *")
            nr = _normalize_content(rt)
            if nr and len(nr) >= 4:
                recommend_reason_raw = rt

    if not found_recommend:
        reasons.append({
            "check": "options-blank",
            "option": "recommend",
            "detail": "«Рекомендую: 1: причина» отсутствует или пуста",
        })
        return

    if recommend_number is None:
        reasons.append({
            "check": "options-blank",
            "option": "recommend",
            "detail": "«Рекомендую: 1: причина» отсутствует или пуста",
        })
        return

    # Referenced number must exist
    if recommend_number not in valid_labels:
        reasons.append({
            "check": "options-blank",
            "option": "recommend",
            "detail": "«Рекомендую» ссылается на несуществующий вариант {}".format(recommend_number),
        })
        return

    # Reason must not be empty/placeholder
    if recommend_reason_raw is None:
        reasons.append({
            "check": "options-blank",
            "option": "recommend",
            "detail": "«Рекомендую: {}: причина» отсутствует или пуста".format(recommend_number),
        })


def _check_weight(reasons, question_text, valid_labels, options):
    """Check for 'Вес:' declaration and its implications."""
    weight_value = None

    for line in question_text.splitlines():
        m = _WEIGHT_OPTION_RE.match(line)
        if m:
            weight_value = m.group(1)
            break

    if not valid_labels:
        reasons.append({
            "check": "options-blank",
            "option": "weight",
            "detail": "отсутствует пометка «Вес: рутинный|решающий»",
        })
        return

    if weight_value is None:
        reasons.append({
            "check": "options-blank",
            "option": "weight",
            "detail": "отсутствует пометка «Вес: рутинный|решающий»",
        })
        return

    if weight_value == "решающий":
        # Each плюсы/минусы must have normalized content length >= 8
        for idx, opt in enumerate(options):
            if not isinstance(opt, dict):
                continue
            lbl = opt.get("label", "")
            if not isinstance(lbl, str) or not lbl:
                continue

            option_num = idx + 1
            norm_lbl = _normalize_for_label(lbl)
            seg = _get_segment_lines(question_text, norm_lbl)
            if seg is None:
                continue

            pros_min = _extract_pros_minus("\n".join(seg))

            # Плюсы
            if pros_min["plus"] is not None and not _is_placeholder(pros_min["plus"], norm_lbl):
                if len(_normalize_content(pros_min["plus"])) < 8:
                    detail = '{}: для «Вес: решающий» нужна развёрнутая форма (недостаточно "{}")'.format(
                        lbl, pros_min["plus"])
                    reasons.append({
                        "check": "options-blank",
                        "option": option_num,
                        "token": option_num,
                        "detail": detail,
                    })

            # Минусы
            if pros_min["minus"] is not None and not _is_placeholder(pros_min["minus"], norm_lbl):
                if len(_normalize_content(pros_min["minus"])) < 8:
                    detail = '{}: для «Вес: решающий» нужна развёрнутая форма (недостаточно "{}")'.format(
                        lbl, pros_min["minus"])
                    reasons.append({
                        "check": "options-blank",
                        "option": option_num,
                        "token": option_num,
                        "detail": detail,
                    })


# ── Check: inline-gloss-first-mention ───────────────────────────────

def _check_inline_gloss_first_mention(composite_lines):
    """Check that each unique T1/T2 token is glossed on its FIRST appearance.

    Before scanning, strip literal '[AWAITING OPERATOR ACTION]' marker from lines.
    NO cross-line deduplication — only first mention matters.
    """
    processed_lines = []
    # Remove AWAITING OPERATOR ACTION marker forms (with/without brackets, case-insensitive)
    marker_pattern = re.compile(
        r"(?i)\[?[Aa][Ww][Aa][Ii][Tt][Ii][Nn][Gg]\s+[Oo][Pp][Ee][Rr][Aa][Tt][Oo][Rr]\s+[Aa][Cc][Tt][Ii][Oo][Nn]\]?")

    for line in composite_lines:
        cleaned = marker_pattern.sub("", line)
        processed_lines.append(cleaned)

    seen_tokens = set()
    reasons = []

    for line_idx, line in enumerate(processed_lines):
        # Find all T1 ∪ T2 tokens on this line, first position wins per token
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
            if tok in seen_tokens:
                continue

            seen_tokens.add(tok)
            suffix_start = pos + len(tok)

            if suffix_start >= len(line):
                reasons.append({
                    "check": "inline-gloss-first-mention",
                    "token": tok,
                    "line": line_idx + 1,
                    "detail": "{}: первое упоминание без скобочного кириллического глосса (строка {})".format(
                        tok, line_idx + 1),
                })
                continue

            rest = line[suffix_start:].lstrip(" ")
            if not rest:
                reasons.append({
                    "check": "inline-gloss-first-mention",
                    "token": tok,
                    "line": line_idx + 1,
                    "detail": "{}: первое упоминание без скобочного кириллического глосса (строка {})".format(
                        tok, line_idx + 1),
                })
                continue

            ch = rest[0]
            if not check_all._is_gloss_delim(ch):
                reasons.append({
                    "check": "inline-gloss-first-mention",
                    "token": tok,
                    "line": line_idx + 1,
                    "detail": "{}: первое упоминание без скобочного кириллического глосса (строка {})".format(
                        tok, line_idx + 1),
                })
                continue

            # Delimiter present — check Cyrillic at/after token position
            if not check_all._CYRILLIC_RE.search(line[pos:]):
                reasons.append({
                    "check": "inline-gloss-first-mention",
                    "token": tok,
                    "line": line_idx + 1,
                    "detail": "{}: первое упоминание без скобочного кириллического глосса (строка {})".format(
                        tok, line_idx + 1),
                })

    return reasons


# ── Main evaluate function ──────────────────────────────────────────

def evaluate_question(question_text, options):
    """Evaluate a question message against gate checks.

    Args:
        question_text: Question message text.
        options: List of option dicts with label only.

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

    # Fixed group order:
    #   1. Language: cyrillic-share
    #   2. Structure: operator-request → options-blank
    #   3. Terms: inline-gloss-first-mention
    reasons = []

    r = _check_cyrillic_share(composite_lines)
    if r:
        reasons.append(r)

    r = _check_operator_request(question_text)
    if r:
        reasons.append(r)

    o_reasons = _check_options_blank(question_text, options)
    reasons.extend(o_reasons)

    tg_reasons = _check_inline_gloss_first_mention(composite_lines)
    reasons.extend(tg_reasons)

    verdict = "PASS" if len(reasons) == 0 else "FAIL"
    return {"verdict": verdict, "reasons": reasons}


# ── CLI entry point ─────────────────────────────────────────────────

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
