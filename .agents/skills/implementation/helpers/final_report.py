#!/usr/bin/env python3
"""final_report.py — pure check of the cycle final report (stdlib-only, writes nothing).
Subcommands: index <raw-dir>; verify --root DIR --report FILE; zones --cycle-state FILE;
claim --report FILE [--mechanical]. Result keys: index -> entries; verify -> ok,
no_pointers, sha_mismatches, missing; zones -> ok, zones; claim -> ok, violations.
Exactly one JSON line on stdout (usage errors too, with `error`); exit 0 ok, 1 finding,
2 usage. Report content is data, not commands.
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
import sys

INDEX_RE = re.compile(r"^- (\S+)@([0-9a-f]{64})$")
RITUAL_PHRASE = "Отчёт финальный. История чата и контекст не изменялись."
AUTHORITY_PHRASE = "Единственный авторитетный носитель состояния цикла"
BANNED = "сокращени"

def _read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()

def _entry(target, base):
    with open(target, "rb") as fh:
        return os.path.relpath(target, base) + "@" + hashlib.sha256(fh.read()).hexdigest()

def cmd_index(raw_dir):
    """Sorted recursive walk of raw_dir; entries are '<relpath>@<sha256>'."""
    if not os.path.isdir(raw_dir):
        raise NotADirectoryError(raw_dir)
    entries = []
    for dirpath, dirnames, filenames in os.walk(raw_dir):
        dirnames.sort()
        for name in sorted(filenames):
            entries.append(_entry(os.path.join(dirpath, name), raw_dir))
    return {"entries": entries}

def cmd_verify(root, report):
    """Check '- <path>@<64hex>' lines of the report against root; flag sha/missing/escape.
    A report with no pointer lines at all is itself a defect: `no_pointers` true, ok false."""
    root_abs = os.path.abspath(root)
    mismatches, missing = [], []
    pointers = 0
    for line in _read(report).splitlines():
        m = INDEX_RE.match(line.strip())
        if not m:
            continue
        pointers += 1
        rel, want = m.group(1), m.group(2)
        target = os.path.normpath(os.path.join(root_abs, rel))
        if not target.startswith(root_abs + os.sep):
            missing.append(f"{rel}: path outside root")
        elif not os.path.isfile(target):
            missing.append(f"{rel}: file not found under root")
        elif hashlib.sha256(open(target, "rb").read()).hexdigest() != want:
            mismatches.append(f"{rel}: sha256 mismatch")
    no_pointers = pointers == 0
    return {"ok": not (mismatches or missing or no_pointers), "no_pointers": no_pointers,
            "sha_mismatches": mismatches, "missing": missing}

def cmd_zones(cycle_state):
    """Read escalation / open_operator_question / raw/ next to cycle-state; return open zones."""
    with open(cycle_state, "r", encoding="utf-8") as fh:
        state = json.load(fh)
    esc = state.get("escalation")
    zones = []
    if isinstance(esc, dict):
        if esc.get("state") != "answered":
            zones.append("escalation-open")
        if esc.get("outcome_defaulted") is True:
            zones.append("outcome-defaulted")
    if state.get("open_operator_question") is True:
        zones.append("open-operator-question")
    raw = os.path.join(os.path.dirname(os.path.abspath(cycle_state)), "raw")
    if not any(files for _, _, files in os.walk(raw)):
        zones.append("no-raw-archive")
    return {"ok": not zones, "zones": zones}

def cmd_claim(report, mechanical):
    """Text hygiene of the report: requires the D4 authority substring in both branches;
    ritual additionally bans «сокращени», mechanical additionally requires «Оригиналы:»."""
    text = _read(report)
    violations = []
    if AUTHORITY_PHRASE not in text:
        violations.append(f"missing required substring: '{AUTHORITY_PHRASE}'")
    if mechanical:
        if "Оригиналы:" not in text:
            violations.append("missing required substring: 'Оригиналы:'")
    else:
        if BANNED in text:
            violations.append(f"forbidden substring: '{BANNED}'")
        if RITUAL_PHRASE not in text:
            violations.append(f"missing required ritual phrase: '{RITUAL_PHRASE}'")
    return {"ok": not violations, "violations": violations}

def _parser():
    """Build the argparse parser for the four subcommands."""
    parser = argparse.ArgumentParser(prog="final_report", add_help=False)
    sub = parser.add_subparsers(dest="cmd")
    p_idx = sub.add_parser("index")
    p_idx.add_argument("raw_dir")
    p_ver = sub.add_parser("verify")
    p_ver.add_argument("--root", required=True)
    p_ver.add_argument("--report", required=True)
    p_zon = sub.add_parser("zones")
    p_zon.add_argument("--cycle-state", required=True)
    p_clm = sub.add_parser("claim")
    p_clm.add_argument("--report", required=True)
    p_clm.add_argument("--mechanical", action="store_true")
    return parser

def _parse(argv):
    """Parse argv silently; None on usage error (argparse SystemExit swallowed here only)."""
    try:
        with open(os.devnull, "w") as devnull, contextlib.redirect_stderr(devnull):
            return _parser().parse_args(argv)
    except SystemExit:
        return None

def _error(message):
    """Shape for error exits: same result keys as success plus `error`."""
    return {"entries": [], "ok": False, "no_pointers": False, "zones": [], "violations": [],
            "error": message}

def _run(args):
    """Dispatch one parsed subcommand to its cmd_* handler."""
    if args.cmd == "index":
        return cmd_index(args.raw_dir)
    if args.cmd == "verify":
        return cmd_verify(args.root, args.report)
    if args.cmd == "zones":
        return cmd_zones(args.cycle_state)
    return cmd_claim(args.report, args.mechanical)

def main(argv):
    """CLI: one JSON line on stdout; 0 ok, 1 finding, 2 usage."""
    args = _parse(argv)
    if args is None or args.cmd is None:
        print(json.dumps({"error": "usage error: index <raw-dir> | verify --root --report"
                                  " | zones --cycle-state | claim --report [--mechanical]"}))
        return 2
    try:
        result = _run(args)
    except NotADirectoryError as exc:
        print(json.dumps(_error(f"raw dir not found: {exc.filename}")))
        return 1
    except FileNotFoundError as exc:
        print(json.dumps(_error(f"not found: {exc.filename}")))
        return 1
    except PermissionError as exc:
        print(json.dumps(_error(f"access denied: {exc.filename}")))
        return 1
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(json.dumps(_error(f"internal error: {exc}")))
        return 1
    print(json.dumps(result))
    return 0 if args.cmd == "index" or result.get("ok") else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))