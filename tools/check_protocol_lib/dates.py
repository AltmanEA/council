"""Date-token shape-validator helpers of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Bilingual shape-validator: both ISO ``YYYY-MM-DD`` and the
Russian long form ``D месяц YYYY г.`` are accepted; only genuinely
malformed date tokens flag.
"""
import calendar
import re

#: Russian month names in genitive form (full forms sufficient for the current
#: corpus; extended on demand when a new spelling actually appears — operator
#: Q3(a)). Ordered so the index doubles as the month number (1..12) for calendar
#: validation; the frozenset form is kept for membership/regex use.
_RU_MONTHS_ORDERED = (
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
)
_RU_MONTH_NAMES = frozenset(_RU_MONTHS_ORDERED)
#: ISO ``YYYY-MM-DD`` and Russian ``D месяц YYYY г.`` acceptance patterns for the
#: gated shape-validator (both forms valid; only genuinely malformed dates flag).
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_RU_DATE_RE = re.compile(
    r"^\d{1,2}\s+(" + "|".join(_RU_MONTHS_ORDERED) + r")\s+\d{4}\s*г\.?$"
)
#: Boundary-anchored *scanning* variants: used to pull date-shaped tokens out of
#: free-text annotations without mistaking IDs, ratios, versions or SHAs for dates
#: (``8K/40``, ``R1–R4``, ``SEL-V3-001``, ``6-vs-7``, ``sha256:…``, ``draft@…``).
_ISO_DATE_SCAN_RE = re.compile(r"(?<![\w-])(\d{4})-(\d{1,2})-(\d{1,2})(?![\w-])")
_RU_DATE_SCAN_RE = re.compile(
    r"(?<![\w])(\d{1,2})\s+(" + "|".join(_RU_MONTHS_ORDERED) + r")\s+(\d{4})"
    r"(?:\s*(?:г\.|года))?(?![\w])"
)


def _bad_iso_date_tokens(text: str) -> list:
    """Return ``[(token, reason), ...]`` for calendar-invalid ISO ``YYYY-MM-DD``
    tokens found inside ``text``. Valid ISO dates and non-date tokens yield
    nothing (this is a shape-validator, not an ISO-normaliser)."""
    out = []
    for mt in _ISO_DATE_SCAN_RE.finditer(text):
        y, mo, d = int(mt.group(1)), int(mt.group(2)), int(mt.group(3))
        if not 1 <= mo <= 12:
            out.append((mt.group(0), f"month {mo} out of range 1..12"))
        elif not 1 <= d <= calendar.monthrange(y, mo)[1]:
            out.append((mt.group(0),
                        f"day {d} invalid for month {mo} of {y}"))
    return out


def _bad_ru_date_tokens(text: str) -> list:
    """Return ``[(token, reason), ...]`` for calendar-invalid Russian long-form
    ``D месяц YYYY [г.]`` tokens found inside ``text``. The optional ``г.``/``года``
    suffix is accepted; the month word (full genitive form) supplies the month
    number, and only a day that cannot occur in that month/year flags."""
    out = []
    for mt in _RU_DATE_SCAN_RE.finditer(text):
        d = int(mt.group(1))
        mon = mt.group(2)
        y = int(mt.group(3))
        mo = _RU_MONTHS_ORDERED.index(mon) + 1
        if not 1 <= d <= calendar.monthrange(y, mo)[1]:
            out.append((mt.group(0), f"day {d} invalid for {mon} {y}"))
    return out