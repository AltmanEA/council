#!/usr/bin/env bash
set -euo pipefail
# sync_docshome.sh — materialize the pinned document-home subset into this workspace.
#
# VA2 (2026-12-31) + step 2/3 (2027-01-01): reverse pin delivery.  The document
# home `council-docs` owns the documentation skill, the four corpus writer
# modules, the document audit engine (check_docs.py + check_docs_lib/), the
# bump classifier (classify_bump.py + classify_bump_lib/) and the shared text
# helpers (tests_helpers.py + tests_helpers_lib/); Council consumes them from
# the pin recorded in dist/bundle.lock
# (council_docs_tag / council_docs_commit / council_docs_tree_sha256).
# This script exports the shipped subset from the pinned tag of the sibling
# council-docs repository, verifies the commit and the shipped-tree digest
# (same algorithm as dist/build.sh stage_docs_home — the skill host-remapped),
# and materializes the UNREMAPPED home bytes at their canonical workspace
# paths:
#   tools/header_geometry.py, tools/header_geometry_lib/
#   tools/docmeta.py,         tools/docmeta_lib/
#   tools/gen_manifest.py,    tools/gen_manifest_lib/
#   tools/bump_version.py,    tools/bump_version_lib/
#   tools/check_docs.py,      tools/check_docs_lib/
#   tools/tests_helpers.py,   tools/tests_helpers_lib/
#   tools/classify_bump.py,   tools/classify_bump_lib/
#   .agents/skills/documentation/
# These paths are gitignored in Council (see .gitignore) — they are delivered
# pinned bytes, never local copies.  Hosts receive the same subset from the
# distribution archive via the 15-docshome install.d section.
#
# Usage: bash tools/sync_docshome.sh [--check]
#   --check   verify pin + current materialized files without writing
# Env: COUNCIL_DOCS_REPO (default: <repo>/../council-docs)
#
# Exit codes: 0 success/check ok; 1 pin/file verification failure or I/O error;
# 2 usage error.
die() { echo "FATAL: sync_docshome: $*" >&2; exit 1; }

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK_FILE="$ROOT_DIR/dist/bundle.lock"
REPO="${COUNCIL_DOCS_REPO:-$ROOT_DIR/../council-docs}"

CHECK_ONLY=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --check) CHECK_ONLY=1; shift ;;
    -h|--help)
      sed -n '2,28p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) echo "sync_docshome: unexpected argument: $1" >&2; exit 2 ;;
  esac
done

DOCS_HOME_PATHS=(
  ".agents/skills/documentation"
  "tools/header_geometry.py" "tools/header_geometry_lib"
  "tools/docmeta.py" "tools/docmeta_lib"
  "tools/gen_manifest.py" "tools/gen_manifest_lib"
  "tools/bump_version.py" "tools/bump_version_lib"
  "tools/check_docs.py" "tools/check_docs_lib"
  "tools/tests_helpers.py" "tools/tests_helpers_lib"
  "tools/classify_bump.py" "tools/classify_bump_lib"
)

lock_get() { grep "^$2=" "$1" 2>/dev/null | head -n1 | cut -d= -f2- || true; }

[[ -f "$LOCK_FILE" ]] || die "bundle.lock not found: $LOCK_FILE"
CD_TAG=$(lock_get "$LOCK_FILE" council_docs_tag)
CD_COMMIT=$(lock_get "$LOCK_FILE" council_docs_commit)
CD_TREE_SHA=$(lock_get "$LOCK_FILE" council_docs_tree_sha256)
for kv in "council_docs_tag:$CD_TAG" "council_docs_commit:$CD_COMMIT" \
          "council_docs_tree_sha256:$CD_TREE_SHA"; do
  [[ -n "${kv#*:}" ]] || die "bundle.lock missing key: ${kv%%:*}"
done

if ! git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1; then
  die "council-docs repo not found: $REPO (set COUNCIL_DOCS_REPO)"
fi
ACTUAL_COMMIT=$(git -C "$REPO" rev-parse "$CD_TAG^{commit}" 2>/dev/null) \
  || die "unknown pin tag '$CD_TAG' in $REPO"
[[ "$ACTUAL_COMMIT" == "$CD_COMMIT" ]] \
  || die "pin commit mismatch: lock $CD_COMMIT != tag $CD_TAG @ $ACTUAL_COMMIT"

# Deterministic digest over the staged (host-remapped) shipped tree — mirrors
# dist/build.sh docs_home_tree_digest byte-for-byte.
tree_digest() {
  ( cd "$1" && find . -type f -print0 | sort -z | while IFS= read -r -d '' f; do
      printf '%s  %s\n' "$(sha256sum < "$f" | cut -d' ' -f1)" "${f#./}"
    done | sha256sum | cut -d' ' -f1 )
}

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/raw"
if ! git -C "$REPO" archive "$CD_TAG" -- "${DOCS_HOME_PATHS[@]}" \
     | tar -x -C "$TMP/raw"; then
  die "cannot export document-home tree at tag '$CD_TAG' from $REPO"
fi
mkdir -p "$TMP/stage"
cp -R "$TMP/raw/." "$TMP/stage/"
python3 "$ROOT_DIR/dist/remap_host_paths.py" \
  "$TMP/stage/.agents/skills/documentation/SKILL.md" >/dev/null \
  || die "host path remap failed for document-home SKILL.md"
ACTUAL_DIGEST=$(tree_digest "$TMP/stage")
[[ "$ACTUAL_DIGEST" == "$CD_TREE_SHA" ]] \
  || die "tree digest mismatch for $CD_TAG: lock $CD_TREE_SHA != staged $ACTUAL_DIGEST"

if [[ "$CHECK_ONLY" == "1" ]]; then
  for p in "${DOCS_HOME_PATHS[@]}"; do
    if [[ -f "$TMP/raw/$p" ]]; then
      [[ -f "$ROOT_DIR/$p" ]] || die "missing materialized file: $p"
      cmp -s "$TMP/raw/$p" "$ROOT_DIR/$p" || die "materialized file differs from pin: $p"
    else
      [[ -d "$ROOT_DIR/$p" ]] || die "missing materialized dir: $p"
      diff -r -x __pycache__ -x '*.pyc' "$TMP/raw/$p" "$ROOT_DIR/$p" >/dev/null 2>&1 \
        || die "materialized dir differs from pin: $p"
    fi
  done
  echo "sync_docshome: check ok ($CD_TAG @ ${CD_COMMIT:0:7}, digest $CD_TREE_SHA)"
  exit 0
fi

for p in "${DOCS_HOME_PATHS[@]}"; do
  rm -rf "${ROOT_DIR:?}/$p"
  mkdir -p "$(dirname "$ROOT_DIR/$p")"
  cp -R "$TMP/raw/$p" "$ROOT_DIR/$p"
done
echo "sync_docshome: materialized document-home subset $CD_TAG @ ${CD_COMMIT:0:7} (digest $CD_TREE_SHA)"
