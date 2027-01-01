#!/usr/bin/env bash
set -euo pipefail
# build.sh — assemble a distributable council-dist archive from the current checkout.
# Usage: bash dist/build.sh [VERSION]
#   Bare invocation requires an exact tag (git describe --tags --exact-match);
#   on an untagged commit it exits 1 with a FATAL message.  Pass VERSION
#   explicitly for non-release builds (CI, dry-run) — then no tag is required.
#   Release builds must never be dev-labeled (consensus sess-branch-version-strategy).
# Output: dist/out/council-dist-<VERSION>.tar.gz  +  dist/out/SHA256SUMS
#   Override the output directory with COUNCIL_OUT_DIR (BLG-sess-v3--18):
#   test-dry-run.sh points it into its private $WORK so smoke archives can
#   never clobber release artifacts staged in dist/out/.
#
# Variant-B composition: see consensus sess-dist-content-review (2026-11-22).
# Spec+Guide migration (consensus sess-dist-spec-guide-migration, 2026-11-27):
# shipped corpus lives under docs/spec/ (Option X: no guides), the translation
# engine (vendor/, defaults/translation.lock) is no longer shipped.
# First Spec+Guide release: council-dist 0.2.0.
#
# Dirty-tree guard: build.sh refuses to build from a dirty checkout (uncommitted
# changes to tracked files under dist/, staged changes, or untracked files in
# dist/).  Override with COUNCIL_ALLOW_DIRTY=1 (prints a WARNING).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
# ---------------------------------------------------------------------------
# Vendored bundle (consensus sess-v4-dist-channel D1/D5/D6): the archive
# embeds the docassist wheel (rebuilt offline from the pinned council-docs
# tag), the document-home shipped subset (documentation skill + the four
# corpus writer modules, exported from the same pinned council-docs tag —
# VA1, 2026-12-31) and the implementation-home shipped subset (implementation
# + decomposition skills, exported from the pinned council-impl tag — VB,
# 2026-12-31).  Pins live in the committed dist/bundle.lock; every mismatch
# is FATAL (fail-closed).
# (The opencode-aside plugin tree was retired — track (0′), 2026-12-31.)
# The dirty-tree guard below already covers dist/bundle.lock: a dirty lock is a
# dirty dist/ and refuses the build.
DOCS_HOME_REPO="${COUNCIL_DOCS_REPO:-$ROOT_DIR/../council-docs}"
IMPL_HOME_REPO="${COUNCIL_IMPL_REPO:-$ROOT_DIR/../council-impl}"
LOCK_FILE="$SCRIPT_DIR/bundle.lock"

# Shipped subset of the document home (VA1 + step 1 + step 2 + step 3): the
# documentation skill, the four writer modules, the document audit engine
# (check_docs.py + lib), the bump classifier (classify_bump.py + lib) and the
# shared text helpers (tests_helpers.py + lib),
# with their private _lib packages; the home also owns the documentation canon
# docs/spec/documentation-rules and docs/spec/documenter-service, which build.sh
# exports into the core docs corpus.
DOCS_HOME_VENDOR_PATHS=(
  ".agents/skills/documentation"
  "tools/header_geometry.py" "tools/header_geometry_lib"
  "tools/docmeta.py" "tools/docmeta_lib"
  "tools/gen_manifest.py" "tools/gen_manifest_lib"
  "tools/bump_version.py" "tools/bump_version_lib"
  "tools/check_docs.py" "tools/check_docs_lib"
  "tools/tests_helpers.py" "tools/tests_helpers_lib"
  "tools/classify_bump.py" "tools/classify_bump_lib"
)

# Shipped subset of the implementation home (VB): the implementation and
# decomposition skills, exported as-is (no host path remap — same bytes as the
# home).  Council owns the distribution/audit tooling and the canon docs.
IMPL_HOME_VENDOR_PATHS=(
  ".agents/skills/implementation"
  ".agents/skills/decomposition"
)

if [[ "${1:-}" == "--relock" ]]; then
  # Explicit lock-bump ritual (D6): regenerate dist/bundle.lock from the
  # current v*-tags of the component repos; produce NO archive.
  RELOCK_ONLY=1
  shift || true
else
  RELOCK_ONLY=0
fi

VERSION="${1:-}"
if [[ -z "$VERSION" && "$RELOCK_ONLY" -eq 0 ]]; then
  VERSION=$(git -C "$ROOT_DIR" describe --tags --exact-match 2>/dev/null || true)
  if [[ -z "$VERSION" ]]; then
    echo "FATAL: not on a tagged commit; pass VERSION explicitly for non-release builds" >&2
    exit 1
  fi
fi
# ---------------------------------------------------------------------------
# Bundle helpers
# ---------------------------------------------------------------------------
# Hash via stdin so GNU sha256sum never escapes filenames containing
# backslashes (Windows drive-letter paths under Git Bash would prefix the
# digest with '\' and break lock comparison).
sha256_of() { sha256sum < "$1" | cut -d' ' -f1; }

