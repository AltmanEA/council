#!/usr/bin/env bash
# components/install.d/20-docassist.sh — DocAssistent section (wheel in a
# dedicated .council/venv; host python world NEVER touched — Architect
# directive, consensus D3.3; operator decision 2026-12-21: dedicated venv
# over pipx, Maximum simplicity + full ownership inside .council).
# Section interface: install_section_docassist / verify_section_docassist /
# rollback_section_docassist.  Orchestrator supplies SCRIPT_DIR, TARGET_ABS
# and already gate-verified vendor↔bundle.lock when the lock is present.

# Managed python location (world 2 of the uninstall contract).
COUNCIL_VENV="$TARGET_ABS/.council/venv"

# Resolve the venv interpreter across platform layouts: POSIX puts it at
# bin/python, Windows venv at Scripts/python.exe.  Prints the path, or
# nothing when the venv (or its interpreter) is absent.
_council_venv_python() {
  if [[ -x "$COUNCIL_VENV/bin/python" ]]; then
    echo "$COUNCIL_VENV/bin/python"
  elif [[ -x "$COUNCIL_VENV/Scripts/python.exe" ]]; then
    echo "$COUNCIL_VENV/Scripts/python.exe"
  fi
}

install_section_docassist() {
  if [[ ! -f "$SCRIPT_DIR/bundle.lock" ]]; then
    echo "  [section docassist] SKIPPED — no bundle.lock (framework-only install)"
    return 0
  fi
  local lock_get WHEEL WHEEL_SHA STASH="$TARGET_ABS/.council-rollback-docassist"
  lock_get() { grep "^$2=" "$1" 2>/dev/null | head -n1 | cut -d= -f2-; }
  WHEEL=$(lock_get "$SCRIPT_DIR/bundle.lock" council_docs_docassist_wheel)
  WHEEL_SHA=$(lock_get "$SCRIPT_DIR/bundle.lock" council_docs_docassist_wheel_sha256)
  if [[ -z "$WHEEL" || ! -f "$SCRIPT_DIR/vendor/wheels/$WHEEL" ]]; then
    echo "  [section docassist] FATAL: lock wheel $WHEEL not in vendor/wheels/" >&2
    return 1
  fi
  # Defensive re-check (orchestrator gate is primary; cheap for one file).
  local ACT
  ACT=$(sha256sum < "$SCRIPT_DIR/vendor/wheels/$WHEEL" | cut -d' ' -f1)
  if [[ "$ACT" != "$WHEEL_SHA" ]]; then
    echo "  [section docassist] FATAL: wheel sha256 mismatch ($ACT)" >&2
    return 1
  fi

  # Rollback snapshot of the existing venv OUTSIDE .council (same pattern as
  # the council section: a copy inside would recurse).
  rm -rf "$STASH"
  if [[ -d "$COUNCIL_VENV" ]]; then
    mkdir -p "$STASH"
    tar -C "$TARGET_ABS/.council" -cf "$STASH/venv.tar" venv 2>/dev/null \
      || { rm -rf "$STASH"; echo "  WARNING: [section docassist] rollback snapshot failed"; }
  fi

  local VPY
  VPY=$(_council_venv_python)
  if [[ -z "$VPY" ]]; then
    mkdir -p "$TARGET_ABS/.council"
    python3 -m venv "$COUNCIL_VENV" \
      || { echo "  [section docassist] FATAL: python3 -m venv failed" >&2; return 1; }
    VPY=$(_council_venv_python)
    if [[ -z "$VPY" ]]; then
      echo "  [section docassist] FATAL: venv interpreter missing after python3 -m venv" >&2
      return 1
    fi
  fi
  mkdir -p "$TARGET_ABS/.council/.install"
  # Offline, no deps (wheel is dependency-free), force-reinstall ⇒ re-run and
  # update are idempotent (D3.2: re-run IS the recovery path).
  "$VPY" -m pip install --no-index --no-deps --force-reinstall \
    "$SCRIPT_DIR/vendor/wheels/$WHEEL" \
    >"$TARGET_ABS/.council/.install/docassist-pip.log" 2>&1 \
    || { echo "  [section docassist] FATAL: pip install failed (see .council/.install/docassist-pip.log)" >&2; return 1; }
  lock_get "$SCRIPT_DIR/bundle.lock" council_docs_tag \
    > "$TARGET_ABS/.council/.install/docassist.version"
  echo "  [section docassist] wheel $WHEEL installed into .council/venv (offline)"
  return 0
}

verify_section_docassist() {
  [[ -f "$SCRIPT_DIR/bundle.lock" ]] || return 0   # skipped section verifies trivially
  local VPY
  VPY=$(_council_venv_python)
  if [[ -z "$VPY" ]]; then
    echo "  [section docassist] verify FAILED — .council/venv python interpreter missing" >&2
    return 1
  fi
  if ! "$VPY" -c "import docassist" >/dev/null 2>&1; then
    echo "  [section docassist] verify FAILED — import docassist failed" >&2
    return 1
  fi
  return 0
}

rollback_section_docassist() {
  local STASH="$TARGET_ABS/.council-rollback-docassist"
  if [[ -f "$STASH/venv.tar" ]]; then
    rm -rf "$COUNCIL_VENV"
    tar -C "$TARGET_ABS/.council" -xf "$STASH/venv.tar"
    echo "  [section docassist] rolled back venv from snapshot"
  else
    rm -rf "$COUNCIL_VENV"
    echo "  [section docassist] removed partial .council/venv (no prior venv)"
  fi
  rm -rf "$STASH"
}