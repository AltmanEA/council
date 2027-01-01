#!/usr/bin/env bash
set -euo pipefail
# install.sh — install or overlay the Council framework into a target directory.
#
# Usage:
#   bash install.sh --target <dir> [--mode init | overlay] [--project-name <name>] [--skip-deps-check] [--enable-telemetry]
#
# Modes:
#   init    — create a new directory, run git init if needed, install everything.
#   overlay — add Council into an existing project directory (skips existing files).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="init"
TARGET=""
PROJECT_NAME=""
SKIP_DEPS=0
ENABLE_TELEMETRY=0
COMPONENTS=""
UNINSTALL=0
FORCE_MANAGED=0

usage() {
  cat <<EOF
Usage: install.sh --target <dir> [options]

Options:
  --target <dir>           Destination directory (required)
  --mode init | overlay    Installation mode (default: init)
  --project-name <name>    Project identifier (default: basename of target)
  --skip-deps-check        Skip Python / PyYAML / git checks
  --enable-telemetry       Create telemetry config and directories
  --components=a,b,c           Only install these sections (default: all)
  --force-managed              Overwrite manually-edited managed host blocks (AGENTS.md)
  --uninstall                  Uninstall contract (three worlds), then exit

Examples:
  bash install.sh --target ../my-project --mode init --project-name my-project
  bash install.sh --target /path/to/existing --mode overlay --project-name existing
  bash install.sh --target ../my-project --mode init --project-name my-project --enable-telemetry
EOF
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)           TARGET="$2"; shift 2 ;;
    --mode)             MODE="$2"; shift 2 ;;
    --project-name)     PROJECT_NAME="$2"; shift 2 ;;
    --skip-deps-check)  SKIP_DEPS=1; shift ;;
    --enable-telemetry) ENABLE_TELEMETRY=1; shift ;;
    --components)
      COMPONENTS="$2"; shift 2 ;;
    --components=*)
      COMPONENTS="${1#*=}"; shift ;;
    --uninstall)
      UNINSTALL=1; shift ;;
    --force-managed)
      FORCE_MANAGED=1; shift ;;
    -h|--help) usage ;;
    *) echo "Unknown option: $1"; usage ;;
  esac
done

# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
[[ -z "$TARGET" ]] && { echo "ERROR: --target is required"; usage; }
[[ "$MODE" != "init" && "$MODE" != "overlay" ]] && { echo "ERROR: --mode must be init or overlay"; usage; }

# Resolve project name
if [[ -z "$PROJECT_NAME" ]]; then
  PROJECT_NAME="$(basename "$(cd "$TARGET" 2>/dev/null && pwd || echo "$TARGET")" 2>/dev/null || echo "project")"
fi

echo "========================================"
echo "Council Framework Installer"
echo "========================================"
DIST_VERSION="unknown"
[[ -f "$SCRIPT_DIR/version.txt" ]] && DIST_VERSION="$(cat "$SCRIPT_DIR/version.txt")"
echo "  Distribution     : council-dist $DIST_VERSION (Spec+Guide model)"
echo "  Target directory : $TARGET"
echo "  Mode             : $MODE"
echo "  Project name     : $PROJECT_NAME"
if [[ "$MODE" == "overlay" ]]; then
  echo ""
  echo "  NOTE: OVERLAY mode — existing files will NOT be overwritten."
  echo "        Files already present in the target are kept as-is."
fi
echo ""

# ---------------------------------------------------------------------------
# Hard precheck: core/ and templates/ must exist (defect fix — closes issue
# where install printed 'installed successfully' with core/ absent).
# ---------------------------------------------------------------------------
if [[ ! -d "$SCRIPT_DIR/core" ]]; then
  echo "FATAL: core/ directory is missing in the distribution."
  echo "       The archive is corrupted or incomplete."
  echo "       Re-extract the archive and try again."
  exit 1
fi
if [[ ! -d "$SCRIPT_DIR/templates" ]]; then
  echo "FATAL: templates/ directory is missing in the distribution."
  echo "       The archive is corrupted or incomplete."
  echo "       Re-extract the archive and try again."
  exit 1
