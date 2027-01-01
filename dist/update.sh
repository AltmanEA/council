#!/usr/bin/env bash
set -euo pipefail
# update.sh — update the Council framework core files in a host project.
# This script is copied into .council/update.sh during installation.
#
# Usage:
#   cd <host-project>
#   bash .council/update.sh <path-to-council-dist-X.Y.Z.tar.gz>
#
# Behavior:
#   - Reads .council/core-manifest.txt to know which paths are "core".
#   - Reads .council/version.lock to know the current version.
#   - Backs up every core file to .council/backup-<timestamp>/ before overwriting.
#   - Iterates over the UNION of old and new manifests:
#     * Entry in old but not in new → rm -rf from host (orphan removal, MF-3)
#     * Entry in new → copy from archive to host
#   - Never touches project-specific templates (docs/spec/project-concept, etc.).

ARCHIVE="${1:-}"
FORCE=0

usage() {
  cat <<EOF
Usage: update.sh <path-to-council-dist-X.Y.Z.tar.gz> [--force]

  --force   Apply update even if version matches current
EOF
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --force) FORCE=1; shift ;;
    -h|--help) usage ;;
    *) ARCHIVE="$1"; shift ;;
  esac
done

[[ -z "$ARCHIVE" ]] && { echo "ERROR: Archive path required"; usage; }
[[ -f "$ARCHIVE" ]] || { echo "ERROR: Archive not found: $ARCHIVE"; exit 1; }

# ---------------------------------------------------------------------------
# Integrity: verify archive checksum when SHA256SUMS is present next to it
# ---------------------------------------------------------------------------
# build.sh always produces SHA256SUMS alongside the archive.  Verification is
# automatic (no flag to remember); it is skipped with a loud warning if the
# sidecar file was not copied — see dist/RUNBOOK.md §Integrity.
CHECKSUMS="$(dirname "$ARCHIVE")/SHA256SUMS"
if [[ -f "$CHECKSUMS" ]]; then
  echo "Verifying archive checksum ..."
  if ! (cd "$(dirname "$ARCHIVE")" && sha256sum -c "SHA256SUMS" >/dev/null 2>&1); then
    echo "ERROR: Checksum verification FAILED for $ARCHIVE."
    echo "       The archive is corrupted or has been tampered with.  Refusing to update."
    echo "       Re-copy the archive and SHA256SUMS from the build machine."
    exit 1
  fi
  echo "  Checksum OK ✓"
else
  echo "WARNING: $(dirname "$ARCHIVE")/SHA256SUMS not found — integrity NOT verified."
  echo "         Expected it next to the archive (build.sh generates it automatically)."
fi

# ---------------------------------------------------------------------------
# Sanity checks
# ---------------------------------------------------------------------------
if [[ ! -f ".council/version.lock" ]]; then
  echo "ERROR: This does not appear to be a Council project."
  echo "       Missing: .council/version.lock"
  exit 1
fi

if [[ ! -f ".council/core-manifest.txt" ]]; then
  echo "ERROR: Missing .council/core-manifest.txt"
  echo "       Cannot determine which files are safe to update."
  exit 1
fi

# PyYAML is required by the core tools shipped with the update
# (gen_manifest.py, docmeta.py, check_docs.py).  Failing here beats discovering
# it post-update when the first audit run crashes.
if ! python3 -c "import yaml" 2>/dev/null; then
  echo "ERROR: PyYAML is not installed — Council core tools will not work."
  echo "       Affected after update: tools/check_docs.py, tools/check_protocol.py, tools/gen_manifest.py, tools/docmeta.py"
  echo "       Install it first:  pip install pyyaml"
  exit 1
fi

# ---------------------------------------------------------------------------
# AC-8: Preflight — reject if .council is a symlink or not a directory
# ---------------------------------------------------------------------------
if [ -e ".council" ] && [ ! -d ".council" ] || [ -L ".council" ]; then
  echo "ERROR: .council exists but is not a regular directory (symlink?). Refusing to update."
  exit 1
fi

CURRENT_VERSION=$(cat .council/version.lock)
echo "Current Council version: $CURRENT_VERSION"

# ---------------------------------------------------------------------------
# Unpack new archive
# ---------------------------------------------------------------------------
TMPDIR=$(mktemp -d)
trap 'rm -rf "$TMPDIR"' EXIT

echo "Unpacking $ARCHIVE ..."
tar xzf "$ARCHIVE" -C "$TMPDIR"

NEW_DIR=$(find "$TMPDIR" -maxdepth 2 -type d -name "council-dist" | head -1)
if [[ -z "$NEW_DIR" ]]; then
  # Some tar layouts put files directly under a single top-level directory
  NEW_DIR=$(find "$TMPDIR" -maxdepth 1 -type d | tail -1)