# Deterministic digest over a staged tree: sha256 of the sorted listing
# "<file-sha256>  <relpath>" (relpaths relative to $1).  Same routine on both
# the --relock and the build side; a mismatch is FATAL.  Also mirrored in
# components/lib/bundle_verify.sh (install/update-time check).
vendor_tree_digest() {
  ( cd "$1" && find . -type f -print0 | sort -z | while IFS= read -r -d '' f; do
      printf '%s  %s\n' "$(sha256sum < "$f" | cut -d' ' -f1)" "${f#./}"
    done | sha256sum | cut -d' ' -f1 )
}

# stage_docs_home <tag> <dest_dir>: export the document-home shipped subset
# from the pinned tag and apply the host path remap to its SKILL.md (the same
# deterministic transform at --relock and build time, so the tree digest seals
# exactly the bytes that ship to hosts).
stage_docs_home() {
  local tag="$1" dest="$2"
  mkdir -p "$dest"
  if ! git -C "$DOCS_HOME_REPO" archive "$tag" -- "${DOCS_HOME_VENDOR_PATHS[@]}" \
       | tar -x -C "$dest"; then
    echo "FATAL: cannot export document-home tree at tag '$tag' from $DOCS_HOME_REPO" >&2
    exit 1
  fi
  if ! python3 "$SCRIPT_DIR/remap_host_paths.py" \
       "$dest/.agents/skills/documentation/SKILL.md" >/dev/null; then
    echo "FATAL: host path remap failed for document-home SKILL.md" >&2
    exit 1
  fi
}

# stage_impl_home <tag> <dest_dir>: export the implementation-home shipped
# subset from the pinned tag AS-IS (no remap: the skills carry no host paths
# beyond the brief parameters they already declare).
stage_impl_home() {
  local tag="$1" dest="$2"
  mkdir -p "$dest"
  if ! git -C "$IMPL_HOME_REPO" archive "$tag" -- "${IMPL_HOME_VENDOR_PATHS[@]}" \
       | tar -x -C "$dest"; then
    echo "FATAL: cannot export implementation-home tree at tag '$tag' from $IMPL_HOME_REPO" >&2
    exit 1
  fi
}

# skill_skill_version <SKILL.md>: read metadata.version from the YAML
# frontmatter (the line `  version: "<semver>"`).
skill_skill_version() {
  sed -n 's/^  version: "\([^"]*\)"$/\1/p' "$1" 2>/dev/null | head -n1
}

# impl_skill_versions <staged-root>: print "<implementation> <decomposition>"
# from a staged implementation-home tree; fail-closed when either is missing.
impl_skill_versions() {
  local base="$1" vi vd
  vi=$(skill_skill_version "$base/.agents/skills/implementation/SKILL.md")
  vd=$(skill_skill_version "$base/.agents/skills/decomposition/SKILL.md")
  if [[ -z "$vi" || -z "$vd" ]]; then
    echo "FATAL: cannot read metadata.version from staged implementation-home SKILL.md (impl='$vi', dec='$vd')" >&2
    exit 1
  fi
  echo "$vi $vd"
}

lock_get() { grep "^$2=" "$1" 2>/dev/null | head -n1 | cut -d= -f2-; }

# rebuild_wheel <repo> <tag> <dest_dir>: export the tagged tree and build the
# wheel OFFLINE (pip --no-index --no-deps --no-build-isolation; setuptools is
# provided by the system env, build isolation cannot fetch under --no-index).
# SOURCE_DATE_EPOCH pins the tag commit time → reproducible wheel bytes.
rebuild_wheel() {
  local repo="$1" tag="$2" dest="$3" tmp src epoch whl
  tmp=$(mktemp -d)
  src="$tmp/src"; mkdir -p "$src"
  git -C "$repo" archive "$tag" | tar -x -C "$src"
  epoch=$(git -C "$repo" log -1 --format=%ct "$tag")
  if ! SOURCE_DATE_EPOCH="$epoch" python3 -m pip wheel --no-deps --no-index \
       --use-pep517 --no-build-isolation --wheel-dir "$tmp/whl" "$src" >/dev/null; then
    echo "FATAL: offline wheel rebuild failed for tag '$tag' from $repo" >&2
    rm -rf "$tmp"; exit 1
  fi
  whl=$(find "$tmp/whl" -maxdepth 1 -name '*.whl' | head -n1)
  if [[ -z "$whl" ]]; then
    echo "FATAL: wheel rebuild produced no wheel for tag '$tag'" >&2
    rm -rf "$tmp"; exit 1
  fi
  mkdir -p "$dest"
  mv "$whl" "$dest/"
  rm -rf "$tmp"
}

require_git_repo() {
  if ! git -C "$1" rev-parse --git-dir >/dev/null 2>&1; then
    echo "FATAL: $2 repo not found: $1" >&2
    exit 1
  fi
}

# Parse + validate bundle.lock inputs fail-fast (lock keys, component repos,
# document-home commit pin, implementation-home commit pin).  Exports CD_* /
# IH_* globals.
LOCK_KEYS=(council_docs_tag council_docs_commit council_docs_tree_sha256
           council_docs_docassist_wheel council_docs_docassist_wheel_sha256
           council_impl_tag council_impl_commit council_impl_tree_sha256
           council_impl_skill_implementation council_impl_skill_decomposition)