fi

# ---------------------------------------------------------------------------
# Dependency checks
# ---------------------------------------------------------------------------
if [[ "$SKIP_DEPS" == "0" ]]; then
  echo "Checking dependencies ..."

  if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 is required (3.11+ recommended)."
    exit 1
  fi

  PY_MAJOR=$(python3 -c 'import sys; print(sys.version_info.major)' 2>/dev/null || echo 0)
  PY_MINOR=$(python3 -c 'import sys; print(sys.version_info.minor)' 2>/dev/null || echo 0)
  if [[ "$PY_MAJOR" -lt 3 || ( "$PY_MAJOR" -eq 3 && "$PY_MINOR" -lt 11 ) ]]; then
    echo "WARNING: Python 3.11+ recommended. Found: ${PY_MAJOR}.${PY_MINOR}"
  else
    echo "  Python: ${PY_MAJOR}.${PY_MINOR} ✓"
  fi

  if ! python3 -c "import yaml" 2>/dev/null; then
    echo "WARNING: PyYAML not installed. These Council tools will NOT work until it is installed:"
    echo "         .council/tools/check_protocol.py, .council/tools/check_docs.py, .council/tools/gen_manifest.py"
    echo "         Run: pip install pyyaml"
  else
    echo "  PyYAML: installed ✓"
  fi

  if ! command -v git &>/dev/null; then
    echo "WARNING: git not found. Git hooks will not be installed."
  else
    echo "  git: installed ✓"
  fi
fi

# ---------------------------------------------------------------------------
# Prepare target directory
# ---------------------------------------------------------------------------
mkdir -p "$TARGET"
cd "$TARGET"
TARGET_ABS="$(pwd)"

if [[ "$MODE" == "init" ]]; then
  if [[ ! -d ".git" ]]; then
    git init 2>/dev/null || echo "WARNING: git init failed (git not installed?)"
    echo "Initialized empty git repository"
  fi
else
  if [[ ! -d ".git" ]]; then
    echo "WARNING: Target is not a git repository."
    echo "         Recommend: git init && git add ."
  fi
fi

# ---------------------------------------------------------------------------
# UNINSTALL CONTRACT — three worlds (consensus sess-v4-dist-channel D3.3,
# acceptance A7): 1) config: managed entries removed from the host opencode
# config (foreign entries untouched — warn-not-overwrite); 2) python world:
# dedicated .council/venv removed (host .venv was never touched — D3.3);
# 3) .council → backup rename (NOT deleted).  Per-world failures are loud
# WARNINGs, never crash mid-world; exit 1 if any world failed.  --uninstall
# is orthogonal to --components: everything managed goes, in one pass.
# ---------------------------------------------------------------------------
if [[ "$UNINSTALL" == "1" ]]; then
  if [[ ! -d "$TARGET_ABS/.council" ]]; then
    echo "FATAL: nothing to uninstall — $TARGET_ABS/.council does not exist." >&2
    exit 1
  fi
  echo "Uninstalling Council from $TARGET_ABS (three worlds) ..."
  UN_OK=1

  # -- World 1: host config (managed entries only; the retired aside plugin
  #    registration is legacy cleanup — present only on pre-0′ hosts) ---------
  CFG=""
  [[ -f "$TARGET_ABS/opencode.jsonc" ]] && CFG="$TARGET_ABS/opencode.jsonc"
  [[ -z "$CFG" && -f "$TARGET_ABS/opencode.json" ]] && CFG="$TARGET_ABS/opencode.json"
  if [[ -n "$CFG" ]]; then
    OUT=$(python3 "$SCRIPT_DIR/components/lib/managed_jsonc.py" remove-plugin \
          "$CFG" "./.council/vendor/opencode-aside/plugin/aside" 2>&1) \
      || { echo "  WARNING: [uninstall] config: $OUT"; UN_OK=0; }
    [[ -n "$OUT" ]] && echo "  [uninstall] config: $OUT"
    # Strip OUR literal skills path (exact string only; foreign entries stay).
    python3 - "$CFG" <<'PYEOF' || echo "  WARNING: [uninstall] skills strip skipped (unparseable config?)"
