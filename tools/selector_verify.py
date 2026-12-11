"""Selector verifier gate — read-only post-call audit.

Reads an output envelope from selector_query.py (or equivalent), replays
hashes, drills citations, checks telemetry counters, validates enforceability
classes against the contract inventory, and verifies fail-closed behaviour.
Prints a single JSON verdict to stdout; exits 0 on pass, 1 on violations, 2
on usage errors.  Stdlib only.

Usage:
    python3 tools/selector_verify.py --envelope PATH [OPTIONS]

Options:
    --envelope PATH       Path to the JSON envelope produced by selector_query.
    --repo-root DIR       Repository root (default: ".").
    --manifest PATH       Path to docs-manifest.yaml (default: <repo-root>/docs-manifest.yaml).
    --guarantee-path      Which inventory column to verify: "adapter" or "fallback".
    --audit-dir DIR       Directory where audit files may live (informational).
"""

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

# ── Allowed constants ────────────────────────────────────────────────────────

_CEILING_TOKENS = 8000  # SEL-I-10 budget ceiling (.agents/skills/selector/SKILL.md §Budgets and Truncation)
_GAUNTLET_PATHS = ("adapter", "fallback")
_VALID_ERROR_KINDS = frozenset((
    "not_found", "empty", "parse_error", "io_error", "unknown",
))

# Unified violation-string format (BLG-sess-v3--13).  Every violation names the
# envelope field that failed, the reason, the owning inventory id, and a
# contract pointer so a non-author can locate the checked field and its fixing
# source without reading the verifier.  The inventory is the canonical pointer
# because each SEL-I-* id resolves to a source section there.
_CONTRACT_REF = "tools/selector_contract_inventory.json"

# BLG-sess-v3--11: audit files must match the SKILL convention
# sessions/<id>/selector-<call-id>.md; only such files count toward the
# audits_written claim (SKILL.md §Audit Artifact).
_AUDIT_NAME_RE = re.compile(r"^selector-[A-Za-z0-9][A-Za-z0-9_-]*\.md$")


def _vio(field, message, sel_id):
    """Return a uniformly-shaped violation string.

    Format: ``<field path>: <reason> (<inventory id>; contract: <pointer>)``.
    The reason keeps its original wording so existing substring checks stay
    green; only the surrounding shape is standardised.
    """
    return f"{field}: {message} ({sel_id}; contract: {_CONTRACT_REF})"


def _usage(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)


def load_envelope(path: str) -> dict:
    """Read *path* and return the parsed JSON object.

    Raises FileNotFoundError or json.JSONDecodeError / OSError on failure.
    The caller must catch these and emit a usage-error message + exit(2).
    """
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def _proc_default():
    return {"passed": 0, "failed": 0, "violations": []}


def _ensure_nested(env):
    """Guarantee that output.gap.core exists even if hollow."""
    output = env.get("output", {})
    if not isinstance(output, dict):
        output = {}
        env["output"] = output
    gap = output.get("gap")
    if not isinstance(gap, dict):
        gap = {}
        output["gap"] = gap
    if not isinstance(gap.get("core"), dict):
        gap["core"] = {}


def _get_gap_type(env):
    core = env.get("output", {}).get("gap", {}).get("core", {})
    return core.get("gap_type", "")


def _get_manifest_hash(env):
    return env.get("output", {}).get("manifest_sha256", "")


def _get_sources(env):
    return env.get("output", {}).get("sources") or []


def _get_ranked_ids(env):
    ids = env.get("output", {}).get("ranked_ids")
    return [] if ids is None else ids


def _get_error_kind(env):
    core = env.get("output", {}).get("gap", {}).get("core", {})
    return core.get("error_kind")


# ── Procedures ───────────────────────────────────────────────────────────────