validate_bundle_inputs() {
  require_git_repo "$DOCS_HOME_REPO" council-docs
  require_git_repo "$IMPL_HOME_REPO" council-impl
  if [[ ! -f "$LOCK_FILE" ]]; then
    echo "FATAL: bundle.lock not found: $LOCK_FILE (run: bash dist/build.sh --relock)" >&2
    exit 1
  fi
  local k
  for k in "${LOCK_KEYS[@]}"; do
    if [[ -z "$(lock_get "$LOCK_FILE" "$k")" ]]; then
      echo "FATAL: bundle.lock incomplete — missing or empty key: $k" >&2
      exit 1
    fi
  done
  CD_TAG=$(lock_get "$LOCK_FILE" council_docs_tag)
  CD_COMMIT=$(lock_get "$LOCK_FILE" council_docs_commit)
  CD_TREE_SHA=$(lock_get "$LOCK_FILE" council_docs_tree_sha256)
  CD_DA_WHEEL=$(lock_get "$LOCK_FILE" council_docs_docassist_wheel)
  CD_DA_WHEEL_SHA=$(lock_get "$LOCK_FILE" council_docs_docassist_wheel_sha256)
  IH_TAG=$(lock_get "$LOCK_FILE" council_impl_tag)
  IH_COMMIT=$(lock_get "$LOCK_FILE" council_impl_commit)
  IH_TREE_SHA=$(lock_get "$LOCK_FILE" council_impl_tree_sha256)
  IH_SKILL_IMPL=$(lock_get "$LOCK_FILE" council_impl_skill_implementation)
  IH_SKILL_DEC=$(lock_get "$LOCK_FILE" council_impl_skill_decomposition)
  if ! git -C "$DOCS_HOME_REPO" rev-parse -q --verify "refs/tags/$CD_TAG" >/dev/null; then
    echo "FATAL: council-docs tag not found in $DOCS_HOME_REPO: $CD_TAG" >&2
    exit 1
  fi
  if [[ "$(git -C "$DOCS_HOME_REPO" rev-list -n1 "$CD_TAG")" != "$CD_COMMIT" ]]; then
    echo "FATAL: bundle.lock council_docs_commit mismatch for tag $CD_TAG" >&2
    exit 1
  fi
  if ! git -C "$IMPL_HOME_REPO" rev-parse -q --verify "refs/tags/$IH_TAG" >/dev/null; then
    echo "FATAL: council-impl tag not found in $IMPL_HOME_REPO: $IH_TAG" >&2
    exit 1
  fi
  if [[ "$(git -C "$IMPL_HOME_REPO" rev-list -n1 "$IH_TAG")" != "$IH_COMMIT" ]]; then
    echo "FATAL: bundle.lock council_impl_commit mismatch for tag $IH_TAG" >&2
    exit 1
  fi
}