import sys, json
path = sys.argv[1]
def strip_comments(text):
    out = []
    for line in text.splitlines():
        s, ins, esc, i = '', False, False, 0
        while i < len(line):
            c = line[i]
            if esc: s += c; esc = False; i += 1; continue
            if c == '\\' and ins: s += c; esc = True; i += 1; continue
            if c == '"': ins = not ins; s += c; i += 1; continue
            if not ins and c == '/' and i + 1 < len(line) and line[i+1] == '/': break
            s += c; i += 1
        out.append(s)
    return '\n'.join(out)
try:
    with open(path) as fh:
        data = json.loads(strip_comments(fh.read()))
except (OSError, ValueError):
    sys.exit(1)
if isinstance(data, dict) and isinstance(data.get('skills'), list):
    skills = [x for x in data['skills'] if x != './.council/skills']
    if len(skills) != len(data['skills']):
        data['skills'] = skills
        with open(path, 'w') as fh:
            fh.write(json.dumps(data, indent=2) + '\n')
        print('  [uninstall] config: removed ./.council/skills entry')
PYEOF
    echo "  [uninstall] config world done"
  else
    echo "  [uninstall] config: no opencode config present — nothing to remove"
  fi

  # Strip intact host-wiring managed blocks (AGENTS.md / README.md) BEFORE
  # .council is moved: council_wiring_uninstall compares against DIST_VERSION
  # or falls back to the persisted .council/managed-block.md render.  Edited
  # blocks are kept with a loud WARNING (test contract); never fatal here.
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/components/lib/managed_block.sh" \
    || echo "  WARNING: [wiring] managed_block.sh not loadable — skipped"
  if declare -f council_wiring_uninstall >/dev/null 2>&1; then
    council_wiring_uninstall \
      || echo "  WARNING: [uninstall] managed: block stripping failed"
  fi

  # -- World 2: python (dedicated venv — host python never touched) ---------
  rm -rf "$TARGET_ABS/.council/venv"
  rm -f  "$TARGET_ABS/.council/.install/docassist.version" \
         "$TARGET_ABS/.council/.install/docassist-pip.log" \
         "$TARGET_ABS/.council/.install/docassist.complete" \
         "$TARGET_ABS/.council/.install/docshome.complete" \
         "$TARGET_ABS/.council/.install/implhome.complete" \
         "$TARGET_ABS/.council/.install/aside.complete"  # legacy retired section
  echo "  [uninstall] python: .council/venv removed"

  # -- Section stashes (leftover rollback material) -------------------------
  rm -rf "$TARGET_ABS/.council-rollback" \
         "$TARGET_ABS/.council-rollback-docassist" \
         "$TARGET_ABS/.council-rollback-docshome" \
         "$TARGET_ABS/.council-rollback-implhome" \
         "$TARGET_ABS/.council-rollback-aside"  # legacy retired section

  # -- World 3: .council → backup (renamed, NOT deleted — D3.3) -------------
  BACKUP="$TARGET_ABS/.council.uninstalled-$(date +%s)"
  if mv "$TARGET_ABS/.council" "$BACKUP"; then
    echo "  [uninstall] .council moved to $BACKUP (backup, not deleted)"
  else
    echo "  WARNING: [uninstall] could not move .council to backup" >&2
    UN_OK=0
  fi

  echo "========================================"
  if [[ "$UN_OK" == "1" ]]; then
    echo "Uninstall complete — restore point: $BACKUP"
    exit 0
  else
    echo "Uninstall completed WITH WARNINGS — see above"
    exit 1
  fi
fi