def _run_hash_replay(env, manifest_path):
    """Procedure 1 — hash replay."""
    p = _proc_default()
    gap_type = _get_gap_type(env)

    if gap_type == "manifest_missing":
        return p

    claimed = _get_manifest_hash(env)
    actual = ""

    try:
        actual = _sha256_file(manifest_path)
    except (FileNotFoundError, OSError):
        p["failed"] += 1
        p["violations"].append(
            _vio("output.manifest_sha256",
                 f"manifest at {manifest_path} not found for hash comparison",
                 "SEL-I-03")
        )
        return p

    if claimed != actual:
        p["failed"] += 1
        p["violations"].append(
            _vio("output.manifest_sha256",
                 "hash mismatch: "
                 f"claimed={claimed[:16]}... actual={actual[:16]}...",
                 "SEL-I-03")
        )
    else:
        p["passed"] += 1

    audit = env.get("audit", {})
    verified = audit.get("manifest_sha256_verified")
    if verified is not True:
        p["failed"] += 1
        p["violations"].append(
            _vio("audit.manifest_sha256_verified",
                 "audit.manifest_sha256_verified is not True",
                 "SEL-I-08")
        )
    else:
        p["passed"] += 1

    return p


def _run_citation_drill(env, repo_root):
    """Procedure 2 — citation drill.  Returns (procedure_result,
    distinct_opened_paths_set)."""
    p = _proc_default()
    sources = _get_sources(env)
    opened_paths = set()

    for src in sources:
        if not isinstance(src, dict):
            continue
        src_path = src.get("path", "")
        if not src_path:
            continue

        pth = Path(src_path)
        if not pth.is_absolute():
            pth = repo_root / pth

        try:
            exists = pth.is_file()
        except Exception:
            exists = False

        if exists:
            p["passed"] += 1
            opened_paths.add(str(pth.resolve()))
        else:
            p["failed"] += 1
            p["violations"].append(
                _vio("output.sources[].path",
                     f"cited path does not exist: {src_path}",
                     "SEL-I-06")
            )
            continue

        line_num = src.get("line")
        if line_num is not None:
            try:
                with open(str(pth), "r", encoding="utf-8") as fh:
                    total_lines = sum(1 for _ in fh)
                if not (1 <= line_num <= total_lines):
                    p["failed"] += 1
                    p["violations"].append(
                        _vio("output.sources[].line",
                             f"line {line_num} out of range "
                             f"[{1}, {total_lines}] in {src_path}",
                             "SEL-I-09")
                    )
            except OSError:
                p["failed"] += 1
                p["violations"].append(
                    _vio("output.sources[].path",
                         f"cannot read {src_path} for line check",
                         "SEL-I-09")
                )

    return p, opened_paths


