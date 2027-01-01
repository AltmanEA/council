# bundle_verify.sh — fail-closed vendored-bundle verification (D3.1).
# SOURCED by install.sh and update.sh so ONE implementation guards both
# paths (item-2 remainder: update verifies sums identically).  Contract:
# call verify_bundle_against_lock <bundle.lock> <vendor-root>; returns 0 on
# match, 1 on any mismatch/absence problem, printing a FATAL line.  With no
# bundle.lock present the caller must not call this (framework-only path).
# The retired opencode-aside tree is no longer vendored (track 0′, 2026-12-31).
# The document-home tree (council-docs shipped subset, VA1 2026-12-31) and the
# implementation-home tree (council-impl shipped subset, VB 2026-12-31) are
# verified by the tree digest sealed in bundle.lock (same routine as build.sh
# vendor_tree_digest).
_docs_home_tree_digest() {
  ( cd "$1" && find . -type f -print0 | sort -z | while IFS= read -r -d '' f; do
      printf '%s  %s\n' "$(sha256sum < "$f" | cut -d' ' -f1)" "${f#./}"
    done | sha256sum | cut -d' ' -f1 )
}

verify_bundle_against_lock() {
  local LOCK="$1" VENDOR="$2"
  local B_DA_WHEEL B_DA_SHA ACT_SHA
  local B_DOCS_TAG B_DOCS_TREE ACT_TREE
  lock_get() { grep "^$2=" "$1" 2>/dev/null | head -n1 | cut -d= -f2-; }
  B_DA_WHEEL=$(lock_get "$LOCK" council_docs_docassist_wheel)
  B_DA_SHA=$(lock_get "$LOCK" council_docs_docassist_wheel_sha256)
  if [[ -z "$B_DA_WHEEL" || -z "$B_DA_SHA" ]]; then
    echo "FATAL: bundle.lock incomplete (wheel name/sha missing)" >&2
    return 1
  fi
  if [[ ! -f "$VENDOR/wheels/$B_DA_WHEEL" ]]; then
    echo "FATAL: bundle.lock present but vendor/wheels/$B_DA_WHEEL missing" >&2
    return 1
  fi
  ACT_SHA=$(sha256sum < "$VENDOR/wheels/$B_DA_WHEEL" | cut -d' ' -f1)
  if [[ "$ACT_SHA" != "$B_DA_SHA" ]]; then
    echo "FATAL: vendor wheel sha256 mismatch for $B_DA_WHEEL (lock $B_DA_SHA, found $ACT_SHA)" >&2
    return 1
  fi
  B_DOCS_TAG=$(lock_get "$LOCK" council_docs_tag)
  B_DOCS_TREE=$(lock_get "$LOCK" council_docs_tree_sha256)
  if [[ -z "$B_DOCS_TAG" || -z "$B_DOCS_TREE" ]]; then
    echo "FATAL: bundle.lock incomplete (council_docs tag/tree sha missing)" >&2
    return 1
  fi
  if [[ ! -d "$VENDOR/council-docs" ]]; then
    echo "FATAL: bundle.lock present but vendor/council-docs/ missing" >&2
    return 1
  fi
  ACT_TREE=$(_docs_home_tree_digest "$VENDOR/council-docs")
  if [[ "$ACT_TREE" != "$B_DOCS_TREE" ]]; then
    echo "FATAL: vendor council-docs tree sha256 mismatch for $B_DOCS_TAG (lock $B_DOCS_TREE, found $ACT_TREE)" >&2
    return 1
  fi
  local B_IMPL_TAG B_IMPL_TREE ACT_IMPL_TREE
  B_IMPL_TAG=$(lock_get "$LOCK" council_impl_tag)
  B_IMPL_TREE=$(lock_get "$LOCK" council_impl_tree_sha256)
  if [[ -z "$B_IMPL_TAG" || -z "$B_IMPL_TREE" ]]; then
    echo "FATAL: bundle.lock incomplete (council_impl tag/tree sha missing)" >&2
    return 1
  fi
  if [[ ! -d "$VENDOR/council-impl" ]]; then
    echo "FATAL: bundle.lock present but vendor/council-impl/ missing" >&2
    return 1
  fi
  ACT_IMPL_TREE=$(_docs_home_tree_digest "$VENDOR/council-impl")
  if [[ "$ACT_IMPL_TREE" != "$B_IMPL_TREE" ]]; then
    echo "FATAL: vendor council-impl tree sha256 mismatch for $B_IMPL_TAG (lock $B_IMPL_TREE, found $ACT_IMPL_TREE)" >&2
    return 1
  fi
  return 0
}
