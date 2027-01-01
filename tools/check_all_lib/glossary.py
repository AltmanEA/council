"""Glossary parser of the check-all module (rule-3 support surface).

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Regex and parsing logic copied verbatim from the pre-split
monolith.
"""
import re

_GLOSSARY_TERM_RE = re.compile(
    r"^(?:[^\S\n]*)\*\*(.+?)\*\*\s+\((.+?)\)", re.DOTALL,
)


def parse_glossary(path: str) -> dict[str, str]:
    """Parse the glossary markdown file and return a {key: value} mapping.

    Parses lines matching the pattern ``**English term** (Кириллица) …`` and
    extracts *English term* → first Cyrillic term from parentheses (splitting on
    commas).  Subsequent parenthetical content is discarded — only the primary
    Cyrillic equivalent is kept.

    Returns an empty dict when the file does not exist or parsing fails.
    Keys are lower-cased; values are the bare Cyrillic term.
    """
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except Exception:
        return {}

    result: dict[str, str] = {}
    for line in lines:
        m = _GLOSSARY_TERM_RE.match(line.rstrip("\n").rstrip("\r"))
        if not m:
            continue
        eng_term = m.group(1).strip()
        full_paren = m.group(2).strip()
        # Take only the primary Cyrillic term (before comma/space separator)
        ru_val = full_paren.split(",")[0].strip()
        if eng_term and ru_val:
            result[eng_term.lower()] = ru_val

    return result