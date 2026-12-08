#!/usr/bin/env python3
"""Question-gate core: deterministic layer for operator-message validation."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_all  # noqa: E402 — canonical gloss constants

MIN_CYRILLIC_SHARE = 0.55

# ── Whitelist patterns for latin-words (length-preserving space-mask) ─
# These are replaced with spaces BEFORE latin-word extraction.
_WHITELIST_PATTERNS = [
    r"https?://\S+",                          # URLs
    r"[a-z]+\(\d+\)\.",                       # Man-p refs like flock(2).  (with trailing period)
    r"[a-z]+\(\d+\)",                         # Man-p refs without period
    r"[a-z]+/[a-z][A-Za-z0-9_-]*",           # Git refs origin/master, sess-doc/foo …
    r"\b[0-9a-f]{40}\b",                       # SHA-1 hashes (40 hex chars)
    r"sha256:[0-9a-f]{4,}",                    # sha256:<hash> references
    r"(?:sess|BLG)-[A-Za-z0-9][A-Za-z0-9-]*", # T1 identifiers
    r"(?:evt|impl-run)-[A-Za-z0-9][-A-Za-z0-9_]*",  # event / impl-run IDs
    r"\b[A-Z][A-Z0-9]{3,}\b",                 # T2 acronyms (WALG …) — 4+ caps ONLY
    r"\b\d{1,3}(?:\.\d{1,3}){3}\b",           # IPv4
    r"\bv?\d+\.\d+(?:\.[A-Za-z0-9.-]+)?\b",   # Version numbers v1.2.3 etc.
    r"[A-Za-z_][A-Za-z0-9_]*=\S*",            # NAME=value (env-style)
    r"SEL-I-\d+",                               # Identifier IDs (SEL-I-1, SEL-I-42…)
    r"[a-z][a-z0-9]*(?:_[a-z0-9]+)+",           # snake_case code identifiers (evaluate_question)
    r"[a-z][a-z0-9]+(?:\.[a-z][a-z0-9]+)+",     # dotted identifiers (tool.execute.before); single-char segments (e.g.) stay flagged
    r"[a-z]+(?:-[a-z0-9]+)+",                   # kebab-case identifiers (terms-block); also frees hyphenated English (well-known) — accepted limitation, judge covers (judge-terms/judge-clarity)
    r"\b(?=[0-9a-f]{7,40}\b)(?=[0-9a-f]*[0-9])(?=[0-9a-f]*[a-f])[0-9a-f]+\b",  # short commit hashes (1923adf) — digits AND letters required
    r"\b(?:tools|tests)/",                       # D8: single repo directory paths tools/, tests/ (trailing slash required, so free words «tools»/«tests» stay flagged)
]
_WHITELIST_COMPILED = [re.compile(p) for p in _WHITELIST_PATTERNS]

# Free tokens exempted from latin-words flagging (case-insensitive).
# These are NOT exempt from inline-gloss / glossary-terms checks.
_LATIN_WHITELIST_TOKENS = frozenset({
    "pass", "fail", "ok", "cli", "api", "json", "url",
    "http", "https", "stdin", "stdout", "stderr",
    "readme", "wip", "tdd", "mcp", "llm",
})

#: Latin word token regex: starts with letter, rest alphanumeric / allowed specials.
_LATEX_TOKEN_RE = re.compile(
    r"(?<![A-Za-z])([A-Za-z][A-Za-z0-9+#._\-']*)(?![A-Za-z])")

#: Characters stripped from the right edge of a raw token before reporting.
_LATIN_STRIP = frozenset(".,;:!?\"" + chr(8217) + "`*_)]~^-—\u2013")


def _strip_trailing_punct(token):
    """Strip trailing punctuation chars that belong to surrounding prose."""
    while token and token[-1] in _LATIN_STRIP:
        token = token[:-1]
    return token


# ── Gloss-decoration set (chars between token and delimiter) ─
_DECO_CHARS_ASCIIPUNCT = frozenset('*_`"\u2014\u2013 \u00bb\u00ab')
_DECO_CHARS_OTHER = frozenset(chr(39) + chr(171) + chr(187))
_DECO_CHARS = _DECO_CHARS_ASCIIPUNCT | _DECO_CHARS_OTHER


def _is_deco(ch):
    """True when ch is a decoration character between token and potential gloss."""
    return ch in _DECO_CHARS


def _check_gloss_for_token(line, pos, token_text):
    """Return True if there's a Cyrillic gloss immediately after *token_text* at position *pos*.

    Skips decoration characters (*_`"'>) then expects a gloss-delimiter char
    (_is_gloss_delim or dash) and Cyrillic within a short window.
    """
    j = pos + len(token_text)
    # Skip decoration chars
    while j < len(line):
        ch = line[j]
        if _is_deco(ch):
            j += 1
            continue
        break
    # j now at first non-deco char after token (or at end of line)
    if j >= len(line):
        return False
    ch = line[j]
    if not check_all._is_gloss_delim(ch):
        # Dash counts as delimiter too (e.g. "WALG — журнал")
        if ch not in ('\u2014', '\u2015', '-', '\u2013'):
            return False
    # Find Cyrillic after j
    remaining = line[j:]
    cyr_match = check_all._CYRILLIC_RE.search(remaining[:80])
    return bool(cyr_match)


# ── Calques blacklist (by base root, containment match) ─────────────
_CALQUE_BASES: dict[str, str] = {
    "коммит": "калька «коммит»: замените на «зафиксировать изменения»",
    "пуш": "калька «пуш»: замените на «отправить» или «push в репозиторий»",
    "скип": "калька «скип»: замените на «пропустить»",
    "фолбэк": "калька «фолбэк»: замените на «резервный вариант» или «fallback»",
    "мердж": "калька «мердж»: замените на «объединить»",
    "баг": "калька «баг»: замените на «ошибка»",
    "фич": "калька «фича/фичу» и т.д.: замените на «возможность» или «функциональность»",
    "кэш": "калька «кэш»: замените на «кэшируемая память»",
    "пул": "калька «пул»: замените на «набор» или «pool запросов»",
    "тред": "калька «тред»: замените на «ветку обсуждения»",
    "дебаг": "калька «дебаг»: замените на «отладка»",
    "рантайм": "калька «рантайм»: замените на «среда выполнения»",
    "деплой": "калька «деплой»: замените на «развернуть»",
    "ревью": "калька «ревью»: замените на «обзор» или «рецензия»",
}
_CALQUE_ROOTS_COMP = sorted(
    [(k, re.compile(re.escape(k), re.IGNORECASE), v) for k, v in _CALQUE_BASES.items()],
    key=lambda x: len(x[0]), reverse=True,
)

# Protected words whose prefixes must NOT trigger calque flagging.
# Real Russian words that merely contain a calque root as substring.
_CALQUE_GUARDS: frozenset[str] = frozenset(
    'пушист пушка пушок багаж пуловер пуля пулемёт популизм популярн скипидар'.split()
)

# ── Precompiled helpers ──────────────────────────────────────────────

_URL_RE = re.compile(r"https?://\S+")

# Operator-request marker family patterns (case-insensitive).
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


# ── Mask helper: replace matches with same-length spaces ────────────

def _mask_with_spaces(text, compiled_re):
    """Replace every match of compiled_re in *text* with spaces of the same length."""
    result = []
    last = 0
    for m in compiled_re.finditer(text):
        result.append(' ' * (m.start() - last))
        result.append(' ' * (m.end() - m.start()))
        last = m.end()
    result.append(text[last:])
    return ''.join(result)


def _mask_whitelist(text):
    """Length-preserving space-mask of every whitelisted pattern."""
    for wp in _WHITELIST_COMPILED:
        text = _mask_with_spaces(text, wp)
    return text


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
            clean_line = line
            for bt_s, bt_e in backtick_regions:
                clean_line = clean_line[:bt_s] + ' ' * (bt_e - bt_s) + clean_line[bt_e:]
            for pat in _OPER_REQ_COMPILED:
                for bm in pat.finditer(clean_line):
                    marker_only_in_bt = False
                    break
            if marker_only_in_bt:
                continue

        # Strip leading decor: # * [ and whitespace, multi-pass
        decorated = raw_stripped.lstrip("#* \t[")
        decorated = decorated.lstrip("#* \t[")
        if not decorated:
            continue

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
    """Find the first declaration line whose body contains norm_lbl as a substring."""
    for li, line in enumerate(lines):
        m = _NUMBERED_DECLARATION_RE.match(line)
        if m is None:
            continue
        body = line[m.end():]
        if norm_lbl and norm_lbl in _normalize_for_label(body):
            return li
    return None


def _get_segment_lines(question_text, norm_lbl):
    """Get the lines belonging to the segment for an option identified by its label."""
    lines = question_text.splitlines()
    decl_idx = _find_decl_index(lines, norm_lbl)
    if decl_idx is None:
        return None
    next_idx = len(lines)
    for li in range(decl_idx + 1, len(lines)):
        if _NUMBERED_DECLARATION_RE.match(lines[li]):
            next_idx = li
            break
    return lines[decl_idx:next_idx]


def _extract_pros_minus(segment_text):
    """Extract Плюсы and Минусы content from segment text."""
    result = {"plus": None, "minus": None}
    plus_matches = []
    minus_matches = []

    for li, line in enumerate(segment_text.splitlines()):
        for m in _LABEL_PLUS_RE.finditer(line):
            plus_matches.append((li, m))
        for m in _LABEL_MINUS_RE.finditer(line):
            minus_matches.append((li, m))

    if not plus_matches and not minus_matches:
        return result

    # Try pairing plus+minus on the same line (compact form)
    for pli, pm in plus_matches:
        for mli, mm in minus_matches:
            if pli == mli:
                plus_raw = line[pm.end():mm.start()].strip().rstrip(".").strip()
                minus_raw = line[mm.end():].strip().rstrip(".")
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

    valid_labels = {}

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

    _check_recommend(reasons, question_text, valid_labels)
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

    if recommend_number not in valid_labels:
        reasons.append({
            "check": "options-blank",
            "option": "recommend",
            "detail": "«Рекомендую» ссылается на несуществующий вариант {}".format(recommend_number),
        })
        return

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
    """Check that each unique T1/T2 token is glossed on its FIRST appearance."""
    processed_lines = []
    marker_pattern = re.compile(
        r"(?i)\[?[Aa][Ww][Aa][Ii][Tt][Ii][Nn][Gg]\s+[Oo][Pp][Ee][Rr][Aa][Tt][Oo][Rr]\s+[Aa][Cc][Tt][Ii][Oo][Nn]\]?")

    for line in composite_lines:
        cleaned = marker_pattern.sub("", line)
        processed_lines.append(cleaned)

    seen_tokens = set()
    reasons = []

    for line_idx, line in enumerate(processed_lines):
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

            if not check_all._CYRILLIC_RE.search(line[pos:]):
                reasons.append({
                    "check": "inline-gloss-first-mention",
                    "token": tok,
                    "line": line_idx + 1,
                    "detail": "{}: первое упоминание без скобочного кириллического глосса (строка {})".format(
                        tok, line_idx + 1),
                })

    return reasons


# ── Check: latin-words (Л1) ────────────────────────────────────────

def _check_latin_words(composite_lines):
    """Find free Latin words not covered by gloss or whitelist. Returns list of reason dicts.

    Algorithm (per oracle reference):
      1. For each line, length-preserving-space-mask all whitelist patterns.
      2. Find Latin word tokens in the masked text.
      3. Strip trailing punctuation from each raw token BEFORE any comparison.
      4. If cleaned token length < 3 → skip.
      5. Dedup per lowercased cleaned token across all lines (first mention wins).
      6. Check gloss decoration at original line position — if glossed, skip.
      7. Every reason carries keys: check, token, line, detail, hint.
    """
    seen_tokens = set()  # cleaned lowercased tokens already processed
    reasons = []

    for line_idx, line in enumerate(composite_lines):
        # Step 1: mask whitelisted patterns with spaces (same length)
        masked = _mask_whitelist(line)

        # Step 2: find Latin word tokens in masked text
        for m in _LATEX_TOKEN_RE.finditer(masked):
            raw_tok = m.group(1)

            # Step 3: strip trailing punctuation early so dedup works across forms
            clean_tok = _strip_trailing_punct(raw_tok)
            clean_lower = clean_tok.lower()

            # Step 4: filter short tokens before any processing
            if len(clean_tok) < 3:
                continue

            # Step 5: exempt whitelisted tokens from latin-words check
            if clean_lower in _LATIN_WHITELIST_TOKENS:
                continue

            # Step 6: dedup by cleaned token (handles gate. -> gate normalization)
            if clean_lower in seen_tokens:
                continue

            # Step 6: gloss decoration check
            if _check_gloss_for_token(line, m.start(), raw_tok):
                # Token is glossed -> do NOT report, mark as seen
                seen_tokens.add(clean_lower)
                continue

            seen_tokens.add(clean_lower)
            reasons.append({
                "check": "latin-words",
                "token": clean_tok,
                "line": line_idx + 1,
                "hint": f"Рассмотрите использование русского термина с глоссом при первом упоминании",
                "detail": f"свободное латинское слово «{clean_tok}» без кириллического глосса при первом упоминании (строка {line_idx + 1})",
            })

    return reasons


# ── Check: calques (Л2) ───────────────────────────────────────────

def _check_calques(composite_lines):
    """Find Russian calque words from the blacklist by root-containment.

    Uses long-first sorting of roots so that longer exact matches win.
    Checks against _CALQUE_GUARDS so common Russian words (багаж, пушка…)
    don't fire false positives when they merely contain a calque root.
    If a single full word triggers multiple roots, keeps only the longest one.
    Each reason carries keys: check, token (the matched root), line, hint, detail.
    """
    def _word_starts_with_guard(word_lower, guard_set):
        """True if *word_lower* starts with any guard prefix."""
        for guard in guard_set:
            if word_lower.startswith(guard):
                return True
        return False

    # Collect all (root, matched_text, start_pos, end_pos, orig_form, line_idx) per root
    found: dict[str, tuple[str, int, str]] = {}  # root -> (orig_match_text, line_num, hint)

    for line_idx, line in enumerate(composite_lines):
        lower_line = line.lower()

        # Find all full-word boundaries and collect best match per word
        # Word boundary extraction via isalnum scan
        i = 0
        while i < len(line):
            if not line[i].isalnum():
                i += 1
                continue
            # Found start of word
            j = i
            while j < len(line) and line[j].isalnum():
                j += 1
            full_word = line[i:j]
            fw_lower = full_word.lower()

            # Guard filter
            if _word_starts_with_guard(fw_lower, _CALQUE_GUARDS):
                i = j
                continue

            # Find ALL roots that match inside this word; pick the longest
            best_root_len = 0
            best_root = ''
            best_hint = ''
            best_inner_start = 0  # position of inner match within full_word
            for root, root_re, hint in _CALQUE_ROOTS_COMP:
                inner_m = root_re.search(fw_lower)
                if inner_m:
                    rlen = inner_m.end() - inner_m.start()
                    if rlen > best_root_len:
                        best_root_len = rlen
                        best_root = root
                        best_hint = hint
                        best_inner_start = inner_m.start()

            if best_root_len > 0:
                orig_matched = line[i + best_inner_start:i + best_inner_start + best_root_len]
                if best_root not in found or best_root_len > len(found[best_root][0]):
                    found[best_root] = (orig_matched, line_idx + 1, best_hint)

            i = j

    reasons = []
    for root, (orig_form, line_num, hint) in sorted(found.items()):
        reasons.append({
            "check": "calques",
            "token": orig_form,
            "line": line_num,
            "hint": hint,
            "detail": hint,
        })

    return reasons


# ── Check: glossary-terms (Л3) ─────────────────────────────────────

_glossary_cache: dict[str, dict[str, str]] = {}


def _check_glossary_terms(composite_lines):
    """Find English glossary terms used without Cyrillic gloss on first mention.

    Applies the same gloss-decoration predicate as latin-words (#2): skips
    decoration chars, checks delimiter + Cyrillic presence.

    Keys: check, token, line, hint, detail.
    """
    # Load glossary from known path relative to the tools directory
    import os as _os
    try:
        _path = _os.path.join(
            _os.path.dirname(_os.path.abspath(__file__)),
            "..", "docs", "spec", "glossary", "index.md")
    except Exception:
        _path = ""

    if _path not in _glossary_cache:
        _glossary_cache[_path] = check_all.parse_glossary(_path)

    glossary = _glossary_cache.get(_path, {})
    if not glossary:
        return []

    seen_terms = set()  # already reported (first-mention only, case-insensitive)
    reasons = []

    for line_idx, line in enumerate(composite_lines):
        for eng_lower, ru_equiv in glossary.items():
            if eng_lower in seen_terms:
                continue
            # Case-insensitive search for the English term in the line
            pattern = re.compile(re.escape(eng_lower), re.IGNORECASE)
            for m in pattern.finditer(line):
                token_match_text = m.group()
                if _check_gloss_for_token(line, m.start(), token_match_text):
                    # Glossed on this occurrence — still need to flag
                    # if there was an earlier un-glossed occurrence on an earlier line.
                    # But since we skip entire term if glossed here AND term not yet seen,
                    # we must still check whether the gloss predicate passes.
                    # If it does pass, the term IS glossed at first mention → don't report.
                    seen_terms.add(eng_lower)
                    break

                seen_terms.add(eng_lower)
                reasons.append({
                    "check": "glossary-terms",
                    "token": m.group(),
                    "line": line_idx + 1,
                    "hint": ru_equiv,
                    "detail": f"термин «{m.group()}» использован без кириллического глосса (строка {line_idx + 1}). По-русски: {ru_equiv}",
                })
                break  # Only first match per term per line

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

    # Fixed group order (per spec):
    #   1. Language: cyrillic-share → latin-words → calques → glossary-terms
    #   2. Structure: operator-request → options-blank
    #   3. Terms: inline-gloss-first-mention
    reasons = []

    r = _check_cyrillic_share(composite_lines)
    if r:
        reasons.append(r)

    reasons.extend(_check_latin_words(composite_lines))
    reasons.extend(_check_calques(composite_lines))
    reasons.extend(_check_glossary_terms(composite_lines))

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

# Protected words whose prefixes must NOT trigger calque flagging.
# These are real Russian words that merely contain calque roots as substring.
