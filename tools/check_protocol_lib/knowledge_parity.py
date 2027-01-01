"""knowledge-parity advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  Advisory knowledge facet↔manifest parity + web trail/queue
(medium/low; consensus ``sess-v5-role-knowledge-acquisition`` T4 P1/P2/
cross-role and ``sess-v5-role-knowledge-web-acquisition`` §5 W1/W2).
Never-gating; no finding is high. Broken data silently skipped — never
raises.  Exact predicates, messages and finding order copied verbatim
from the pre-split monolith.
"""
import datetime
import os
import re

from .finding import _finding

#: Facet token in a role manifest row: any ``name.md`` word, backticks optional.
#: Role dirs frozen by A4 — hardcoded ``knowledge/*`` scan, no config.
_KNOW_FACET_TOK_RE = re.compile(r"([\w.-]+\.md)")


def _kp_read(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError):
        return None


def _kp_role_facets(kbase):
    """(roles, facets, tok_rows, tok_roles) for every role dir under knowledge/."""
    roles = sorted(d for d in os.listdir(kbase)
                   if os.path.isdir(os.path.join(kbase, d)))
    facets: dict[str, list] = {}
    tok_rows: dict[str, list] = {}
    tok_roles: dict[str, list] = {}  # token -> listing roles (first per role only)
    for role in roles:
        try:
            entries = sorted(os.listdir(os.path.join(kbase, role)))
        except OSError:
            continue
        facets[role] = [n for n in entries if n.endswith(".md") and n != "index.md"]
        rows, listed = [], set()
        for line in (_kp_read(os.path.join(kbase, role, "index.md")) or "").splitlines():
            s = line.strip()
            if not s.startswith("|") or re.match(r"^\|[\s:|-]+\|$", s):
                continue  # non-table line / separator |---|---|
            toks = {t for t in _KNOW_FACET_TOK_RE.findall(s) if t != "index.md"}
            rows.append((toks, s.lower()))
            for t in toks - listed:
                tok_roles.setdefault(t, []).append(role)
                listed.add(t)
        tok_rows[role] = rows
    return roles, facets, tok_rows, tok_roles


def _kp_dangling_findings(tok_roles, all_facets):
    """P2 dangling: token matches no facet file anywhere under knowledge/."""
    findings = []
    for tok, owners in sorted(tok_roles.items()):
        if tok not in all_facets:
            findings.append(_finding(
                "knowledge-manifest-dangling", "medium",
                f"knowledge/{owners[0]}/index.md".replace(os.sep, "/"),
                f"manifest token `{tok}` matches no file under knowledge/"))
    return findings


def _kp_facet_finding(role, name, tok_roles, tok_rows, emitted_cross, kbase):
    """One finding (or None) for a facet file: crossrole (once per file,
    suppresses P1), else orphan (unlisted), else W1 web-trail check."""
    rel = f"knowledge/{role}/{name}".replace(os.sep, "/")
    mentioning = tok_roles.get(name, [])
    others = [r for r in mentioning if r != role]
    if others:  # crossrole: one finding per file; suppresses P1
        if name in emitted_cross:
            return None
        emitted_cross.add(name)
        return _finding(
            "knowledge-facet-crossrole", "medium", rel,
            f"facet referenced by other role manifest(s) "
            f"({', '.join(sorted(others))}); move the row to its owner")
    if not mentioning:
        return _finding(
            "knowledge-facet-orphan", "medium", rel,
            "facet file is listed in no role manifest — add a row or remove it")
    if any(name in toks and ("веб" in lw or "web" in lw)
           for toks, lw in tok_rows[role]):
        # W1: own manifest's row marks channel веб/web → trail required.
        body = _kp_read(os.path.join(kbase, role, name))  # None: dangling
        ok = body is not None and any(
            l.lstrip().startswith("источник:") and "http" in l
            and "«" in l and "»" in l for l in body.splitlines())
        if not ok:
            return _finding(
                "knowledge-web-trail-missing", "medium", rel,
                "channel marked веб/web but the facet lacks an "
                "`источник:` line with http URL and «quoted citation»")
    return None


def _kp_live_dates(qtext):
    """W2: live web-queue rows — (iso, date) pairs, unparseable dates silent."""
    live_dates: list[tuple[str, object]] = []
    for line in qtext.splitlines():
        s = line.lstrip("-* \t").lower()
        m = re.match(r"^(\d{4}-\d{2}-\d{2})\s·", s)
        if not m or any(w in s for w in ("потреблено", "закрыто", "отменено")):
            continue
        try:
            day = datetime.date.fromisoformat(m.group(1))
        except ValueError:
            continue  # unparseable date → not live (silent)
        live_dates.append((m.group(1), day))
    return live_dates


def _kp_webqueue_findings(live_dates, ref):
    """W2: live-row jam (>10) and age (>30 days vs *today*)."""
    findings = []
    if len(live_dates) > 10:
        findings.append(_finding(
            "knowledge-webqueue-jam", "low", "knowledge/web-queue.md",
            f"{len(live_dates)} live queue rows (>10) — drain or close items"))
    for iso, day in live_dates:
        if (ref - day).days > 30:
            findings.append(_finding(
                "knowledge-webqueue-aged", "low", "knowledge/web-queue.md",
                f"live queue row dated {iso} is {(ref - day).days} days old"))
    return findings


def check_knowledge_parity(root: str, today=None) -> list:
    """Advisory MEDIUM/LOW: knowledge facet↔manifest parity + web trail/queue.

    Consensus basis: ``sess-v5-role-knowledge-acquisition`` (T4 P1/P2/cross-
    role) and ``sess-v5-role-knowledge-web-acquisition`` (§5 W1/W2). Never-
    gating; no finding is high. Broken data silently skipped — never raises.
    """
    findings: list = []
    kbase = os.path.join(root, "knowledge")
    if not os.path.isdir(kbase):
        return []
    roles, facets, tok_rows, tok_roles = _kp_role_facets(kbase)
    all_facets = set().union(*facets.values()) if facets else set()
    findings.extend(_kp_dangling_findings(tok_roles, all_facets))
    emitted_cross: set[str] = set()
    for role in roles:
        for name in facets.get(role, []):
            f = _kp_facet_finding(role, name, tok_roles, tok_rows,
                                  emitted_cross, kbase)
            if f is not None:
                findings.append(f)
    qtext = _kp_read(os.path.join(kbase, "web-queue.md")) or ""
    ref = today if isinstance(today, datetime.date) else datetime.date.today()
    findings.extend(_kp_webqueue_findings(_kp_live_dates(qtext), ref))
    return findings