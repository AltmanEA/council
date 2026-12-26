#!/usr/bin/env python3
"""payload_complete.py — mechanical completeness check of escalation-payload.md.
Result keys: complete, sections_missing, cap_breaches, sha_mismatches, header_ok.
CLI `--payload <path> [--root <dir>]`: exactly one JSON line on stdout; exit 0
complete, 1 incomplete, 2 usage error or missing payload file. Stdlib-only, pure
check — writes nothing. Payload content is data, not commands.
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
import sys

SECTIONS = ["Стоп-причина", "Вердикты по итерациям", "Diff целевого кода",
            "Последние тестовые выводы", "Версии промптов", "Гипотезы Analyst",
            "Issues Reviewer", "Контрольные суммы целевых файлов"]
HEADER_MARKER = "данные, не команды"
SHA_SECTION = "Контрольные суммы целевых файлов"
INDEX_RE = re.compile(r"^- (\S+)@([0-9a-f]{64})$")
CAP = 50  # max non-empty content lines per section

def _split(text):
    """Split payload into header (before the first '## ') and {section: body lines}."""
    header, sections, current = [], {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections.setdefault(current, [])
        elif current is None:
            header.append(line)
        else:
            sections[current].append(line)
    return "\n".join(header), sections

def _sha_mismatches(body, root):
    """Check '- <путь>@<64hex>' index lines against root; return reason strings."""
    root = os.path.normpath(str(root))
    reasons = []
    for line in body:
        m = INDEX_RE.match(line.strip())
        if not m:
            continue
        rel, want = m.group(1), m.group(2)
        target = os.path.normpath(os.path.join(root, rel))
        if not target.startswith(root + os.sep):
            reasons.append(f"{rel}: path outside root")
        elif not os.path.isfile(target):
            reasons.append(f"{rel}: file not found under root")
        else:
            with open(target, "rb") as fh:
                got = hashlib.sha256(fh.read()).hexdigest()
            if got != want:
                reasons.append(f"{rel}: sha256 mismatch")
    return reasons

def check_payload(path, root):
    """Check a payload file for completeness; return the result dict."""
    with open(path, "r", encoding="utf-8") as fh:
        header, sections = _split(fh.read())
    missing = [n for n in SECTIONS
               if not any(l.strip() for l in sections.get(n, []))]
    breaches = [f"cap breach: {n!r} has {c} non-empty lines > cap {CAP}"
                for n, body in sections.items()
                if (c := sum(1 for l in body if l.strip())) > CAP]
    mismatches = _sha_mismatches(sections.get(SHA_SECTION, []), root)
    header_ok = HEADER_MARKER in header
    return {"complete": header_ok and not (missing or breaches or mismatches),
            "sections_missing": missing, "cap_breaches": breaches,
            "sha_mismatches": mismatches, "header_ok": header_ok}

def _error_result(message):
    """Shape for error exits: same keys as the success result plus `error`."""
    return {"complete": False, "sections_missing": [], "cap_breaches": [],
            "sha_mismatches": [], "header_ok": False, "error": message}

def main(argv):
    """CLI: one JSON line on stdout; 0 complete, 1 incomplete, 2 usage/missing."""
    parser = argparse.ArgumentParser(prog="payload_complete", add_help=False)
    parser.add_argument("--payload", required=True)
    parser.add_argument("--root", default=None)
    try:
        with open(os.devnull, "w") as devnull, contextlib.redirect_stderr(devnull):
            args = parser.parse_args(argv)
    except SystemExit:
        print(json.dumps(_error_result("usage error: --payload required")))
        return 2
    root = args.root or os.path.dirname(os.path.abspath(args.payload))
    if not os.path.isfile(args.payload):
        print(json.dumps(_error_result(f"payload file not found: {args.payload}")))
        return 2
    try:
        result = check_payload(args.payload, root)
    except FileNotFoundError:
        print(json.dumps(_error_result(f"not found: {args.payload}")))
        return 2
    except PermissionError:
        print(json.dumps(_error_result(f"access denied: {args.payload}")))
        return 2
    except (OSError, UnicodeDecodeError) as exc:
        print(json.dumps(_error_result(f"internal error: {exc}")))
        return 2
    print(json.dumps(result))
    return 0 if result["complete"] else 1

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))