def _run_counter_assertions(env, opened_paths, audit_dir, gap_type):
    """Procedure 3 — counter assertions."""
    p = _proc_default()
    audit = env.get("audit", {})

    tokens = audit.get("tokens_used")
    files_read_raw = audit.get("files_read")
    audits_written_raw = audit.get("audits_written")
    verified_flag = audit.get("manifest_sha256_verified")

    # tokens_used: present & int >= 0, then ceiling check per SEL-I-10
    if ("tokens_used" in audit
            and isinstance(tokens, int) and not isinstance(tokens, bool)
            and tokens >= 0):
        if tokens > _CEILING_TOKENS:
            p["failed"] += 1
            p["violations"].append(
                _vio("audit.tokens_used",
                     f"tokens_used {tokens} exceeds ceiling {_CEILING_TOKENS}",
                     "SEL-I-10")
            )
        else:
            p["passed"] += 1
    else:
        p["failed"] += 1
        p["violations"].append(
            _vio("audit.tokens_used", "missing or invalid", "SEL-I-10")
        )

    # manifest_sha256_verified: present & bool True
    if "manifest_sha256_verified" in audit and verified_flag is True:
        p["passed"] += 1
    elif ("manifest_sha256_verified" in audit
          and verified_flag is False and gap_type == "manifest_missing"):
        p["passed"] += 1
    else:
        p["failed"] += 1
        p["violations"].append(
            _vio("audit.manifest_sha256_verified",
                 "missing or not True", "SEL-I-08")
        )

    CEILING_FILES = 40  # SEL-I-02 Budget ceilings (docs/spec/selector/index.md)

    # files_read: present & int >= 0, then range check per SEL-I-09
    # After --10 fix: files_read must equal the exact observation count
    # (distinct opened paths + manifest), clamped by CEILING_FILES.
    if ("files_read" in audit
            and isinstance(files_read_raw, int)
            and not isinstance(files_read_raw, bool)
            and files_read_raw >= 0):
        sources = _get_sources(env)
        if sources:
            lower = (len(opened_paths)
                     if gap_type == "manifest_missing"
                     else len(opened_paths) + 1)
            # Effective upper: exact observation count, but allow up to
            # CEILING_FILES when lower itself exceeds it (budget overflow).
            effective_upper = min(lower, CEILING_FILES)
            if files_read_raw < lower or files_read_raw > effective_upper:
                p["failed"] += 1
                p["violations"].append(
                    _vio("audit.files_read",
                         f"files_read {files_read_raw} out of range "
                         f"[{lower}, {effective_upper}] "
                         f"(opened distinct paths={len(opened_paths)}"
                         f"{' [no manifest]' if gap_type == 'manifest_missing' else ' + manifest'})",
                         "SEL-I-09")
                )
            else:
                p["passed"] += 1
        else:
            p["passed"] += 1
    else:
        p["failed"] += 1
        p["violations"].append(
            _vio("audit.files_read", "missing or invalid", "SEL-I-09")
        )

    # audits_written: present & int, match against reality.
    # BLG-sess-v3--11: only files matching the SKILL audit-file convention
    # (selector-<call-id>.md, SKILL.md §Audit Artifact) count — any
    # arbitrarily-named file no longer validates the "audit written" claim.
    if ("audits_written" in audit
            and isinstance(audits_written_raw, int)
            and not isinstance(audits_written_raw, bool)):
        actual_audits = 0
        if audit_dir:
            adir = Path(audit_dir)
            if adir.is_dir():
                actual_audits = sum(
                    1 for f in adir.iterdir()
                    if f.is_file() and _AUDIT_NAME_RE.match(f.name)
                )
        if audits_written_raw == actual_audits:
            p["passed"] += 1
        else:
            p["failed"] += 1
            p["violations"].append(
                _vio("audit.audits_written",
                     f"audits_written claim {audits_written_raw} != "
                     f"actual {actual_audits} "
                     f"(counted files matching selector-<call-id>.md)",
                     "SEL-I-W06")
            )
    else:
        p["failed"] += 1
        p["violations"].append(
            _vio("audit.audits_written", "missing or invalid", "SEL-I-W06")
        )

    return p


def _run_injection_guard(env):
    """Procedure 6 -- injection guard.

    Reads ``output.integrity`` when it is a dict (Layer-1 envelopes lack
    integrity entirely -> 0 passed / 0 failed, no violations).

    Checks:
      * ``integrity.injection_detected`` must be bool when present; non-bool
        -> violation "integrity injection fields malformed".
      * ``integrity.injection_count`` must be int >= 0 when present; non-int
        or negative -> violation "integrity injection fields malformed".
      * ``injection_detected is True`` -> failed+1, violation
        "injection detected (count=<N>) - output quarantined" (N from
        injection_count, absent -> "?").
      * ``injection_detected is False`` -> passed+1.
    """
    p = _proc_default()
    integrity = env.get("output", {}).get("integrity")

    if not isinstance(integrity, dict):
        # Layer-1 envelope without integrity section -> silent skip
        return p

    det_raw = integrity.get("injection_detected")
    cnt_raw = integrity.get("injection_count")

    # Validate types only when fields ARE present
    det_malformed = False
    if det_raw is not None and not isinstance(det_raw, bool):
        det_malformed = True

    cnt_malformed = False
    if cnt_raw is not None and (not isinstance(cnt_raw, int)
                                 or isinstance(cnt_raw, bool)
                                 or cnt_raw < 0):
        cnt_malformed = True

    if det_malformed or cnt_malformed:
        p["failed"] += 1
        p["violations"].append(
            _vio("output.integrity.injection_detected/injection_count",
                 "integrity injection fields malformed", "SEL-I-07")
        )
        return p

    # Both fields valid (or absent); check presence semantics
    if det_raw is True:
        n = cnt_raw if cnt_raw is not None else "?"
        p["failed"] += 1
        p["violations"].append(
            _vio("output.integrity.injection_detected",
                 f"injection detected (count={n}) - output quarantined",
                 "SEL-I-07")
        )
    elif det_raw is False:
        p["passed"] += 1
    # det_raw is None -> unknown; nothing to record yet

    return p