fi
if [[ ! -f "$NEW_DIR/version.txt" ]]; then
  echo "ERROR: Archive does not contain a valid council-dist/version.txt"
  exit 1
fi

NEW_VERSION=$(cat "$NEW_DIR/version.txt")
echo "New Council version:   $NEW_VERSION"

if [[ "$CURRENT_VERSION" == "$NEW_VERSION" && "$FORCE" == "0" ]]; then
  echo "Already up to date. Use --force to re-apply."
  exit 0
fi

# ---------------------------------------------------------------------------
# Backup current core files (union of old + new manifest entries)
# ---------------------------------------------------------------------------
BACKUP_DIR=".council/backup-$(date +%s)"
mkdir -p "$BACKUP_DIR"
echo "Backing up current core files to $BACKUP_DIR ..."

# Collect UNION of old manifest and new manifest entries
OLD_MANIFEST=".council/core-manifest.txt"
NEW_MANIFEST="$NEW_DIR/core-manifest.txt"
UNION_FILE=$(mktemp)
{
  cat "$OLD_MANIFEST" 2>/dev/null || true
  if [[ -f "$NEW_MANIFEST" ]]; then
    cat "$NEW_MANIFEST"
  fi
} | sort -u > "$UNION_FILE"

while IFS= read -r f; do
  [[ -z "$f" ]] && continue
  if [[ -e "$f" ]]; then
    # Strip .council/ prefix to avoid double-nesting in backup
    rel="${f#.council/}"
    mkdir -p "$BACKUP_DIR/$(dirname "$rel")"
    cp -R "$f" "$BACKUP_DIR/$rel" 2>/dev/null || true
  fi
done < "$UNION_FILE"

# Write restore-instructions.txt after entries so restore won't clobber it
RESTORE_CMD="cp -R $BACKUP_DIR/* .council/"
echo "$RESTORE_CMD" > "$BACKUP_DIR/restore-instructions.txt"