# ---------------------------------------------------------------------------
# SECTION DISPATCH (consensus sess-v4-dist-channel D1/D3): components/install.d/
# NN-<name>.sh fragments define install_section_<name> / verify_section_<name> /
# rollback_section_<name>.  Completion markers under <target>/.council/.install/
# make re-runs idempotent (D3.2: re-run IS the recovery path).
# ---------------------------------------------------------------------------
INSTALL_D="$SCRIPT_DIR/components/install.d"
MARKER_DIR="$TARGET_ABS/.council/.install"

# Fail-closed bundle verification (D3.1) BEFORE any section: when the
# distribution carries bundle.lock, every vendored artifact must match its
# lock entry — an ERROR, never a warning (the sidecar is not proof of
# authenticity by itself; integrity first).
if [[ -f "$SCRIPT_DIR/bundle.lock" ]]; then
  echo "Verifying vendored bundle against bundle.lock ..."
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/components/lib/bundle_verify.sh"
  if ! verify_bundle_against_lock "$SCRIPT_DIR/bundle.lock" "$SCRIPT_DIR/vendor"; then
    exit 1
  fi
  echo "  [bundle] vendor hashes verified against bundle.lock"
fi

# Discover fragments
SECTIONS=()
for f in "$INSTALL_D"/[0-9][0-9]-*.sh; do
  [[ -e "$f" ]] || continue
  base=${f##*/}      # basename (shell-independent — SCRIPT_DIR may contain '.')
  base=${base%%.sh}  # strip .sh suffix
  base=${base#*[.-]} # strip NN- prefix → section name
  SECTIONS+=("$base")
done
if [[ ${#SECTIONS[@]} -eq 0 ]]; then
  echo "FATAL: no section fragments found in components/install.d/" >&2
  exit 1
fi

# --components selection (validate against discovered fragments)
if [[ -n "$COMPONENTS" ]]; then
  SELECTED=(${COMPONENTS//,/ })
  for s in "${SELECTED[@]}"; do
    found=0
    for avail in "${SECTIONS[@]}"; do [[ "$s" == "$avail" ]] && found=1; done
    if [[ "$found" -ne 1 ]]; then
      echo "ERROR: unknown component: $s (available: ${SECTIONS[*]})" >&2
      exit 1
    fi
  done
else
  SELECTED=("${SECTIONS[@]}")
fi

RAN_COUNCIL=0
for name in "${SELECTED[@]}"; do
  frag=""
  for f in "$INSTALL_D"/[0-9][0-9]-*.sh; do
    base=${f##*/}; base=${base%%.sh}; base=${base#*[.-]}
    [[ "$base" == "$name" ]] && frag="$f"
  done
  # shellcheck disable=SC1090
  source "$frag"
  marker="$MARKER_DIR/$name.complete"
  if [[ -f "$marker" ]] && verify_section_$name; then
    echo "  [section $name] complete (marker present, verify ok) — skipping"
    [[ "$name" == "council" ]] && RAN_COUNCIL=1
    continue
  elif [[ -f "$marker" ]]; then
    echo "  WARNING: [section $name] marker present but verify FAILED — reinstalling"
    rm -f "$marker"
  fi
  echo "Installing section: $name ..."
  if ! install_section_$name; then
    echo "FATAL: section $name failed — rolling back" >&2
    rollback_section_$name
    exit 1
  fi
  if ! verify_section_$name; then
    echo "FATAL: section $name failed verification — rolling back" >&2
    rollback_section_$name
    exit 1
  fi
  mkdir -p "$MARKER_DIR"
  echo "$name=$DIST_VERSION" > "$marker"
  echo "  [section $name] complete (verified)"
  [[ "$name" == "council" ]] && RAN_COUNCIL=1
done

# Host provenance record (D5): the lock the host currently runs.  update.sh
# compares and refreshes it; the uninstall contract leaves it in the backup.
# AFTER dispatch on purpose — the council section wipes .council on init.
if [[ -f "$SCRIPT_DIR/bundle.lock" ]]; then
  mkdir -p "$TARGET_ABS/.council"
  cp "$SCRIPT_DIR/bundle.lock" "$TARGET_ABS/.council/bundle.lock"
  echo "  [bundle] host lock written → .council/bundle.lock"
fi

# ---------------------------------------------------------------------------
# HOST WIRING (AI-3 / managed_block.sh): after sections + bundle lock, sync
# AGENTS.md managed block, README echo region, .gitignore managed block,
# pins.log, engine prune (AI-5) and council.yaml.  Only when the council
# section ran this pass (fresh OR marker-skip rerun) so docassist-only
# runs never touch host docs.  Every step is non-fatal: set -e must never
# abort install on a wiring hiccup.  FORCE_MANAGED (default 0) governs
# overwrite of manual edits.
# ---------------------------------------------------------------------------
if [[ "${RAN_COUNCIL:-0}" == 1 ]]; then
  echo ""
  echo "Syncing host wiring ..."
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/components/lib/managed_block.sh" || echo "  WARNING: [wiring] managed_block.sh not loadable — skipped"
  if declare -f council_agents_sync >/dev/null 2>&1; then
    [[ "$FORCE_MANAGED" == "1" ]] && export FORCE_MANAGED
    council_agents_sync        || echo "  WARNING: [wiring] AGENTS.md sync failed (non-fatal)"
    council_readme_sync        || echo "  WARNING: [wiring] README.md sync failed (non-fatal)"
    council_gitignore_sync     || echo "  WARNING: [wiring] .gitignore sync failed (non-fatal)"
    council_pins_log           || echo "  WARNING: [wiring] pins.log append failed (non-fatal)"
    council_engine_prune       || echo "  WARNING: [wiring] engine prune failed (non-fatal)"
    python3 "$SCRIPT_DIR/components/lib/gen_council_yaml.py" "$TARGET_ABS/.council" \
      || echo "  WARNING: [council.yaml] generation failed (non-fatal)"
  fi
fi

if [[ "${RAN_COUNCIL:-0}" == 1 ]]; then
  # ---------------------------------------------------------------------------
  # Disclosure (always printed, per OP-2 transparency)
  # ---------------------------------------------------------------------------
  echo ""
  echo "========================================"
  echo "Telemetry (opt-in diagnostics)"
  echo "========================================"
  echo ""
  echo "  Telemetry is OFF BY DEFAULT — nothing is collected"
  echo "  until you explicitly enable it with --enable-telemetry."
  echo ""
  echo "  When enabled, the following is collected:"
  echo "    - Error records (JSONL) written to .council/telemetry/diagnostics/"
  echo "    - Record count, categories, and directory size via --inspect"
  echo "    - Bundled export via --bundle (gzip-tar to stdout)"
  echo ""
  echo "  The following is NEVER collected or transmitted:"
  echo "    - Source code, environment variables, prompts"
  echo "    - API keys, tokens, credentials (redacted automatically)"
  echo "    - Any data is never transmitted — export is manual only"
  echo ""
  echo "  Opt-out: create .council/opt-out-telemetry to disable collection"
  echo "           even when enabled in telemetry.yml."
  echo ""
  echo "  Data stays on the host. No daemon, no network, no git hooks."
fi
# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------
echo ""
echo "========================================"
echo "Council installed successfully"
echo "========================================"
echo "  Location: $TARGET_ABS"
echo ""
echo "Where is Council?"
echo "  Documentation : .council/docs/spec/"
echo "  Tools         : .council/tools/"
echo "  Skills        : .council/skills/"
echo "  Updater       : .council/update.sh"
echo ""
echo "Next steps:"
echo "  1. Review and customize docs/spec/project-concept/index.md"
echo "  2. Review AGENTS.md and adjust for your project context"
echo "     (framework glossary: .council/docs/spec/glossary; RU guides follow post-upgrade)"
echo "  3. Run: python3 .council/tools/check_docs.py --help  (and check_protocol.py --help)"
echo "  4. Run a council session per .council/docs/spec/protocol-core/index.md"
echo ""
echo "To update the framework later:"
echo "  bash .council/update.sh /path/to/council-dist-X.Y.Z.tar.gz"
echo ""
