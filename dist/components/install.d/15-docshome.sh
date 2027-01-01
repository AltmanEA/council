#!/usr/bin/env bash
# components/install.d/15-docshome.sh — document-home section (VA1, 2026-12-31).
# Delivers the shipped subset pinned from the council-docs tag
# (vendor/council-docs/: the documentation skill, the four corpus writer
# modules, the document audit engine check_docs.py + lib, the bump classifier
# classify_bump.py + lib and the shared text helpers tests_helpers.py + lib,
# with their private _lib packages) into
# .council/skills/documentation/ and .council/tools/, then generates both documentation manifests with the
# delivered gen_manifest.py (moved here from the council section: the writer is
# no longer part of core).  Section interface: install_section_docshome /
# verify_section_docshome / rollback_section_docshome.

DOCSHOME_TOOLS="header_geometry.py header_geometry_lib docmeta.py docmeta_lib gen_manifest.py gen_manifest_lib bump_version.py bump_version_lib check_docs.py check_docs_lib tests_helpers.py tests_helpers_lib classify_bump.py classify_bump_lib"
DOCSHOME_STASH="$TARGET_ABS/.council-rollback-docshome"
DOCSHOME_SRC="$SCRIPT_DIR/vendor/council-docs"

install_section_docshome() {
  if [[ ! -f "$SCRIPT_DIR/bundle.lock" ]]; then
    echo "  [section docshome] SKIPPED — no bundle.lock (framework-only install)"
    return 0
  fi
  if [[ ! -d "$DOCSHOME_SRC" ]]; then
    echo "  [section docshome] FATAL: vendor/council-docs/ missing" >&2
    return 1
  fi

  # Rollback snapshot of previously delivered files, kept OUTSIDE .council
  # (same pattern as the docassist and council sections).
  rm -rf "$DOCSHOME_STASH"
  mkdir -p "$DOCSHOME_STASH"
  if [[ -d "$TARGET_ABS/.council/tools" ]]; then
    tar -C "$TARGET_ABS/.council" -cf "$DOCSHOME_STASH/tools.tar" tools 2>/dev/null \
      || { rm -rf "$DOCSHOME_STASH"; echo "  WARNING: [section docshome] rollback snapshot failed"; }
  fi
  if [[ -d "$TARGET_ABS/.council/skills/documentation" ]]; then
    tar -C "$TARGET_ABS/.council" -cf "$DOCSHOME_STASH/skill.tar" skills/documentation 2>/dev/null \
      || true
  fi

  mkdir -p "$TARGET_ABS/.council/tools" "$TARGET_ABS/.council/skills"
  local item
  for item in $DOCSHOME_TOOLS; do
    rm -rf "$TARGET_ABS/.council/tools/$item"
    cp -R "$DOCSHOME_SRC/tools/$item" "$TARGET_ABS/.council/tools/$item"
  done
  rm -rf "$TARGET_ABS/.council/skills/documentation"
  cp -R "$DOCSHOME_SRC/.agents/skills/documentation" "$TARGET_ABS/.council/skills/documentation"
  echo "  [section docshome] documentation skill + writer cluster installed from vendor/council-docs/"

  # AC-4: Documentation manifests — the core manifest at
  # .council/docs-manifest.yaml (always generated if PyYAML), the host manifest
  # at root only when absent.  The writer gen_manifest.py arrives via this
  # section (document-home pin), not via core.
  echo ""
  echo "Ensuring documentation manifests ..."
  if python3 -c "import yaml" 2>/dev/null; then
    if python3 "$TARGET_ABS/.council/tools/gen_manifest.py" --root "$TARGET_ABS/.council" --write >/dev/null 2>&1; then
      echo "  [manifest] generated .council/docs-manifest.yaml (core)"
    else
      echo "  WARNING: core manifest generation failed (see error above)"
    fi
  else
    echo "  [manifest] skipped — PyYAML not available (run pip install pyyaml)"
  fi

  if [[ -f "docs-manifest.yaml" ]]; then
    echo "  [manifest] docs-manifest.yaml already exists — kept host version"
  elif python3 -c "import yaml" 2>/dev/null; then
    if python3 .council/tools/gen_manifest.py --root "$TARGET_ABS" --write >/dev/null 2>&1; then
      echo "  [manifest] generated host docs-manifest.yaml"
    else
      echo "  WARNING: host manifest generation failed (see error above)"
    fi
  fi
  return 0
}

verify_section_docshome() {
  [[ -f "$SCRIPT_DIR/bundle.lock" ]] || return 0   # skipped section verifies trivially
  local missing=() f
  for f in .council/skills/documentation/SKILL.md \
           .council/tools/header_geometry.py \
           .council/tools/docmeta.py \
           .council/tools/gen_manifest.py \
           .council/tools/bump_version.py \
           .council/tools/check_docs.py \
           .council/tools/classify_bump.py \
           .council/tools/tests_helpers.py; do
    [[ -f "$TARGET_ABS/$f" ]] || missing+=("$f")
  done
  if [[ ${#missing[@]} -gt 0 ]]; then
    echo "  [section docshome] verify FAILED — missing:" >&2
    for m in "${missing[@]}"; do echo "    - $m" >&2; done
    return 1
  fi
  return 0
}

rollback_section_docshome() {
  if [[ -f "$DOCSHOME_STASH/tools.tar" ]]; then
    rm -rf "$TARGET_ABS/.council/tools"
    tar -C "$TARGET_ABS/.council" -xf "$DOCSHOME_STASH/tools.tar"
    echo "  [section docshome] rolled back .council/tools from snapshot"
  else
    local item
    for item in $DOCSHOME_TOOLS; do
      rm -rf "$TARGET_ABS/.council/tools/$item"
    done
    echo "  [section docshome] removed partial document-home tool files (no prior snapshot)"
  fi
  if [[ -f "$DOCSHOME_STASH/skill.tar" ]]; then
    rm -rf "$TARGET_ABS/.council/skills/documentation"
    tar -C "$TARGET_ABS/.council" -xf "$DOCSHOME_STASH/skill.tar"
    echo "  [section docshome] rolled back .council/skills/documentation from snapshot"
  else
    rm -rf "$TARGET_ABS/.council/skills/documentation"
  fi
  rm -rf "$DOCSHOME_STASH"
}
