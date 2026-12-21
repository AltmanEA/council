#!/usr/bin/env bash
# components/install.d/30-aside.sh — opencode-aside plugin section: vendor
# tree → .council/vendor/opencode-aside/ + RELATIVE managed registration in
# the host opencode config (consensus D2/D3.5: relative path only, /home/
# forbidden — A2′/A8; occupied foreign entries warn-not-overwrite).

ASIDE_REL="./.council/vendor/opencode-aside/plugin/aside"
ASIDE_HOST="$TARGET_ABS/.council/vendor/opencode-aside"
ASIDE_STASH="$TARGET_ABS/.council-rollback-aside"

_aside_config_path() {
  if [[ -f "$TARGET_ABS/opencode.jsonc" ]]; then
    echo "$TARGET_ABS/opencode.jsonc"
  elif [[ -f "$TARGET_ABS/opencode.json" ]]; then
    echo "$TARGET_ABS/opencode.json"
  else
    echo "$TARGET_ABS/opencode.jsonc"   # canonical name for creation
  fi
}

install_section_aside() {
  if [[ ! -f "$SCRIPT_DIR/bundle.lock" ]]; then
    echo "  [section aside] SKIPPED — no bundle.lock (framework-only install)"
    return 0
  fi
  if [[ ! -d "$SCRIPT_DIR/vendor/aside/plugin/aside" ]]; then
    echo "  [section aside] FATAL: vendor/aside/plugin/aside missing in distribution" >&2
    return 1
  fi

  # Rollback stash: pre-edit config copy + vendor-tree snapshot, OUTSIDE .council.
  rm -rf "$ASIDE_STASH"
  mkdir -p "$ASIDE_STASH"
  local CFG
  CFG=$(_aside_config_path)
  [[ -f "$CFG" ]] && cp "$CFG" "$ASIDE_STASH/config.pre"
  if [[ -d "$ASIDE_HOST" ]]; then
    tar -C "$TARGET_ABS/.council/vendor" -cf "$ASIDE_STASH/aside.tar" opencode-aside 2>/dev/null \
      || { rm -rf "$ASIDE_STASH"; echo "  WARNING: [section aside] rollback snapshot failed"; }
  fi

  # Vendor the plugin tree (managed, read-only — upstream owns the sources).
  mkdir -p "$TARGET_ABS/.council/vendor"
  rm -rf "$ASIDE_HOST"
  cp -R "$SCRIPT_DIR/vendor/aside" "$ASIDE_HOST"
  cat > "$ASIDE_HOST/MANAGED-README" <<'MGR'
This directory is Council-managed and READ-ONLY: it is a vendored copy of the
opencode-aside plugin tree.  Do not edit — changes belong upstream in the
opencode-aside repository; updates arrive via .council/update.sh (bundle.lock
pin).  Removal happens via the uninstall contract (managed plugins entry is
removed from the host opencode config at the same time).
MGR

  # Managed registration (relative path; warn-not-overwrite on foreign
  # entries and on unparseable host config — never fail the install for it).
  if [[ ! -f "$CFG" ]]; then
    printf '{\n  "$schema": "https://opencode.ai/schema.json"\n}\n' > "$CFG"
    echo "  [section aside] created $CFG"
  fi
  local OUT RC=0
  OUT=$(python3 "$SCRIPT_DIR/components/lib/managed_jsonc.py" add-plugin "$CFG" "$ASIDE_REL" 2>&1) || RC=$?
  [[ -n "$OUT" ]] && echo "  [section aside] $OUT"
  if [[ $RC -ne 0 ]]; then
    echo "  WARNING: [section aside] could not register plugin in $CFG — add manually:"
    echo "    \"plugins\": [ ..., {\"package\": \"$ASIDE_REL\"} ]"
  elif grep -q '/home/' "$CFG"; then
    # A2′/A8 hard invariant: this section must never LEAVE an absolute /home/
    # path in the config.  Foreign entries may already contain one (not ours
    # to rewrite) — so only fail if OUR relative constant got mangled.
    if ! grep -q "$ASIDE_REL" "$CFG"; then
      echo "  [section aside] FATAL: managed entry missing after registration" >&2
      return 1
    fi
  fi
  echo "  [section aside] vendored to .council/vendor/opencode-aside + registered (relative)"
  return 0
}

verify_section_aside() {
  [[ -f "$SCRIPT_DIR/bundle.lock" ]] || return 0   # skipped section verifies trivially
  if [[ ! -f "$ASIDE_HOST/plugin/aside/index.ts" ]]; then
    echo "  [section aside] verify FAILED — vendored plugin tree missing" >&2
    return 1
  fi
  local CFG=$(_aside_config_path)
  if ! grep -q "$ASIDE_REL" "$CFG" 2>/dev/null; then
    echo "  [section aside] verify FAILED — managed entry absent from $CFG" >&2
    return 1
  fi
  return 0
}

rollback_section_aside() {
  local CFG
  CFG=$(_aside_config_path)
  if [[ -f "$ASIDE_STASH/config.pre" ]]; then
    cp "$ASIDE_STASH/config.pre" "$CFG"
  else
    python3 "$SCRIPT_DIR/components/lib/managed_jsonc.py" remove-plugin "$CFG" "$ASIDE_REL" >/dev/null 2>&1 || true
  fi
  if [[ -f "$ASIDE_STASH/aside.tar" ]]; then
    rm -rf "$ASIDE_HOST"
    tar -C "$TARGET_ABS/.council/vendor" -xf "$ASIDE_STASH/aside.tar"
    echo "  [section aside] rolled back from snapshot"
  else
    rm -rf "$ASIDE_HOST"
    echo "  [section aside] removed vendored tree (init-mode rollback)"
  fi
  rm -rf "$ASIDE_STASH"
}