# --relock: regenerate the lock from the highest v*-tags of the two
# component repos (council-docs document-home tree + docassist wheel;
# council-impl implementation-home tree).
if [[ "$RELOCK_ONLY" -eq 1 ]]; then
  echo "Re-locking bundle from component repos ..."
  require_git_repo "$DOCS_HOME_REPO" council-docs
  require_git_repo "$IMPL_HOME_REPO" council-impl
  CD_TAG=$(git -C "$DOCS_HOME_REPO" tag -l 'v*' | sort -V | tail -n1)
  IH_TAG=$(git -C "$IMPL_HOME_REPO" tag -l 'v*' | sort -V | tail -n1)
  if [[ -z "$CD_TAG" || -z "$IH_TAG" ]]; then
    echo "FATAL: no v*-tag found (council-docs: '$CD_TAG', council-impl: '$IH_TAG')" >&2
    exit 1
  fi
  CD_COMMIT=$(git -C "$DOCS_HOME_REPO" rev-list -n1 "$CD_TAG")
  IH_COMMIT=$(git -C "$IMPL_HOME_REPO" rev-list -n1 "$IH_TAG")
  TMP_LOCK_DIR=$(mktemp -d)
  rebuild_wheel "$DOCS_HOME_REPO" "$CD_TAG" "$TMP_LOCK_DIR"
  TMP_WHEEL=$(find "$TMP_LOCK_DIR" -maxdepth 1 -name '*.whl' | head -n1)
  if [[ -z "$TMP_WHEEL" ]]; then
    echo "FATAL: wheel rebuild produced no wheel for tag $CD_TAG" >&2
    rm -rf "$TMP_LOCK_DIR"; exit 1
  fi
  CD_DA_WHEEL=$(basename "$TMP_WHEEL")
  CD_DA_WHEEL_SHA=$(sha256_of "$TMP_WHEEL")
  rm -rf "$TMP_LOCK_DIR"
  TMP_DOCS_DIR=$(mktemp -d)
  stage_docs_home "$CD_TAG" "$TMP_DOCS_DIR/tree"
  CD_TREE_SHA=$(vendor_tree_digest "$TMP_DOCS_DIR/tree")
  rm -rf "$TMP_DOCS_DIR"
  TMP_IMPL_DIR=$(mktemp -d)
  stage_impl_home "$IH_TAG" "$TMP_IMPL_DIR/tree"
  IH_TREE_SHA=$(vendor_tree_digest "$TMP_IMPL_DIR/tree")
  IH_VERSIONS=$(impl_skill_versions "$TMP_IMPL_DIR/tree")
  IH_SKILL_IMPL=${IH_VERSIONS%% *}
  IH_SKILL_DEC=${IH_VERSIONS#* }
  if [[ -z "$IH_SKILL_IMPL" || -z "$IH_SKILL_DEC" ]]; then
    echo "FATAL: cannot read implementation-home skill versions" >&2
    exit 1
  fi
  rm -rf "$TMP_IMPL_DIR"
  {
    echo "council_docs_tag=$CD_TAG"
    echo "council_docs_commit=$CD_COMMIT"
    echo "council_docs_tree_sha256=$CD_TREE_SHA"
    echo "council_docs_docassist_wheel=$CD_DA_WHEEL"
    echo "council_docs_docassist_wheel_sha256=$CD_DA_WHEEL_SHA"
    echo "council_impl_tag=$IH_TAG"
    echo "council_impl_commit=$IH_COMMIT"
    echo "council_impl_tree_sha256=$IH_TREE_SHA"
    echo "council_impl_skill_implementation=$IH_SKILL_IMPL"
    echo "council_impl_skill_decomposition=$IH_SKILL_DEC"
  } > "$LOCK_FILE"
  echo "  [relock] wrote $LOCK_FILE:"
  cat "$LOCK_FILE"
  exit 0
fi

OUT_DIR="${COUNCIL_OUT_DIR:-$SCRIPT_DIR/out}"
DIST_NAME="council-dist"
ARCHIVE="$DIST_NAME-$VERSION.tar.gz"

echo "Building Council distribution $VERSION ..."

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR/$DIST_NAME"

# ---------------------------------------------------------------------------
# Dirty-tree guard (Variant-B: per the build spec)
# ---------------------------------------------------------------------------
if [[ "${COUNCIL_ALLOW_DIRTY:-0}" != "1" ]]; then
  DIRTY=0

  # Check uncommitted changes to tracked files under dist/
  if ! git -C "$ROOT_DIR" diff --quiet HEAD -- dist/; then
    echo "FATAL: Uncommitted changes detected in dist/. Commit them before building."
    DIRTY=1
  fi

  # Check staged changes under dist/
  if ! git -C "$ROOT_DIR" diff --cached --quiet HEAD -- dist/; then
    echo "FATAL: Staged changes detected in dist/. Commit them before building."
    DIRTY=1
  fi

  # Check untracked files inside dist/
  UNTRACKED=$(git -C "$ROOT_DIR" ls-files --others --exclude-standard dist/ 2>/dev/null || true)
  if [[ -n "$UNTRACKED" ]]; then
    echo "FATAL: Untracked files in dist/ must be committed or removed before building:"
    echo "$UNTRACKED"
    DIRTY=1
  fi

  if [[ "$DIRTY" -eq 1 ]]; then
    echo "HINT: Set COUNCIL_ALLOW_DIRTY=1 to bypass (for dry-run / CI only)."
    exit 1
  fi
else
  echo "WARNING: COUNCIL_ALLOW_DIRTY=1 — building despite dirty tree (dry-run / CI mode)."
fi

# ---------------------------------------------------------------------------
# Bundle inputs validation (fail-fast: bad pins/lock/repo abort before staging)
# ---------------------------------------------------------------------------
validate_bundle_inputs

# ---------------------------------------------------------------------------
# CORE: framework files.  These are updated centrally by update.sh.
# ---------------------------------------------------------------------------
mkdir -p "$OUT_DIR/$DIST_NAME/core"

copy_core() {
  local src="$ROOT_DIR/$1"
  if [[ -e "$src" ]]; then
    local dst="$OUT_DIR/$DIST_NAME/core/$(dirname "$1")"
    mkdir -p "$dst"
    cp -R "$src" "$dst/"
    echo "  [core] $1"
  else
    echo "  [core] SKIP (not found): $1"
  fi
}

# Deterministic tools — Council-owned tools only (check_protocol.py,
# workspace/engine tools).  The document-home tools (the four corpus writers,
# the document audit engine check_docs.py + lib, the bump classifier
# classify_bump.py + lib and the shared text helpers tests_helpers.py + lib)
# are vendored from vendor/council-docs/
# and installed by the 15-docshome section, never from core.
copy_core "tools"
for moved in header_geometry.py header_geometry_lib \
             docmeta.py docmeta_lib \
             gen_manifest.py gen_manifest_lib \
             bump_version.py bump_version_lib \
             check_docs.py check_docs_lib \
             tests_helpers.py tests_helpers_lib \
             classify_bump.py classify_bump_lib; do
  rm -rf "$OUT_DIR/$DIST_NAME/core/tools/$moved"
done
echo "  [core] excluded document-home tools from core/tools/ (pin-delivered)"

# Agent skill contract (OpenCode / Claude Code / etc.) — the implementation
# and decomposition skills moved to the implementation home (VB, 2026-12-31)
# and ship via vendor/council-impl/ (section 16-implhome); the documentation
# skill moved to the document home (VA1) and ships via vendor/council-docs/.
# No skill ships in core .agents/skills/.
echo "  [core] excluded agent skills from core/ (pin-delivered: documentation, implementation, decomposition)"

# Model-neutral opencode agent definition.  The source repo's
# .opencode/opencode.jsonc pins a local model and is deliberately NOT shipped:
# hosts inherit their own model/provider configuration.
copy_core ".opencode/agents"

# defaults/ is NOT shipped (consensus sess-dist-spec-guide-migration, C-3):
# the only file ever shipped there was defaults/translation.lock, retired with
# the translation engine; defaults/policy.yaml was removed earlier (Variant-B).

# Normative documentation (read-only reference for host projects).
# Spec+Guide model (C-1, Option X): only the framework spec subset ships;
# Russian guides under docs/guide/ are not shipped to hosts.
# The documentation canon (documentation-rules, documenter-service) is owned
# by the document home and exported from the pinned council-docs tag into the
# core docs corpus (step 1 boundary refactor); Council keeps its own canon docs.
copy_core "docs/spec/protocol-core"
copy_core "docs/spec/glossary"
copy_core "docs/spec/operator-communication"
copy_core "docs/spec/project-boundaries"
copy_core "docs/spec/council-workspace"
mkdir -p "$OUT_DIR/$DIST_NAME/core/CHANGELOGS"
if ! git -C "$DOCS_HOME_REPO" archive "$CD_TAG" -- \
     docs/spec/documentation-rules docs/spec/documenter-service \
     CHANGELOGS/documentation-rules.changes.md \
     CHANGELOGS/documenter-service.changes.md \
     CHANGELOGS/documenter-service-impl-guide.changes.md \
     | tar -x -C "$OUT_DIR/$DIST_NAME/core"; then
  echo "FATAL: cannot export documentation canon at tag '$CD_TAG' from $DOCS_HOME_REPO" >&2
  exit 1
fi
echo "  [core] documentation canon exported from council-docs @ $CD_TAG"

# Archive: only docs/spec/archive/index.md (guard file), not the full subtree
# Strip all other archived docs
mkdir -p "$OUT_DIR/$DIST_NAME/core/docs/spec/archive"
if [[ -f "$ROOT_DIR/docs/spec/archive/index.md" ]]; then
  cp "$ROOT_DIR/docs/spec/archive/index.md" "$OUT_DIR/$DIST_NAME/core/docs/spec/archive/"
  echo "  [core] docs/spec/archive/index.md (guard only)"
else
  echo "  [core] SKIP (not found): docs/spec/archive/index.md"
fi
echo "  [core] excluded docs/spec/archive/ subtree (Variant-B: archive guard only)"

# RU guides — not shipped (Option X, C-1)
echo "  [core] excluded docs/guide/ (Option X: RU guides not shipped to hosts)"

# Fallback-mode procedure
copy_core "fallback"

# ---------------------------------------------------------------------------
# Seed changelogs referenced by core doc frontmatter (required for check_docs.py
# to pass on fresh host).  These are minimal seed files — the real changelog
# content lives at the repository root (implementation file).
# ---------------------------------------------------------------------------
mkdir -p "$OUT_DIR/$DIST_NAME/core/CHANGELOGS"
SEED_CHANGES="<!-- CHANGES: seed --><!-- CHANGES: v0.0.0: framework seed --><!-- CHANGES: v0.0.1: initial seed -->"
for cl in glossary protocol-core operator-communication project-boundaries council-workspace; do
  if [[ -f "$ROOT_DIR/CHANGELOGS/${cl}.changes.md" ]]; then
    cp "$ROOT_DIR/CHANGELOGS/${cl}.changes.md" "$OUT_DIR/$DIST_NAME/core/CHANGELOGS/"
    echo "  [core] CHANGELOGS/${cl}.changes.md (seed)"
  else
    echo "<!-- CHANGES: seed -->" > "$OUT_DIR/$DIST_NAME/core/CHANGELOGS/${cl}.changes.md"
    echo "  [core] CHANGELOGS/${cl}.changes.md (seed placeholder)"
  fi
done
echo "  [core] shipped seed CHANGELOGS/ for core doc frontmatter validation"

# ---------------------------------------------------------------------------
# Bytecode exclusion: delete __pycache__ dirs and *.pyc files
# from core/ and templates/ after copying, before manifest generation
# ---------------------------------------------------------------------------
echo ""
echo "Removing bytecode artifacts ..."
find "$OUT_DIR/$DIST_NAME/core" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "$OUT_DIR/$DIST_NAME/core" -type f -name "*.pyc" -delete 2>/dev/null || true
echo "  [meta] removed __pycache__ and *.pyc from core/"

# ---------------------------------------------------------------------------
# TEMPLATES: project-specific scaffolding.  Installed once, never updated.
# ---------------------------------------------------------------------------
mkdir -p "$OUT_DIR/$DIST_NAME/templates"

copy_template() {
  local src="$ROOT_DIR/$1"
  if [[ -e "$src" ]]; then
    local dst="$OUT_DIR/$DIST_NAME/templates/$(dirname "$1")"
    mkdir -p "$dst"
    cp -R "$src" "$dst/"
    echo "  [template] $1"
  else
    echo "  [template] SKIP (not found): $1"
  fi
}

# Variant-B: only docs/spec/project-concept/ (Spec+Guide path).
# Since sess-dist-isolated-install-2026-11-22 follow-up the shipped project
# concept is a NEUTRAL stub from dist/stubs/, not council's own concept doc:
# the host project belongs to the operator, and the stub carries
# {{PROJECT_NAME}} placeholders + TODO markers the installer personalizes.
if [[ -f "$SCRIPT_DIR/stubs/docs/spec/project-concept/index.md" ]]; then
  mkdir -p "$OUT_DIR/$DIST_NAME/templates/docs/spec/project-concept"
  cp "$SCRIPT_DIR/stubs/docs/spec/project-concept/index.md" \
    "$OUT_DIR/$DIST_NAME/templates/docs/spec/project-concept/"
  echo "  [template] docs/spec/project-concept (neutral stub from dist/stubs)"
else
  copy_template "docs/spec/project-concept"
  echo "  [template] WARN: stub missing, shipped council's own concept (defect)"
fi

# Templates for v0.x docs are REMOVED per Variant-B
echo "  [template] excluded docs/spec/execution-runtime (Variant-B)"
echo "  [template] excluded docs/spec/operator-ingress (Variant-B)"
echo "  [template] excluded docs/spec/planned-architecture (Variant-B)"
echo "  [template] excluded docs/spec/project-reference (Variant-B)"
echo "  [template] excluded docs/spec/scenario (Variant-B)"
echo "  [template] excluded docs/spec/selector (Variant-B)"
echo "  [template] excluded docs/spec/service-contract (Variant-B)"
echo "  [template] excluded docs/spec/archive (Variant-B: archive is core only)"
echo "  [template] excluded CHANGELOGS/ bulk (Variant-B: only project-concept.changes.md)"

# Only CHANGELOGS/project-concept.changes.md ships — the seed stub from
# dist/stubs/ (a single "initial stub" entry), not council's own history.
mkdir -p "$OUT_DIR/$DIST_NAME/templates/CHANGELOGS"
if [[ -f "$SCRIPT_DIR/stubs/CHANGELOGS/project-concept.changes.md" ]]; then
  cp "$SCRIPT_DIR/stubs/CHANGELOGS/project-concept.changes.md" "$OUT_DIR/$DIST_NAME/templates/CHANGELOGS/"
  echo "  [template] CHANGELOGS/project-concept.changes.md (seed stub)"
else
  echo "  [template] SKIP (not found): CHANGELOGS/project-concept.changes.md"
fi

# AGENTS.md is special: it contains project-specific context.  Ship as template.
if [[ -f "$ROOT_DIR/AGENTS.md" ]]; then
  cp "$ROOT_DIR/AGENTS.md" "$OUT_DIR/$DIST_NAME/templates/AGENTS.md.template"
  echo "  [template] AGENTS.md → AGENTS.md.template"
fi

# ---------------------------------------------------------------------------
# Bytecode exclusion for templates/
# ---------------------------------------------------------------------------
find "$OUT_DIR/$DIST_NAME/templates" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "$OUT_DIR/$DIST_NAME/templates" -type f -name "*.pyc" -delete 2>/dev/null || true
echo "  [meta] removed __pycache__ and *.pyc from templates/"

# ---------------------------------------------------------------------------
# Installer & updater scripts
# ---------------------------------------------------------------------------
# Section fragments (consensus sess-v4-dist-channel D1): shipped at archive
# root; install.sh sources components/install.d/NN-*.sh.
if [[ -d "$SCRIPT_DIR/components" ]]; then
  rm -rf "$OUT_DIR/$DIST_NAME/components"
  cp -R "$SCRIPT_DIR/components" "$OUT_DIR/$DIST_NAME/components"
  echo "  [meta] components/ (install.d section fragments)"
  # Bytecode exclusion for components/
  find "$OUT_DIR/$DIST_NAME/components" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
  find "$OUT_DIR/$DIST_NAME/components" -type f -name "*.pyc" -delete 2>/dev/null || true
  echo "  [meta] removed __pycache__ and *.pyc from components/"
fi

cp "$SCRIPT_DIR/install.sh" "$OUT_DIR/$DIST_NAME/install.sh"
cp "$SCRIPT_DIR/update.sh"  "$OUT_DIR/$DIST_NAME/update.sh"
chmod +x "$OUT_DIR/$DIST_NAME/install.sh"
chmod +x "$OUT_DIR/$DIST_NAME/update.sh"
echo "  [meta] install.sh, update.sh"

# Operator runbook (host-side procedure) — shipped with every archive.
if [[ -f "$SCRIPT_DIR/RUNBOOK.md" ]]; then
  cp "$SCRIPT_DIR/RUNBOOK.md" "$OUT_DIR/$DIST_NAME/RUNBOOK.md"
  echo "  [meta] RUNBOOK.md"
fi

# ---------------------------------------------------------------------------
# Host transformations on staged files (Variant-B)
# ---------------------------------------------------------------------------
# Spec+Guide (C-3): the has_translation: sanitizer was removed — the shipped
# docs/spec/ corpus carries no such lines (verified at migration time).
# The docs/ru/ body sanitizer is RETAINED (transformed, not deleted) per the
# C-3 conditional: the shipped seed CHANGELOGS/ carry historical concrete
# docs/ru/...md references; if the corpus ever becomes fully clean, delete
# this block then.

# (b) Sanitize body-text docs/ru/...md references to placeholder form
#     Regex from tools/check_protocol.py: _LINK_DOC_PATH_RE
#     Replace concrete docs/ru/<id>/...md with docs/ru/<id>/index-RU.md placeholder
echo ""
echo "Sanitizing docs/ru/ body-text references in all staged .md files ..."
sanitize_ru_refs() {
  local f="$1"
  if [[ -f "$f" ]]; then
    # Replace concrete docs/ru/<something>.md with placeholder docs/ru/<id>/index-RU.md
    # Use [^ ] (non-space) to correctly match paths with hyphens (e.g. protocol-core/index-RU.md)
    # The placeholder uses angle brackets which the link-integrity regex cannot match
    sed -i -E 's|docs/ru/[^ ]+\.md|docs/ru/<id>/index-RU.md|g' "$f"
  fi
}

# Apply to ALL staged shipped .md files (core + templates)
find "$OUT_DIR/$DIST_NAME/core" -type f -name "*.md" -print0 | while IFS= read -r -d '' f; do
  sanitize_ru_refs "$f"
done
find "$OUT_DIR/$DIST_NAME/templates" -type f -name "*.md" -print0 | while IFS= read -r -d '' f; do
  sanitize_ru_refs "$f"
done
echo  "  [transform] docs/ru/ concrete paths → docs/ru/<id>/index-RU.md placeholder"

# (c) Remove cross-reference to docs/spec/service-contract/error-management.md
#     from documentation-rules/index.md (service-contract removed per Variant-B).
for f in "$OUT_DIR/$DIST_NAME/core/docs/spec/documentation-rules/index.md"; do
  if [[ -f "$f" ]]; then
    sed -i '/service-contract\/error-management.md/d' "$f"
    echo "  [transform] removed service-contract cross-ref from documentation-rules"
  fi
done

# (d) Host path remap: AGENTS.md.template (and the document-home SKILL.md,
#     remapped at staging time inside stage_docs_home) are copies of the
#     SOURCE-REPO layout (tools/, docs/spec/<framework-id>/, .agents/skills/),
#     which does not resolve on a host where the framework is isolated under
#     .council/ (sess-dist-isolated-install-2026-11-22).  Without this remap
#     host agents conclude "tools/ and documentation-rules are missing" and try
#     to hand-write the manifest.  The script prefixes every framework path
#     with .council/, adds explicit --root flags to audit and manifest commands
#     (tool defaults would otherwise point at .council/), adapts the
#     document-home skill to host wording, and appends a layout note to
#     AGENTS.md.template.  Host-owned paths (root docs-manifest.yaml, host
#     docs/spec/<id>/, CHANGELOGS/) are deliberately left unprefixed.
python3 "$SCRIPT_DIR/remap_host_paths.py" \
  "$OUT_DIR/$DIST_NAME/templates/AGENTS.md.template" \
  --host-note

# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------
echo "$VERSION" > "$OUT_DIR/$DIST_NAME/version.txt"
echo "$VERSION" > "$OUT_DIR/$DIST_NAME/core/version.txt"

# Core manifest: list of every file under core/ relative to core/, with the
# .council/ host prefix baked in (AC-1, sess-dist-isolated-install-2026-11-22).
# The ARCHIVE itself keeps the plain layout under core/; only the manifest is
# prefixed.  install.sh/update.sh derive archive src paths by stripping the
# .council/ prefix from each entry.
cd "$OUT_DIR/$DIST_NAME/core"
find . -type f | sed 's|^\./|\.council/|' > "../core-manifest.txt"
cd "$ROOT_DIR"
echo "  [meta] core-manifest.txt ($(wc -l < "$OUT_DIR/$DIST_NAME/core-manifest.txt") files)"

# ---------------------------------------------------------------------------
# VENDOR: bundled components (consensus sess-v4-dist-channel D1/D5/D6).  Lives
# at the archive ROOT, outside core/ — update.sh never treats it as core; the
# manifest assertion below enforces the boundary.  Offline by construction.
# ---------------------------------------------------------------------------
echo ""
echo "Vendoring bundle components ..."
VENDOR_DIR="$OUT_DIR/$DIST_NAME/vendor"
mkdir -p "$VENDOR_DIR/wheels"

# docassist wheel: rebuilt offline from the pinned council-docs tag; name+sha
# fail-closed.
rebuild_wheel "$DOCS_HOME_REPO" "$CD_TAG" "$VENDOR_DIR/wheels"
VENDORED_WHEEL="$VENDOR_DIR/wheels/$CD_DA_WHEEL"
if [[ ! -f "$VENDORED_WHEEL" ]]; then
  echo "FATAL: expected wheel not produced: $CD_DA_WHEEL" >&2
  exit 1
fi
WHEEL_SHA=$(sha256_of "$VENDORED_WHEEL")
if [[ "$WHEEL_SHA" != "$CD_DA_WHEEL_SHA" ]]; then
  echo "FATAL: vendored wheel sha256 mismatch for $CD_DA_WHEEL (lock $CD_DA_WHEEL_SHA, built $WHEEL_SHA)" >&2
  exit 1
fi
echo "  [vendor] wheels/$CD_DA_WHEEL (sha256 verified)"

# Document-home tree: exported from the pinned council-docs tag (shipped
# subset: documentation skill + writer cluster); stage_docs_home applies the
# host path remap, the digest seals exactly the shipped bytes.
stage_docs_home "$CD_TAG" "$VENDOR_DIR/council-docs"
DOCS_TREE_SHA=$(vendor_tree_digest "$VENDOR_DIR/council-docs")
if [[ "$DOCS_TREE_SHA" != "$CD_TREE_SHA" ]]; then
  echo "FATAL: vendored council-docs tree sha256 mismatch for tag $CD_TAG (lock $CD_TREE_SHA, vendored $DOCS_TREE_SHA)" >&2
  exit 1
fi
echo "  [vendor] council-docs @ $CD_TAG (tree sha verified)"

# Implementation-home tree: exported as-is from the pinned council-impl tag
# (shipped subset: implementation + decomposition skills); the tree digest
# seals the shipped bytes and the SKILL.md metadata.version values are
# checked fail-closed against the lock skill pins.
stage_impl_home "$IH_TAG" "$VENDOR_DIR/council-impl"
IMPL_TREE_SHA=$(vendor_tree_digest "$VENDOR_DIR/council-impl")
if [[ "$IMPL_TREE_SHA" != "$IH_TREE_SHA" ]]; then
  echo "FATAL: vendored council-impl tree sha256 mismatch for tag $IH_TAG (lock $IH_TREE_SHA, vendored $IMPL_TREE_SHA)" >&2
  exit 1
fi
IMPL_VERSIONS=$(impl_skill_versions "$VENDOR_DIR/council-impl")
ACT_IMPL_VERSION=${IMPL_VERSIONS%% *}
ACT_DEC_VERSION=${IMPL_VERSIONS#* }
if [[ "$ACT_IMPL_VERSION" != "$IH_SKILL_IMPL" ]]; then
  echo "FATAL: vendored implementation SKILL.md version '$ACT_IMPL_VERSION' != lock '$IH_SKILL_IMPL'" >&2
  exit 1
fi
if [[ "$ACT_DEC_VERSION" != "$IH_SKILL_DEC" ]]; then
  echo "FATAL: vendored decomposition SKILL.md version '$ACT_DEC_VERSION' != lock '$IH_SKILL_DEC'" >&2
  exit 1
fi
echo "  [vendor] council-impl @ $IH_TAG (tree sha + skill versions verified)"

# bundle.lock rides at archive root (next to install.sh) for host-side verify
cp "$LOCK_FILE" "$OUT_DIR/$DIST_NAME/bundle.lock"
echo "  [vendor] bundle.lock"

# Host coding rules (consensus sess-imp6-host-coding-rules D5): live at the
# archive ROOT outside core/ — same boundary treatment as vendor/.  Staged
# unmodified (plain cp); every missing source is FATAL (fail-closed).
if [[ ! -f "$SCRIPT_DIR/host-rules/universal.md" || ! -d "$SCRIPT_DIR/host-rules/hosts" ]]; then
  echo "FATAL: host-rules incomplete — expected $SCRIPT_DIR/host-rules/universal.md and host-rules/hosts/" >&2
  exit 1
fi
cp -R "$SCRIPT_DIR/host-rules" "$OUT_DIR/$DIST_NAME/host-rules"
echo "  [host-rules] host-rules (universal.md + hosts/)"

# Root-level material (vendor/, bundle.lock, components/, host-rules/) must
# stay OUT of core-manifest (D6: not core)
if grep -Eq 'vendor/|bundle\.lock|components/|host-rules/' "$OUT_DIR/$DIST_NAME/core-manifest.txt"; then
  echo "FATAL: core-manifest must not contain vendor/, bundle.lock, components/, or host-rules/ entries" >&2
  exit 1
fi

# ---------------------------------------------------------------------------
# Package
# ---------------------------------------------------------------------------
cd "$OUT_DIR"
tar czf "$ARCHIVE" "$DIST_NAME"

# Checksum generated in the SAME step as the archive — the operator cannot
# forget it.  update.sh verifies it automatically when present next to the
# archive (see dist/RUNBOOK.md §Integrity).
sha256sum "$ARCHIVE" > "SHA256SUMS"

echo ""
echo "Built: $OUT_DIR/$ARCHIVE"
echo "Size:  $(du -h "$OUT_DIR/$ARCHIVE" | cut -f1)"
echo "SHA256: $(cut -d' ' -f1 "SHA256SUMS")"
echo ""
echo "Copy BOTH files to the host and update with:"
echo "  bash .council/update.sh $ARCHIVE"
echo ""
echo "Install (new project):"
echo "  tar xzf $ARCHIVE"
echo "  cd $DIST_NAME"
echo "  bash install.sh --target ../my-project --mode init --project-name my-project"
echo ""
echo "Overlay (existing project):"
echo "  bash install.sh --target /path/to/existing --mode overlay --project-name existing"
echo "Bundle: dist/bundle.lock pins council-docs (tree + docassist wheel) + council-impl (bump: bash dist/build.sh --relock)"
