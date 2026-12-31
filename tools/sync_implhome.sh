#!/usr/bin/env bash
set -euo pipefail
# sync_implhome.sh — materialize the pinned implementation-home subset into this workspace.
#
# VB (2026-12-31): reverse pin delivery.  The implementation home `council-impl`
# owns the implementation and decomposition skills; Council consumes them
# from the pin recorded in dist/bundle.lock (council_impl_tag /
# council_impl_commit / council_impl_tree_sha256 /
# council_impl_skill_implementation / council_impl_skill_decomposition).
# This script exports the shipped subset (.agents/skills/implementation and
# .agents/skills/decomposition, as-is — no host remap) from the pinned tag of
# the sibling council-impl repository, verifies the commit, the shipped-tree
# digest (same algorithm as dist/build.sh stage_impl_home) and the two
# SKILL.md metadata.version values against the lock skill pins, and
# materializes the bytes at their canonical workspace paths:
#   .agents/skills/implementation/
#   .agents/skills/decomposition/
# These paths are gitignored in Council (see .gitignore) — they are delivered
# pinned bytes, never local copies.  Hosts receive the same subset from the
# distribution archive via the 16-implhome install.d section.
#
# Usage: bash tools/sync_implhome.sh [--check]
#   --check   verify pin + current materialized files without writing
# Env: COUNCIL_IMPL_REPO (default: <repo>/../council-impl)
#
# Exit codes: 0 success/check ok; 1 pin/file verification failure or I/O error;
# 2 usage error.
die() { echo "FATAL: sync_implhome: $*" >&2; exit 1; }

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK_FILE="$ROOT_DIR/dist/bundle.lock"
REPO="${COUNCIL_IMPL_REPO:-$ROOT_DIR/../council-impl}"

CHECK_ONLY=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --check) CHECK_ONLY=1; shift ;;
    -h|--help)
      sed -n '2,28p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) echo "sync_implhome: unexpected argument: $1" >&2; exit 2 ;;
  esac
done

IMPL_HOME_PATHS=(
  ".agents/skills/implementation"
  ".agents/skills/decomposition"
)

lock_get() { grep "^$2=" "$1" 2>/dev/null | head -n1 | cut -d= -f2- || true; }

[[ -f "$LOCK_FILE" ]] || die "bundle.lock not found: $LOCK_FILE"
IH_TAG=$(lock_get "$LOCK_FILE" council_impl_tag)
IH_COMMIT=$(lock_get "$LOCK_FILE" council_impl_commit)
IH_TREE_SHA=$(lock_get "$LOCK_FILE" council_impl_tree_sha256)
IH_SKILL_IMPL=$(lock_get "$LOCK_FILE" council_impl_skill_implementation)
IH_SKILL_DEC=$(lock_get "$LOCK_FILE" council_impl_skill_decomposition)
for kv in "council_impl_tag:$IH_TAG" "council_impl_commit:$IH_COMMIT" \
          "council_impl_tree_sha256:$IH_TREE_SHA" \
          "council_impl_skill_implementation:$IH_SKILL_IMPL" \
          "council_impl_skill_decomposition:$IH_SKILL_DEC"; do
  [[ -n "${kv#*:}" ]] || die "bundle.lock missing key: ${kv%%:*}"
done

if ! git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1; then
  die "council-impl repo not found: $REPO (set COUNCIL_IMPL_REPO)"
fi
ACTUAL_COMMIT=$(git -C "$REPO" rev-parse "$IH_TAG^{commit}" 2>/dev/null) \
  || die "unknown pin tag '$IH_TAG' in $REPO"
[[ "$ACTUAL_COMMIT" == "$IH_COMMIT" ]] \
  || die "pin commit mismatch: lock $IH_COMMIT != tag $IH_TAG @ $ACTUAL_COMMIT"

# Deterministic digest over the staged shipped tree — mirrors dist/build.sh
# vendor_tree_digest byte-for-byte.
tree_digest() {
  ( cd "$1" && find . -type f -print0 | sort -z | while IFS= read -r -d '' f; do
      printf '%s  %s\n' "$(sha256sum < "$f" | cut -d' ' -f1)" "${f#./}"
    done | sha256sum | cut -d' ' -f1 )
}

skill_version() {
  sed -n 's/^  version: "\([^"]*\)"$/\1/p' "$1" 2>/dev/null | head -n1
}

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/raw"
if ! git -C "$REPO" archive "$IH_TAG" -- "${IMPL_HOME_PATHS[@]}" \
     | tar -x -C "$TMP/raw"; then
  die "cannot export implementation-home tree at tag '$IH_TAG' from $REPO"
fi
ACTUAL_DIGEST=$(tree_digest "$TMP/raw")
[[ "$ACTUAL_DIGEST" == "$IH_TREE_SHA" ]] \
  || die "tree digest mismatch for $IH_TAG: lock $IH_TREE_SHA != staged $ACTUAL_DIGEST"
V_IMPL=$(skill_version "$TMP/raw/.agents/skills/implementation/SKILL.md")
V_DEC=$(skill_version "$TMP/raw/.agents/skills/decomposition/SKILL.md")
[[ "$V_IMPL" == "$IH_SKILL_IMPL" ]] \
  || die "implementation SKILL.md version mismatch: lock $IH_SKILL_IMPL != staged '${V_IMPL:-<missing>}'"
[[ "$V_DEC" == "$IH_SKILL_DEC" ]] \
  || die "decomposition SKILL.md version mismatch: lock $IH_SKILL_DEC != staged '${V_DEC:-<missing>}'"

if [[ "$CHECK_ONLY" == "1" ]]; then
  for p in "${IMPL_HOME_PATHS[@]}"; do
    [[ -d "$ROOT_DIR/$p" ]] || die "missing materialized dir: $p"
    diff -r -x __pycache__ -x '*.pyc' "$TMP/raw/$p" "$ROOT_DIR/$p" >/dev/null 2>&1 \
      || die "materialized dir differs from pin: $p"
  done
  echo "sync_implhome: check ok ($IH_TAG @ ${IH_COMMIT:0:7}, digest $IH_TREE_SHA)"
  exit 0
fi

for p in "${IMPL_HOME_PATHS[@]}"; do
  rm -rf "${ROOT_DIR:?}/$p"
  mkdir -p "$(dirname "$ROOT_DIR/$p")"
  cp -R "$TMP/raw/$p" "$ROOT_DIR/$p"
done
echo "sync_implhome: materialized implementation-home subset $IH_TAG @ ${IH_COMMIT:0:7} (digest $IH_TREE_SHA)"