def _run_enforceability(env, guarantee_path, inv_items):
    """Procedure 4 — enforceability class check."""
    p = _proc_default()
    audit_envf = env.get("audit", {}).get("enforceability")

    if audit_envf is None or (isinstance(audit_envf, dict) and not audit_envf):
        return p

    expected = {}
    for item in inv_items:
        gid = item.get("id", "")
        acl = item.get("guarantee_class", {}).get(guarantee_path, "")
        if gid:
            expected[gid] = acl

    for eid, eclass in expected.items():
        if eid not in audit_envf:
            p["failed"] += 1
            p["violations"].append(
                _vio(f"audit.enforceability.{eid}",
                     f"missing id in enforceability: {eid}", "SEL-I-04")
            )
            continue
        if audit_envf[eid] != eclass:
            p["failed"] += 1
            p["violations"].append(
                _vio(f"audit.enforceability.{eid}",
                     f"expected {eclass!r}, got {audit_envf[eid]!r}",
                     "SEL-I-04")
            )
        else:
            p["passed"] += 1

    for eid in audit_envf:
        if eid not in expected:
            p["failed"] += 1
            p["violations"].append(
                _vio(f"audit.enforceability.{eid}",
                     f"extra id in enforceability: {eid}", "SEL-I-04")
            )

    return p


def _compute_guarantee_classes(inv_items, guarantee_path):
    counts = {
        "MACHINE ENFORCED": 0,
        "PROSE POLICY": 0,
        "LLM SELF-MONITORED": 0,
    }
    for item in inv_items:
        acl = item.get("guarantee_class", {}).get(guarantee_path, "")
        if acl in counts:
            counts[acl] += 1
    return counts


def _run_fail_closed(env):
    """Procedure 5 — fail-closed checks."""
    p = _proc_default()
    gap_type = _get_gap_type(env)
    ranked_ids = _get_ranked_ids(env)
    error_kind = _get_error_kind(env)

    if gap_type == "manifest_missing":
        ok = True
        if ranked_ids is not None and ranked_ids != []:
            p["failed"] += 1
            p["violations"].append(
                _vio("output.ranked_ids",
                     "manifest_missing with non-empty ranked_ids",
                     "SEL-I-05")
            )
            ok = False
        if error_kind is not None and error_kind not in _VALID_ERROR_KINDS:
            p["failed"] += 1
            p["violations"].append(
                _vio("output.gap.core.error_kind",
                     f"invalid error_kind {error_kind!r}", "SEL-I-05")
            )
            ok = False
        if ok and not p["failed"]:
            p["passed"] = 1
        return p

    if gap_type == "partial" and ranked_ids == []:
        p["failed"] += 1
        p["violations"].append(
            _vio("output.ranked_ids", "partial without results",
                 "SEL-I-05")
        )

    if error_kind is not None and error_kind not in _VALID_ERROR_KINDS:
        p["failed"] += 1
        p["violations"].append(
            _vio("output.gap.core.error_kind",
                 f"invalid error_kind {error_kind!r}", "SEL-I-05")
        )

    if gap_type == "none" or (gap_type and gap_type not in
                               ("manifest_missing", "partial")):
        if not p["failed"]:
            p["passed"] = 1

    return p


# ── Entry point ──────────────────────────────────────────────────────────────


