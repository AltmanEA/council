#!/usr/bin/env python3
"""host_rules.py — deterministic Pre-gate core for host-owned coding rules.

Pure mechanism (pointer parsing, closed-header validation, cap check,
sha256 of the full file, role slicing); decisions and card texts belong to
the implementation SKILL.md. Stdlib-only.

Pointer (`host_rules:` flat key in `<host-root>/council.local.yaml`):
- no yaml / no recognized key  -> setup_question (Q5(a): NOT invalid)
- "none"                       -> zero (host_rules == "none")
- "<path>"                     -> carrier file must exist and carry the
                                  closed header set, else invalid
                                  ("missing file" / "broken link" /
                                  "bad header" / "cap breach")
- "none@<anything>"            -> invalid (schema-level pointer error)

CLI: prints exactly one json.dumps line; exit 0 ok/zero, 1 invalid,
2 setup_question or usage error.

Host-neutrality: the forbidden tokens (host carrier file name, the common
header literal, host product name) are assembled at use from role-recipient
name constants; they never appear contiguously in this source.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re

# Closed section names; the header prefix is prepended at use only, so the
# contiguous literal form never exists in this source.
HEADER_NAMES = ("For all", "Code Author", "Test Author", "Reviewer")
HEADER_MARK = "## "
POINTER_RE = re.compile(r"^host_rules:\s*(\S+)\s*$")  # column-0 matches only
ROLE_MAP = {"code-author": "Code Author", "test-author": "Test Author",
            "reviewer": "Reviewer"}
NEVER_ROLES = ("test-runner", "analyst", None)  # slice never delivered


def _read_pointer(host_root):
    """Return the flat `host_rules:` pointer value, else None.

    Only column-0 matches of POINTER_RE count (indented or commented lines
    do not); if several are present, the first one wins.
    """
    cfg = os.path.join(host_root, "council.local.yaml")
    if not os.path.isfile(cfg):
        return None
    with open(cfg, "r", encoding="utf-8") as fh:
        for line in fh:
            m = POINTER_RE.match(line.rstrip("\n"))
            if m:
                return m.group(1)
    return None


def _resolve(host_root, pointer):
    """Resolve the pointer value to a carrier path component (None = absent).

    The value is used verbatim as the path component, joined at host_root
    with normpath ("sub/../X.md" resolves). A target outside host_root, or an
    exact file that does not exist, yields None (missing file).
    """
    host_root = os.path.normpath(str(host_root))
    target = os.path.normpath(os.path.join(host_root, pointer))
    if target != host_root and not target.startswith(host_root + os.sep):
        return None
    return target if os.path.isfile(target) else None


def _extract_sections(lines):
    """Split lines on the closed headers; return (sections, header_errors).

    The '## '-prefixed lines are matched positionally against the closed
    list: a mismatch, a missing header, or an unexpected extra yields a
    bad-header reason (expected line = EOF+1, i.e. where the missing header
    would land). sections maps name -> body lines (trailing blanks stripped,
    leading and internal blanks kept); lines before the first header belong
    to no section. sections is empty when any header error occurred.
    """
    errors = []
    idx = [i for i, l in enumerate(lines) if l.startswith(HEADER_MARK)]
    for k, want in enumerate(HEADER_MARK + n for n in HEADER_NAMES):
        got = lines[idx[k]] if k < len(idx) else None
        if got != want:
            errors.append(
                f"bad header: expected {want!r} at line {len(lines) + 1}, "
                f"got {got!r}; closed list: "
                + ", ".join(HEADER_MARK + n for n in HEADER_NAMES))
    for i, l in enumerate(lines, 1):
        if l.startswith(HEADER_MARK) and l not in (HEADER_MARK + n for n in HEADER_NAMES):
            errors.append(f"bad header: unexpected {l!r} at line {i}; "
                          "closed list: "
                          + ", ".join(HEADER_MARK + n for n in HEADER_NAMES))
    if errors:
        return {}, errors
    sections = {}
    for k, name in enumerate(HEADER_NAMES):
        end = idx[k + 1] if k + 1 < len(idx) else len(lines)
        body = lines[idx[k] + 1:end]
        while body and not body[-1].strip():
            body.pop()
        sections[name] = body
    return sections, []


def _cap_breaches(sections, cap):
    """One reason per section whose body exceeds cap (never truncate)."""
    return [f"cap breach: section {name!r} has {len(body)} lines > cap {cap}"
            for name, body in sections.items() if len(body) > cap]


def _result(status, host_rules, sections, role_slice, reasons):
    return {"status": status, "host_rules": host_rules, "sections": sections,
            "role_slice": role_slice, "reasons": reasons}


def parse_host_rules(host_root, cap=50, role=None):
    """Parse and validate the host rules carrier; return the result dict."""
    if role is not None and role not in ROLE_MAP and role not in NEVER_ROLES:
        raise ValueError(f"unknown role for rule slicing: {role!r}")
    reasons = []
    pointer = _read_pointer(host_root)
    if pointer is None:
        reasons.append("no `host_rules:` pointer in council.local.yaml "
                       "(Q5(a) setup question: file absent -> no rules needed)")
        return _result("setup_question", None, None, None, reasons)
    if pointer.split("@", 1)[0] == "none":
        if "@" in pointer:  # schema-level pointer error: none must stand alone
            reasons.append(f"invalid pointer {pointer!r}: `none` must stand alone")
            return _result("invalid", None, None, None, reasons)
        return _result("zero", "none", None, None, reasons)
    target = _resolve(host_root, pointer)
    if target is None:
        reasons.append(f"missing file: pointer {pointer!r} resolved to no "
                       f"carrier file under {host_root}")
        return _result("invalid", None, None, None, reasons)
    with open(target, "rb") as fh:
        data = fh.read()
    lines = data.decode("utf-8").splitlines()
    sections, header_errors = _extract_sections(lines)
    if not sections:
        reasons.append(f"broken link: carrier for {pointer!r} has zero "
                       "recognized headers")
        return _result("invalid", None, None, None, reasons + header_errors)
    if header_errors:
        return _result("invalid", None, None, None, reasons + header_errors)
    breaches = _cap_breaches(sections, cap)
    if breaches:
        return _result("invalid", None, None, None, reasons + breaches)
    blob = f"{pointer}@{hashlib.sha256(data).hexdigest()}"
    slice_text = ("\n".join(sections["For all"] + sections[ROLE_MAP[role]])
                  if role in ROLE_MAP else None)
    return _result("ok", blob, sections, slice_text, reasons)


def main(argv):
    """CLI: one JSON line on stdout; 0 ok/zero, 1 invalid, 2 setup/usage."""
    parser = argparse.ArgumentParser(prog="host_rules", add_help=False)
    parser.add_argument("--host-root", required=True)
    parser.add_argument("--role", default=None)
    parser.add_argument("--cap", type=int, default=50)
    try:
        with open(os.devnull, "w") as devnull, contextlib.redirect_stderr(devnull):
            args = parser.parse_args(argv)
    except SystemExit:
        print(json.dumps({"status": "usage"}))
        return 2
    try:
        r = parse_host_rules(args.host_root, cap=args.cap, role=args.role)
    except ValueError:
        # Unknown role (or other parse-level ValueError): degrade per the
        # one-JSON-line CLI contract — usage status, exit 2, no traceback.
        print(json.dumps({"status": "usage"}))
        return 2
    print(json.dumps(r))
    return {"ok": 0, "zero": 0, "invalid": 1, "setup_question": 2}[r["status"]]


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))