# ---------------------------------------------------------------------------
# Spec+Guide transition notices (consensus sess-dist-spec-guide-migration C-3):
#  (a) credential advisory — when the update removes files under
#      .council/vendor/techdoc-translator/ (retired translation engine), the
#      operator's .env (if any) is preserved in the backup dir, call it out;
#  (b) [action required] — when the OLD core manifest carried docs/en/ paths
#      that the new release no longer ships, hand-edited host files
#      (AGENTS.md, custom skills) may still point at them: list for manual
#      re-check.  Notice only, never a fail-stop gate.
# ---------------------------------------------------------------------------
TRANSLATOR_REMOVED=0
while IFS= read -r f; do
  [[ "$f" == .council/vendor/techdoc-translator/* ]] && { TRANSLATOR_REMOVED=1; break; }
done < <(grep -v '^$' "$OLD_MANIFEST" 2>/dev/null || true)

OLD_EN_ORPHANS=$(comm -23 \
  <(grep '/docs/en/\|docs/en/' "$OLD_MANIFEST" 2>/dev/null | sort -u) \
  <(grep '/docs/en/\|docs/en/' "$NEW_MANIFEST" 2>/dev/null | sort -u) || true)

# ---------------------------------------------------------------------------
# Apply update — iterate UNION so that files present in old manifest but
# absent from the new one are also removed (MF-3 orphan removal).
# Manifest entries carry .council/ prefix; archive core/ uses plain layout.
# ---------------------------------------------------------------------------
echo "Applying update ..."

while IFS= read -r f; do
  [[ -z "$f" ]] && continue
  src="$NEW_DIR/core/${f#.council/}"
  dst="$f"
  if [[ -e "$src" ]]; then
    mkdir -p "$(dirname "$dst")"
    cp -R "$src" "$dst"
    echo "  [updated] $f"
  else
    # The file is core in the old manifest but absent from the new release:
    # it will be removed.  Loud warning + restore path (backup already made
    # above).  Per operator decision core files are not hand-edited on hosts;
    # if that ever changes, keep a .council/customizations.txt checklist.
    rel="${f#.council/}"  # stripped path for backup reference
    echo "  [removed] $f  (not in new distribution)"
    if [[ -e "$dst" ]]; then
      echo "            It will be DELETED from the host."
      echo "            A copy is preserved at: ${BACKUP_DIR}/${rel}"
      echo "            Restore if needed with: cp -R ${BACKUP_DIR}/${rel} \"$dst\""
    fi
    rm -rf "$dst"
  fi
done < "$UNION_FILE"
rm -f "$UNION_FILE"

# ---------------------------------------------------------------------------
# Skills refresh: copy .agents/skills → .council/skills so opencode.jsonc
# registrations stay in sync with what the manifest installs under .agents/
# ---------------------------------------------------------------------------
if [[ -d ".council/.agents/skills" ]]; then
  rm -rf ".council/skills"
  cp -R ".council/.agents/skills" ".council/skills"
  echo "  [core] re-mapped .council/.agents/skills -> .council/skills"
fi

# ---------------------------------------------------------------------------
# SECTIONS (consensus sess-v4-dist-channel D3.1/D5, item-2 remainder): the
# update path re-verifies the vendored bundle fail-closed EXACTLY like
# install.sh (shared bundle_verify.sh — one implementation) and re-installs
# the component sections whose completion markers the host carries.  The
# council core itself is updated by the manifest loop above, never here.
# ---------------------------------------------------------------------------
# shellcheck disable=SC1091
[[ -f "$NEW_DIR/components/lib/bundle_verify.sh" ]] && source "$NEW_DIR/components/lib/bundle_verify.sh"

# Fragments reference $TARGET_ABS at source time (top-level variable
# assignments) and update.sh runs with cwd = host project root:
TARGET_ABS="$(pwd)"

if [[ -f "$NEW_DIR/bundle.lock" ]]; then
  echo "Verifying new archive bundle against bundle.lock ..."
  if ! declare -f verify_bundle_against_lock >/dev/null; then
    echo "ERROR: bundle_verify.sh missing from new archive — refusing section update."
    exit 1
  fi
  verify_bundle_against_lock "$NEW_DIR/bundle.lock" "$NEW_DIR/vendor" || exit 1
  echo "  [bundle] new archive verified"
elif ls .council/.install/docassist.complete .council/.install/docshome.complete .council/.install/implhome.complete .council/.install/aside.complete >/dev/null 2>&1; then  # aside.complete = legacy marker, retired below
  echo "ERROR: host has component sections installed but the new archive has no"
  echo "       bundle.lock/vendor — refusing to silently regress the bundle."
  exit 1
fi

SECTION_RERUN=""
if [[ -d "$NEW_DIR/components/install.d" ]]; then
  for frag in "$NEW_DIR"/components/install.d/[0-9][0-9]-*.sh; do
    [[ -e "$frag" ]] || continue
    base=${frag##*/}; base=${base%%.sh}; base=${base#*[.-]}
    SCRIPT_DIR="$NEW_DIR"
    [[ "$base" == "council" ]] && continue   # council core: manifest loop owns it
    if [[ -f ".council/.install/$base.complete" ]]; then
      echo "Re-installing section: $base ..."
      # shellcheck disable=SC1090
      source "$frag"
      if ! install_section_$base; then
        echo "ERROR: section $base re-install failed — rolling back" >&2
        rollback_section_$base
        exit 1
      fi
      if ! verify_section_$base; then
        echo "ERROR: section $base failed verification after update — rolling back" >&2
        rollback_section_$base
        exit 1
      fi
      echo "$base=$NEW_VERSION" > ".council/.install/$base.complete"
      SECTION_RERUN="$SECTION_RERUN $base"
    fi
  done
fi

# VA1 migration (2026-12-31): hosts installed before the document-home
# section existed carry the documentation skill and the writer cluster in the
# old core manifest; the new core no longer ships them.  Install the
# 15-docshome section once for any host that has the council section but not
# its marker (same interface, fail-closed; no-op for framework-only archives).
if [[ -f ".council/.install/council.complete" \
      && ! -f ".council/.install/docshome.complete" \
      && -f "$NEW_DIR/bundle.lock" \
      && -d "$NEW_DIR/vendor/council-docs" \
      && -f "$NEW_DIR/components/install.d/15-docshome.sh" ]]; then
  echo "Installing section: docshome (VA1 migration) ..."
  SCRIPT_DIR="$NEW_DIR"
  # shellcheck disable=SC1090
  source "$NEW_DIR/components/install.d/15-docshome.sh"
  if ! install_section_docshome; then
    echo "ERROR: section docshome migration failed — rolling back" >&2
    rollback_section_docshome
    exit 1
  fi
  if ! verify_section_docshome; then
    echo "ERROR: section docshome failed verification after update — rolling back" >&2
    rollback_section_docshome
    exit 1
  fi
  echo "docshome=$NEW_VERSION" > ".council/.install/docshome.complete"
  SECTION_RERUN="$SECTION_RERUN docshome"
fi

# VB migration (2026-12-31): hosts installed before the implementation-home
# section existed carry the implementation/decomposition skills in the old
# core .agents/skills tree; the new core no longer ships them.  Install the
# 16-implhome section once for any host that has the council section but not
# its marker (same interface, fail-closed; no-op for framework-only archives).
if [[ -f ".council/.install/council.complete" \
      && ! -f ".council/.install/implhome.complete" \
      && -f "$NEW_DIR/bundle.lock" \
      && -d "$NEW_DIR/vendor/council-impl" \
      && -f "$NEW_DIR/components/install.d/16-implhome.sh" ]]; then
  echo "Installing section: implhome (VB migration) ..."
  SCRIPT_DIR="$NEW_DIR"
  # shellcheck disable=SC1090
  source "$NEW_DIR/components/install.d/16-implhome.sh"
  if ! install_section_implhome; then
    echo "ERROR: section implhome migration failed — rolling back" >&2
    rollback_section_implhome
    exit 1
  fi
  if ! verify_section_implhome; then
    echo "ERROR: section implhome failed verification after update — rolling back" >&2
    rollback_section_implhome
    exit 1
  fi
  echo "implhome=$NEW_VERSION" > ".council/.install/implhome.complete"
  SECTION_RERUN="$SECTION_RERUN implhome"
fi
if [[ -f "$NEW_DIR/bundle.lock" ]]; then
  cp "$NEW_DIR/bundle.lock" .council/bundle.lock
  echo "  [bundle] host lock refreshed → .council/bundle.lock"
fi

# ---------------------------------------------------------------------------
# Retired section removal — opencode-aside (track 0′, 2026-12-31; pattern
# TRANSLATOR_REMOVED): a host that still carries the retired aside section
# (completion marker, vendored tree, managed plugin registration in
# opencode.jsonc) is migrated in place: notice + managed removal — never a
# fail-stop.  Foreign config entries are never touched.
# ---------------------------------------------------------------------------
ASIDE_REMOVED=0
if [[ -f ".council/.install/aside.complete" || -d ".council/vendor/opencode-aside" ]]; then
  ASIDE_REMOVED=1
fi
ASIDE_CFG=""
[[ -f "opencode.jsonc" ]] && ASIDE_CFG="opencode.jsonc"
[[ -z "$ASIDE_CFG" && -f "opencode.json" ]] && ASIDE_CFG="opencode.json"
if [[ -n "$ASIDE_CFG" && -f "$NEW_DIR/components/lib/managed_jsonc.py" ]]; then
  ASIDE_MOUT=""
  if ASIDE_MOUT=$(python3 "$NEW_DIR/components/lib/managed_jsonc.py" remove-plugin \
        "$ASIDE_CFG" "./.council/vendor/opencode-aside/plugin/aside" 2>&1); then
    [[ "$ASIDE_MOUT" == *"MANAGEJC: removed"* ]] && ASIDE_REMOVED=1
  else
    echo "  WARNING: [retired aside] could not update $ASIDE_CFG: $ASIDE_MOUT"
  fi
fi
rm -rf ".council/vendor/opencode-aside"
rm -f ".council/.install/aside.complete"

# ---------------------------------------------------------------------------
# Update metadata
# ---------------------------------------------------------------------------
cp "$NEW_DIR/version.txt" .council/version.lock
if [[ -f "$NEW_DIR/core-manifest.txt" ]]; then
  cp "$NEW_DIR/core-manifest.txt" .council/core-manifest.txt
fi
# Refresh updater script itself
if [[ -f "$NEW_DIR/update.sh" ]]; then
  cp "$NEW_DIR/update.sh" .council/update.sh
  chmod +x .council/update.sh
fi

echo ""
echo "========================================"
echo "Update complete"
echo "========================================"
echo "  $CURRENT_VERSION → $NEW_VERSION"
if [[ -n "$SECTION_RERUN" ]]; then
  echo "  Sections re-installed:$SECTION_RERUN"
fi
echo "  Backup: $BACKUP_DIR"
echo ""
if [[ "$TRANSLATOR_REMOVED" == "1" ]]; then
  echo "NOTE: the retired translation engine (.council/vendor/techdoc-translator/)"
  echo "      was removed from the host. Any credentials you stored in its .env"
  echo "      are preserved in $BACKUP_DIR/vendor/techdoc-translator/ — move or"
  echo "      destroy them there; the path is no longer part of the framework."
  echo ""
fi
if [[ -n "$OLD_EN_ORPHANS" ]]; then
  echo "[action required] The previous core shipped docs/en/ paths that the new"
  echo "release no longer carries (Spec+Guide migration: framework docs moved to"
  echo "docs/spec/). Re-check your hand-edited files (AGENTS.md, custom skills)"
  echo "for stale references to these paths:"
  while IFS= read -r f; do
    [[ -z "$f" ]] && continue
    echo "  - $f"
  done <<< "$OLD_EN_ORPHANS"
  echo "This is a notice, not an error — the update itself completed normally."
  echo ""
fi
if [[ "$ASIDE_REMOVED" == "1" ]]; then
  echo "NOTE: the retired opencode-aside section was removed from this host:"
  echo "      managed plugin registration (opencode.jsonc), .council/vendor/opencode-aside/"
  echo "      and .council/.install/aside.complete (chat is the operator dialog channel)."
  echo ""
fi
echo "If anything breaks, restore with:"
echo "$RESTORE_CMD"
echo ""
