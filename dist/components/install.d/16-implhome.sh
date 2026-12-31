#!/usr/bin/env bash
# components/install.d/16-implhome.sh — implementation-home section (VB, 2026-12-31).
# Delivers the shipped subset pinned from the council-impl tag
# (vendor/council-impl/: the implementation and decomposition skills) into
# .council/skills/implementation/ and .council/skills/decomposition/.
# Fail-closed: the metadata.version of both SKILL.md files is compared against
# the lock keys council_impl_skill_implementation /
# council_impl_skill_decomposition before delivery and on verify.
# Section interface: install_section_implhome / verify_section_implhome /
# rollback_section_implhome.

IMPLHOME_SKILLS="implementation decomposition"
IMPLHOME_STASH="$TARGET_ABS/.council-rollback-implhome"
IMPLHOME_SRC="$SCRIPT_DIR/vendor/council-impl"

_implhome_skill_version() {
  sed -n 's/^  version: "\([^"]*\)"$/\1/p' "$1" 2>/dev/null | head -n1
}

# _implhome_check_versions <skills-parent-dir>: compare both SKILL.md
# metadata.version values with the bundle.lock skill pins (fail-closed).
_implhome_check_versions() {
  local skills="$1" exp_impl exp_dec impl dec
  if [[ ! -f "$SCRIPT_DIR/bundle.lock" ]]; then
    echo "  [section implhome] FATAL: bundle.lock missing" >&2
    return 1
  fi
  exp_impl=$(grep '^council_impl_skill_implementation=' "$SCRIPT_DIR/bundle.lock" | head -n1 | cut -d= -f2-)
  exp_dec=$(grep '^council_impl_skill_decomposition=' "$SCRIPT_DIR/bundle.lock" | head -n1 | cut -d= -f2-)
  if [[ -z "$exp_impl" || -z "$exp_dec" ]]; then
    echo "  [section implhome] FATAL: bundle.lock missing council_impl_skill_* keys" >&2
    return 1
  fi
  impl=$(_implhome_skill_version "$skills/implementation/SKILL.md")
  dec=$(_implhome_skill_version "$skills/decomposition/SKILL.md")
  if [[ "$impl" != "$exp_impl" ]]; then
    echo "  [section implhome] FATAL: implementation SKILL.md version '${impl:-<missing>}' != lock '$exp_impl'" >&2
    return 1
  fi
  if [[ "$dec" != "$exp_dec" ]]; then
    echo "  [section implhome] FATAL: decomposition SKILL.md version '${dec:-<missing>}' != lock '$exp_dec'" >&2
    return 1
  fi
  return 0
}

install_section_implhome() {
  if [[ ! -f "$SCRIPT_DIR/bundle.lock" ]]; then
    echo "  [section implhome] SKIPPED — no bundle.lock (framework-only install)"
    return 0
  fi
  if [[ ! -d "$IMPLHOME_SRC/.agents/skills/implementation" \
        || ! -d "$IMPLHOME_SRC/.agents/skills/decomposition" ]]; then
    echo "  [section implhome] FATAL: vendor/council-impl/ skills missing" >&2
    return 1
  fi
  _implhome_check_versions "$IMPLHOME_SRC/.agents/skills" || return 1

  # Rollback snapshot of previously delivered skill dirs, kept OUTSIDE
  # .council (same pattern as the other bundle sections).
  rm -rf "$IMPLHOME_STASH"
  mkdir -p "$IMPLHOME_STASH"
  local s
  for s in $IMPLHOME_SKILLS; do
    if [[ -d "$TARGET_ABS/.council/skills/$s" ]]; then
      tar -C "$TARGET_ABS/.council/skills" -cf "$IMPLHOME_STASH/$s.tar" "$s" 2>/dev/null \
        || { rm -rf "$IMPLHOME_STASH"; echo "  WARNING: [section implhome] rollback snapshot failed"; }
    fi
  done

  mkdir -p "$TARGET_ABS/.council/skills"
  for s in $IMPLHOME_SKILLS; do
    rm -rf "$TARGET_ABS/.council/skills/$s"
    cp -R "$IMPLHOME_SRC/.agents/skills/$s" "$TARGET_ABS/.council/skills/$s"
  done
  echo "  [section implhome] implementation + decomposition skills installed from vendor/council-impl/"
  return 0
}

verify_section_implhome() {
  [[ -f "$SCRIPT_DIR/bundle.lock" ]] || return 0   # skipped section verifies trivially
  local missing=() f
  for f in .council/skills/implementation/SKILL.md \
           .council/skills/implementation/helpers/path-gate.sh \
           .council/skills/decomposition/SKILL.md \
           .council/skills/decomposition/helpers/boundary_check.py; do
    [[ -f "$TARGET_ABS/$f" ]] || missing+=("$f")
  done
  if [[ ${#missing[@]} -gt 0 ]]; then
    echo "  [section implhome] verify FAILED — missing:" >&2
    for m in "${missing[@]}"; do echo "    - $m" >&2; done
    return 1
  fi
  _implhome_check_versions "$TARGET_ABS/.council/skills" || return 1
  return 0
}

rollback_section_implhome() {
  local s
  for s in $IMPLHOME_SKILLS; do
    if [[ -f "$IMPLHOME_STASH/$s.tar" ]]; then
      rm -rf "$TARGET_ABS/.council/skills/$s"
      mkdir -p "$TARGET_ABS/.council/skills"
      tar -C "$TARGET_ABS/.council/skills" -xf "$IMPLHOME_STASH/$s.tar"
      echo "  [section implhome] rolled back .council/skills/$s from snapshot"
    else
      rm -rf "$TARGET_ABS/.council/skills/$s"
    fi
  done
  rm -rf "$IMPLHOME_STASH"
}
