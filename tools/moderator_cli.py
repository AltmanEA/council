#!/usr/bin/env python3
"""Moderator CLI — argparse-based entry point for Moderator orchestration.

Usage::

    python3 -m tools.moderator_cli [global-options] <subcommand> [args]

Subcommands:
    init            Create a new session (manifest + session.started event).
    record-phase    Complete a phase and update manifest.
    phase4          Run consensus check on role-status JSON and print result.
    status          Print current session projection.
    recover         Crash-recovery — never raises, always exit 0.

Exit codes:
    0  Success / handled verdict (including recover even when failed).
    1  Handled failure — error message printed to stderr, no traceback.
    2  Usage error — argparse automatically exits 2 on bad arguments.

Imports: stdlib + ``moderator.*`` only. No subprocess, socket, http, or get_model.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time as _time_module

# -- path wiring so ``import moderator.*`` resolves regardless of cwd ----------
_tool_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.dirname(_tool_dir)
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)

from moderator.orchestrator.runtime import Moderator


def _compute_default_root() -> str:
    """Return sessions/ under repo root (sibling of tools/)."""
    return os.path.join(_repo_root, "sessions")


def _print_footer(store, duration_ms: float):
    """Print the footer-cost line with the three required keys."""
    events = store.read_events_list() or []
    touchpoints = sum(
        1 for e in events if e.get("event_type") == "escalation.opened"
    )
    # replays: count phase-changed events whose phase_id was already seen
    seen_phases = set()
    replays = 0
    for e in events:
        if e.get("event_type") == "session.phase-changed":
            pid = e.get("phase_id")
            if pid is not None:
                if pid in seen_phases:
                    replays += 1
                seen_phases.add(pid)

    payload = {
        "phase4_duration_ms": float(duration_ms),
        "touchpoints": int(touchpoints),
        "replays": int(replays),
    }
    print("footer-cost: " + json.dumps(payload, separators=(",", ":")), flush=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="moderator_cli",
        description="Moderator CLI — orchestrate council sessions.",
    )
    parser.add_argument(
        "--root",
        default=_compute_default_root(),
        help="Session root directory (default: sessions/ next to tools/).",
    )
    parser.add_argument(
        "--session", required=True,
        help="Session ID (directory name under --root).",
    )
    parser.add_argument(
        "--clock",
        default=None,
        help="Fixed ISO timestamp string used as the monotonic clock.",
    )

    subparsers = parser.add_subparsers(dest="subcommand")

    # ── init ────────────────────────────────────────────────────────────
    p_init = subparsers.add_parser("init", help="Create a new session.")
    p_init.add_argument("--mode", default="session", help="Session mode.")
    p_init.add_argument(
        "--roles", default="architect,security,designer",
        help="Comma-separated list of role slugs.",
    )
    p_init.add_argument(
        "--budget", type=int, default=3,
        help="Consensus retry budget.",
    )

    # ── record-phase ────────────────────────────────────────────────────
    p_rp = subparsers.add_parser("record-phase", help="Complete a phase.")
    p_rp.add_argument("--phase", type=int, required=True, help="Phase number.")
    p_rp.add_argument("--status", default="complete", help="Phase status.")
    p_rp.add_argument(
        "--artifact", action="append", default=None,
        help="Artifact path (repeatable).",
    )

    # ── phase4 ──────────────────────────────────────────────────────────
    p_p4 = subparsers.add_parser("phase4", help="Run consensus check.")
    p_p4.add_argument(
        "--statuses", required=True,
        help="Path to JSON file with role-status list.",
    )

    # ── status ──────────────────────────────────────────────────────────
    subparsers.add_parser("status", help="Print session projection.")

    # ── recover ─────────────────────────────────────────────────────────
    subparsers.add_parser("recover", help="Crash-recovery.")

    try:
        args = parser.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2

    if args.subcommand is None:
        parser.print_usage(sys.stderr)
        print("error: subcommand required", file=sys.stderr)
        return 2

    # Normalize root to an absolute path so the persistence pre-flight
    # (/proc/mounts longest-prefix match) resolves the correct mount entry
    # for relative --root values (live-smoke defect, cycle 5).
    args.root = os.path.abspath(args.root)

    t_start = _time_module.perf_counter()
    store = None

    try:
        clock_fn = None
        if args.clock is not None:
            clock_fn = lambda c=args.clock: c

        from moderator.persistence.session import SessionStore
        store = SessionStore(args.root, args.session, clock=clock_fn)

        # For subcommands other than init and recover, the session directory
        # must exist; missing-dir => handled error (no traceback).
        if args.subcommand not in ("init", "recover"):
            session_dir = os.path.join(args.root, args.session)
            if not os.path.isdir(session_dir):
                print(
                    f"error: session directory not found: {session_dir}",
                    file=sys.stderr,
                )
                return 1

        handler_name = args.subcommand
        if handler_name == "init":
            _do_init(args, store)
        elif handler_name == "record-phase":
            _do_record_phase(args, store)
        elif handler_name == "phase4":
            _do_phase4(args, store)
        elif handler_name == "status":
            _do_status(args, store)
        elif handler_name == "recover":
            _do_recover(args, store)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        if store is not None:
            duration_ms = _time_module.perf_counter() - t_start
            _print_footer(store, duration_ms)
        return 1

    duration_ms = _time_module.perf_counter() - t_start
    _print_footer(store, duration_ms)
    return 0


def _do_init(args, store):
    active_roles = [r.strip() for r in args.roles.split(",")] if args.roles else []
    mode = args.mode or "session"
    budget = args.budget if args.budget is not None else 3
    manifest_data = {
        "session_id": args.session,
        "mode": mode,
        "current_phase": 1,
        "phase_state": "active",
        "no_consensus_budget": budget,
        "active_roles": active_roles,
        "pending_operator_action": None,
    }
    store.create_session(manifest_data)
    # Emit session.started event (create_session creates the dir & manifest,
    # but does NOT write events.jsonl; the test checks for it).
    store.emit({
        "event_type": "session.started",
        "actor": {"kind": "system", "id": "cli"},
        "severity": "info",
        "payload": {},
    })


def _do_record_phase(args, store):
    phase_num = args.phase
    status_val = args.status or "complete"
    artifact_list = list(args.artifact) if args.artifact else []
    sid = args.session

    phase_data = {
        "phase_id": phase_num,
        "status": status_val,
        "artifacts": artifact_list,
    }
    complete_phase_events = [{
        "event_id": f"evt-{sid}-rp-{phase_num}",
        "event_type": "session.phase-changed",
        "actor": {"kind": "system", "id": "cli"},
        "severity": "info",
        "payload": {},
        "phase_id": phase_num,
        "session_id": sid,
    }]
    store.complete_phase(phase_data, complete_phase_events)


def _do_phase4(args, store):
    try:
        with open(args.statuses, "r", encoding="utf-8") as fh:
            statuses = json.load(fh)
    except Exception:
        raise

    manifest = store.read_manifest() or {}
    core_roles = manifest.get("active_roles", [])
    if not core_roles:
        core_roles = ["architect", "security", "designer"]
    clock_fn = getattr(store, "_clock", lambda: "2026-01-01T00:00:00+00:00")
    moderator = Moderator(store, core_roles=core_roles, clock=clock_fn)
    result = moderator.check_consensus(statuses)
    print("phase4-result: " + json.dumps(result, separators=(",", ":")))


def _do_status(args, store):
    manifest = store.read_manifest() or {}
    core_roles = manifest.get("active_roles", [])
    clock_fn = getattr(store, "_clock", lambda: "2026-01-01T00:00:00+00:00")
    moderator = Moderator(store, core_roles=core_roles, clock=clock_fn)
    proj = moderator.status()
    print("status: " + json.dumps(proj, separators=(",", ":")))


def _do_recover(args, store):
    manifest = store.read_manifest() or {}
    core_roles = manifest.get("active_roles", [])
    clock_fn = getattr(store, "_clock", lambda: "2026-01-01T00:00:00+00:00")
    moderator = Moderator(store, core_roles=core_roles, clock=clock_fn)
    result = moderator.recover()
    # RecoveryResult uses __slots__; build dict manually.
    rr = {
        "failed": bool(getattr(result, "failed", False)),
        "manifest_ok": bool(getattr(result, "manifest_ok", True)),
        "resume_phase": int(getattr(result, "resume_phase", 0)),
        "discarded_tmp": int(getattr(result, "discarded_tmp", 0)),
    }
    print("recover: " + json.dumps(rr, separators=(",", ":")))


if __name__ == "__main__":
    sys.exit(main())
