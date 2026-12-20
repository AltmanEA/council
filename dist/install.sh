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
    echo "         .council/tools/check_all.py, .council/tools/gen_manifest.py, .council/tools/docmeta.py"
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
  lock_get() { grep "^$2=" "$1" 2>/dev/null | head -n1 | cut -d= -f2-; }
  B_DA_WHEEL=$(lock_get "$SCRIPT_DIR/bundle.lock" docassist_wheel)
  B_DA_SHA=$(lock_get "$SCRIPT_DIR/bundle.lock" docassist_wheel_sha256)
  B_AS_SHA=$(lock_get "$SCRIPT_DIR/bundle.lock" aside_tree_sha256)
  if [[ ! -f "$SCRIPT_DIR/vendor/wheels/$B_DA_WHEEL" ]]; then
    echo "FATAL: bundle.lock present but vendor/wheels/$B_DA_WHEEL missing" >&2
    exit 1
  fi
  ACT_SHA=$(sha256sum "$SCRIPT_DIR/vendor/wheels/$B_DA_WHEEL" | cut -d' ' -f1)
  if [[ "$ACT_SHA" != "$B_DA_SHA" ]]; then
    echo "FATAL: vendor wheel sha256 mismatch (lock $B_DA_SHA, found $ACT_SHA)" >&2
    exit 1
  fi
  AS_TREE_SHA=$( cd "$SCRIPT_DIR/vendor/aside" && find . -type f -print0 | sort -z | \
    while IFS= read -r -d '' f; do
      printf '%s  %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "${f#./}"
    done | sha256sum | cut -d' ' -f1 )
  if [[ "$AS_TREE_SHA" != "$B_AS_SHA" ]]; then
    echo "FATAL: vendor aside tree sha256 mismatch (lock $B_AS_SHA, found $AS_TREE_SHA)" >&2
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
echo "  3. Run: python3 .council/tools/check_all.py --help"
echo "  4. Run a council session per .council/docs/spec/protocol-core/index.md"
echo ""
echo "To update the framework later:"
echo "  bash .council/update.sh /path/to/council-dist-X.Y.Z.tar.gz"
echo ""
