# bundle_verify.sh — fail-closed vendored-bundle verification (D3.1).
# SOURCED by install.sh and update.sh so ONE implementation guards both
# paths (item-2 remainder: update verifies sums identically).  Contract:
# call verify_bundle_against_lock <bundle.lock> <vendor-root>; returns 0 on
# match, 1 on any mismatch/absence problem, printing a FATAL line.  With no
# bundle.lock present the caller must not call this (framework-only path).
verify_bundle_against_lock() {
  local LOCK="$1" VENDOR="$2"
  local B_DA_WHEEL B_DA_SHA B_AS_SHA ACT_SHA AS_TREE_SHA
  lock_get() { grep "^$2=" "$1" 2>/dev/null | head -n1 | cut -d= -f2-; }
  B_DA_WHEEL=$(lock_get "$LOCK" docassist_wheel)
  B_DA_SHA=$(lock_get "$LOCK" docassist_wheel_sha256)
  B_AS_SHA=$(lock_get "$LOCK" aside_tree_sha256)
  if [[ -z "$B_DA_WHEEL" || -z "$B_DA_SHA" || -z "$B_AS_SHA" ]]; then
    echo "FATAL: bundle.lock incomplete (wheel name/sha or aside tree sha missing)" >&2
    return 1
  fi
  if [[ ! -f "$VENDOR/wheels/$B_DA_WHEEL" ]]; then
    echo "FATAL: bundle.lock present but vendor/wheels/$B_DA_WHEEL missing" >&2
    return 1
  fi
  ACT_SHA=$(sha256sum "$VENDOR/wheels/$B_DA_WHEEL" | cut -d' ' -f1)
  if [[ "$ACT_SHA" != "$B_DA_SHA" ]]; then
    echo "FATAL: vendor wheel sha256 mismatch for $B_DA_WHEEL (lock $B_DA_SHA, found $ACT_SHA)" >&2
    return 1
  fi
  AS_TREE_SHA=$( cd "$VENDOR/aside" && find . -type f -print0 | sort -z | \
    while IFS= read -r -d '' f; do
      printf '%s  %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "${f#./}"
    done | sha256sum | cut -d' ' -f1 )
  if [[ "$AS_TREE_SHA" != "$B_AS_SHA" ]]; then
    echo "FATAL: vendor aside tree sha256 mismatch (lock $B_AS_SHA, found $AS_TREE_SHA)" >&2
    return 1
  fi
  return 0
}