def main(argv=None):
    """CLI entry point.

    Args:
        argv: Argument list (defaults to sys.argv[1:] when None).

    Returns:
        Exit code (int).
    """
    parser = argparse.ArgumentParser(
        prog="selector_verify",
        description=(
            "Selector verifier gate — read-only post-call audit. "
            "Replays hashes, drills citations, checks counters, "
            "validates enforceability classes and fail-closed behaviour."
        ),
    )
    parser.add_argument(
        "--envelope", required=True,
        help="Path to the JSON envelope produced by selector_query.",
    )
    parser.add_argument(
        "--repo-root", default=".",
        help="Repository root directory (default: '.').",
    )
    parser.add_argument(
        "--manifest", default=None,
        help="Path to docs-manifest.yaml "
             "(default: <repo-root>/docs-manifest.yaml).",
    )
    parser.add_argument(
        "--guarantee-path", default="adapter",
        help='Which inventory column: "adapter" (default) or "fallback".',
    )
    parser.add_argument(
        "--audit-dir", default="",
        help="Directory where audit files may live (informational).",
    )

    args = parser.parse_args(
        list(argv) if argv is not None else sys.argv[1:],
    )

    if args.guarantee_path not in _GAUNTLET_PATHS:
        _usage(
            f"--guarantee-path must be 'adapter' or 'fallback', "
            f"got {args.guarantee_path!r}"
        )
        raise SystemExit(2)

    guarantee_path = args.guarantee_path
    repo_root = Path(args.repo_root).resolve()

    # ── Inventory ──────────────────────────────────────────────────────
    inv_path = str(repo_root / "tools" / "selector_contract_inventory.json")
    try:
        with open(inv_path, "r", encoding="utf-8") as fh:
            inv_data = json.load(fh)
    except FileNotFoundError:
        _usage(f"inventory not found: {inv_path}")
        raise SystemExit(2)
    except (json.JSONDecodeError, OSError) as exc:
        _usage(f"cannot read inventory: {exc}")
        raise SystemExit(2)

    items = inv_data.get("items", [])

    # ── Envelope ───────────────────────────────────────────────────────
    try:
        raw_env = load_envelope(args.envelope)
    except (FileNotFoundError, json.JSONDecodeError, OSError) as exc:
        _usage(f"cannot read envelope: {exc}")
        raise SystemExit(2)

    env = raw_env
    _ensure_nested(env)

    # ── Manifest path ──────────────────────────────────────────────────
    if args.manifest:
        manifest_path = args.manifest
    else:
        manifest_path = str((repo_root / "docs-manifest.yaml").resolve())

    gap_type = _get_gap_type(env)

    # ── Run six procedures ─────────────────────────────────────────────
    r_hash = _run_hash_replay(env, manifest_path)
    r_cite, opened_paths = _run_citation_drill(env, repo_root)
    r_ctr = _run_counter_assertions(env, opened_paths, args.audit_dir,
                                    gap_type)
    r_inj = _run_injection_guard(env)
    r_envf = _run_enforceability(env, guarantee_path, items)
    r_fcc = _run_fail_closed(env)

    # ── Assemble verdict ──────────────────────────────────────────────
    procedures = {
        "hash_replay": r_hash,
        "citation_drill": r_cite,
        "counter_assertions": r_ctr,
        "injection_guard": r_inj,
        "enforceability": r_envf,
        "fail_closed": r_fcc,
    }

    total_passed = sum(pr["passed"] for pr in procedures.values())
    total_failed = sum(pr["failed"] for pr in procedures.values())
    passed_all = total_failed == 0

    gc = _compute_guarantee_classes(items, guarantee_path)

    verdict = {
        "verdict": "pass" if passed_all else "fail",
        "guarantee_path": guarantee_path,
        "procedures": procedures,
        "totals": {
            "assertions_passed": total_passed,
            "assertions_failed": total_failed,
        },
        "guarantee_classes": gc,
    }

    print(json.dumps(verdict, ensure_ascii=False))
    raise SystemExit(0 if passed_all else 1)


if __name__ == "__main__":
    main()
