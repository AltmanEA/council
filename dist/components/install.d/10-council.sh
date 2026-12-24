#!/usr/bin/env bash
# components/install.d/10-council.sh — Council framework section.
# Section interface (see install.sh header): install_section_council /
# verify_section_council / rollback_section_council.  Body is the VERBATIM
# council install flow moved out of the monolithic install.sh (consensus
# sess-v4-dist-channel D1: one entry, sectioned internals; behavior
# unchanged — the orchestrator supplies SCRIPT_DIR, TARGET_ABS, MODE,
# PROJECT_NAME, DIST_VERSION, ENABLE_TELEMETRY, SKIP_DEPS).

install_section_council() {
  # Rollback support: snapshot the existing .council OUTSIDE it (a copy inside
  # .council would recurse and be destroyed by the rollback itself).
  ROLLBACK_STASH="$TARGET_ABS/.council-rollback"
  rm -rf "$ROLLBACK_STASH"
  if [[ -d "$TARGET_ABS/.council" ]]; then
    mkdir -p "$ROLLBACK_STASH"
    tar -C "$TARGET_ABS" -cf "$ROLLBACK_STASH/council.tar" .council 2>/dev/null \
      || { rm -rf "$ROLLBACK_STASH"; echo "  WARNING: council rollback snapshot failed"; }
  fi

# ---------------------------------------------------------------------------
# Install CORE (framework files) — all under <target>/.council/
# ---------------------------------------------------------------------------
echo ""
echo "Installing core framework files ..."

if [[ "$MODE" == "init" ]] && [[ -d "$TARGET_ABS/.council" ]]; then
  rm -rf "$TARGET_ABS/.council"
fi
mkdir -p "$TARGET_ABS/.council"

for item in "$SCRIPT_DIR/core/"* "$SCRIPT_DIR/core/".*; do
  base=$(basename "$item")
  [[ "$base" == "*" || "$base" == "." || "$base" == ".." ]] && continue
  if [[ "$MODE" == "init" || ! -e "$TARGET_ABS/.council/$base" ]]; then
    if [[ -e "$TARGET_ABS/.council/$base" ]]; then
      rm -rf "$TARGET_ABS/.council/$base"
    fi
    cp -R "$item" "$TARGET_ABS/.council/$base"
    echo "  [core] installed .council/$base"
  else
    # overlay: merge into existing directory without deleting existing files
    if [[ -d "$item" ]]; then
      cp -R "$item/"* "$TARGET_ABS/.council/$base/" 2>/dev/null || true
      for dot in "$item/".*; do
        [[ "$(basename "$dot")" == "." || "$(basename "$dot")" == ".." || "$(basename "$dot")" == "*" ]] && continue
        cp -R "$dot" "$TARGET_ABS/.council/$base/" 2>/dev/null || true
      done
    else
      cp "$item" "$TARGET_ABS/.council/$base"
    fi
    echo "  [core] merged .council/$base"
  fi
done

# AC-2 mapping: .agents/skills → .council/skills (skills moves up one level)
if [[ -d "$TARGET_ABS/.council/.agents/skills" ]]; then
  rm -rf "$TARGET_ABS/.council/skills"
  cp -R "$TARGET_ABS/.council/.agents/skills" "$TARGET_ABS/.council/skills"
  echo "  [core] mapped .council/.agents/skills → .council/skills"
fi

# ---------------------------------------------------------------------------
# Install TEMPLATES (project-specific scaffolding) — host root
# ---------------------------------------------------------------------------
echo ""
echo "Installing project templates ..."

copy_template_item() {
  local src="$1"
  local dst="$2"
  if [[ -f "$src" ]]; then
    if [[ ! -e "$dst" ]]; then
      mkdir -p "$(dirname "$dst")"
      cp "$src" "$dst"
      echo "  [template] installed $dst"
    else
      echo "  [template] SKIP (exists): $dst"
    fi
  elif [[ -d "$src" ]]; then
    mkdir -p "$dst"
    for sub in "$src"/*; do
      [[ "$(basename "$sub")" == "*" ]] && continue
      copy_template_item "$sub" "$dst/$(basename "$sub")"
    done
  fi
}

for item in "$SCRIPT_DIR/templates/"*; do
  [[ "$(basename "$item")" == "*" ]] && continue
  base=$(basename "$item")
  copy_template_item "$item" "./$base"
done

# ---------------------------------------------------------------------------
# Substitute project name in templates
# ---------------------------------------------------------------------------
echo ""
echo "Personalizing templates for '$PROJECT_NAME' ..."
while IFS= read -r -d '' f; do
  if grep -q '{{PROJECT_NAME}}' "$f" 2>/dev/null; then
    sed -i "s/{{PROJECT_NAME}}/$PROJECT_NAME/g" "$f"
    echo "  Substituted in $f"
  fi
done < <(find . -maxdepth 4 -type f \( -name '*.md' -o -name '*.md.template' \) -print0 2>/dev/null || true)

# Rename .template files to their real names.
# Overlay-safe: never clobber an existing host file.
while IFS= read -r -d '' f; do
  dest="${f%.template}"
  if [[ -e "$dest" ]]; then
    echo "  SKIP (exists): $dest — kept host file, removed $(basename "$f")"
    rm -f "$f"
  else
    mv "$f" "$dest"
    echo "  Renamed $f → $(basename "$dest")"
  fi
done < <(find . -maxdepth 4 -type f -name '*.template' -print0 2>/dev/null || true)

# ---------------------------------------------------------------------------
# Seed host coding rules (TA-3): copy-once from host-rules/hosts/<project>.md
# to the host root, plus a `host_rules:` pointer in council.local.yaml.
# The seeded file is host-owned: never overwritten once present.  Nothing
# here writes under .council for this feature.
# ---------------------------------------------------------------------------
HOST_RULE_SRC="$SCRIPT_DIR/host-rules/hosts/${PROJECT_NAME}.md"
HOST_RULE_DST="$TARGET_ABS/HOST-CODING-RULES.md"

if [[ -f "$HOST_RULE_DST" ]]; then
  echo "  [host-rules] SKIP (exists): $HOST_RULE_DST — host-owned, never overwritten"
elif [[ -f "$HOST_RULE_SRC" ]]; then
  cp "$HOST_RULE_SRC" "$HOST_RULE_DST"
  echo "  [host-rules] seeded $HOST_RULE_DST from host-rules/hosts/${PROJECT_NAME}.md"
else
  echo "  [host-rules] SKIP: no host rules template for project '$PROJECT_NAME'"
fi

LOCAL_CFG="$TARGET_ABS/council.local.yaml"
if [[ ! -f "$LOCAL_CFG" ]]; then
  printf 'host_rules: HOST-CODING-RULES.md\n' > "$LOCAL_CFG"
  echo "  [host-rules] created council.local.yaml with host_rules pointer"
elif grep -q '^host_rules:' "$LOCAL_CFG"; then
  echo "  [host-rules] SKIP (exists): host_rules key already in council.local.yaml"
else
  # Preserve existing bytes exactly; if the file does not end with a newline,
  # add one first so the appended key starts on its own line.
  if [[ -n "$(tail -c1 "$LOCAL_CFG")" ]]; then
    printf '\n' >> "$LOCAL_CFG"
  fi
  printf 'host_rules: HOST-CODING-RULES.md\n' >> "$LOCAL_CFG"
  echo "  [host-rules] appended host_rules pointer to council.local.yaml"
fi

# ---------------------------------------------------------------------------
# AC-4: Documentation manifests
#   CORE manifest at .council/docs-manifest.yaml (always generated if PyYAML)
#   HOST manifest at root only when host has docs (existing behavior kept)
# ---------------------------------------------------------------------------
echo ""
echo "Ensuring documentation manifest ..."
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

# ---------------------------------------------------------------------------
# AC-3: OpenCode config wiring — opencode.jsonc
#   Creates the file when absent; merges skills entry when it exists.
#   If host has an opencode.json(c) *without* a skills array, warn loudly.
# ---------------------------------------------------------------------------
echo ""
echo "Configuring OpenCode ..."

OPENCODE_PATH="$TARGET_ABS/opencode.jsonc"
OPENCODE_JSON_PATH="$TARGET_ABS/opencode.json"

if [[ -f "$OPENCODE_PATH" ]] || [[ -f "$OPENCODE_JSON_PATH" ]]; then
  TARGET_FILE=""
  if [[ -f "$OPENCODE_PATH" ]]; then
    TARGET_FILE="$OPENCODE_PATH"
  else
    TARGET_FILE="$OPENCODE_JSON_PATH"
  fi
  MERGED=$(python3 - "$TARGET_FILE" 2>/dev/null <<'PYEOF'
import sys, json, re

path = sys.argv[1]
with open(path, 'r') as f:
    text = f.read()

lines = []
for line in text.splitlines():
    stripped = ''
    in_str = False
    escape_next = False
    i = 0
    while i < len(line):
        c = line[i]
        if escape_next:
            stripped += c
            escape_next = False
            i += 1
            continue
        if c == '\\' and in_str:
            stripped += c
            escape_next = True
            i += 1
            continue
        if c == '"':
            in_str = not in_str
            stripped += c
            i += 1
            continue
        if not in_str and c == '/' and i + 1 < len(line) and line[i+1] == '/':
            break
        stripped += c
        i += 1
    lines.append(stripped)

clean_text = '\n'.join(lines)
data = json.loads(clean_text)

skills_val = './.council/skills'
if 'skills' not in data:
    print(f'  WARNING: {path} has no "skills" array — please add "./.council/skills" manually.')
    print(f'  To fix, edit {path} and add:')
    print(f'    "skills": ["{skills_val}", ...]')
    sys.exit(0)
skills_list = data.get('skills', [])
if isinstance(skills_list, list):
    if skills_val not in skills_list:
        skills_list.append(skills_val)
        data['skills'] = skills_list
    else:
        print(f"  [opencode] {path}: skills already contains {skills_val}")
else:
    print(f'  WARNING: {path} has no "skills" array — please add "./.council/skills" manually.')
    print(f'  To fix, edit {path} and add:')
    print(f'    "skills": ["{skills_val}", ...]')
    sys.exit(0)

data['$schema'] = data.get('$schema', 'https://opencode.ai/schema.json')
data['$comment'] = data.get('$comment', '') or 'Council-managed'

out = json.dumps(data, indent=2)
with open(path, 'w') as f:
    f.write(out + '\n')
print(f"  [opencode] merged skills into {path}")
PYEOF
)
  rc=$?
  [[ -n "$MERGED" ]] && echo "$MERGED"
  if [[ $rc -ne 0 ]]; then
    echo "  WARNING: could not merge opencode config — create $OPENCODE_PATH manually:"
    echo "    {\"\$schema\": \"...\", \"skills\": [\"./.council/skills\"]}"
  fi
fi

# Create opencode.jsonc if it does not exist yet
if [[ ! -f "$OPENCODE_PATH" ]]; then
  cat > "$OPENCODE_PATH" <<'JSONC'
{
  "$schema": "https://opencode.ai/schema.json",
  "$comment": "Council-managed",
  "skills": [
    "./.council/skills"
  ]
}
JSONC
  echo "  [opencode] created opencode.jsonc"
fi

# ---------------------------------------------------------------------------
# Council metadata (version.lock, core-manifest.txt, update.sh)
# ---------------------------------------------------------------------------
echo ""
echo "Installing metadata ..."
if [[ -f "$SCRIPT_DIR/version.txt" ]]; then
  cp "$SCRIPT_DIR/version.txt" "$TARGET_ABS/.council/version.lock"
  echo "  Locked version: $(cat "$TARGET_ABS/.council/version.lock")"
fi
if [[ -f "$SCRIPT_DIR/core-manifest.txt" ]]; then
  cp "$SCRIPT_DIR/core-manifest.txt" "$TARGET_ABS/.council/core-manifest.txt"
  echo "  Core manifest: $(wc -l < "$TARGET_ABS/.council/core-manifest.txt") files"
fi
if [[ -f "$SCRIPT_DIR/update.sh" ]]; then
  cp "$SCRIPT_DIR/update.sh" "$TARGET_ABS/.council/update.sh"
  chmod +x "$TARGET_ABS/.council/update.sh"
  echo "  Updater copied to .council/update.sh"
fi

# ---------------------------------------------------------------------------
# AC-7: Host .gitignore — managed block is owned by installer wiring
# (council_gitignore_sync in components/lib/managed_block.sh, run by
# install.sh after section dispatch): it adds sessions/ AND .council/**
# idempotently and upgrades older managed blocks in place.  Nothing else
# here touches the host file except ensuring it exists.
# ---------------------------------------------------------------------------
echo ""
echo "Ensuring .gitignore ..."
GITIGNORE="$TARGET_ABS/.gitignore"
if [[ ! -f "$GITIGNORE" ]]; then
  touch "$GITIGNORE"
fi

# .council/.gitignore — owns ignores for framework-internal runtime artifacts.
# Paths are relative to .council/, so the framework carries its own ignore rules
# and the host's managed block stays minimal.
cat > "$TARGET_ABS/.council/.gitignore" <<'GITEOF'
# Council framework internals — runtime artifacts, never versioned.
backup-*/
**/__pycache__/
*.pyc
telemetry/**/*.jsonl
GITEOF
echo "  [gitignore] wrote .council/.gitignore"

# ---------------------------------------------------------------------------
# Git hooks — use installer from host's location after install
# ---------------------------------------------------------------------------
HOOK_INSTALLER=""
for candidate in "$TARGET_ABS/tools/install-hooks.sh" "$TARGET_ABS/.council/tools/install-hooks.sh"; do
  if [[ -f "$candidate" ]]; then
    HOOK_INSTALLER="$candidate"
    break
  fi
done
if [[ -n "$HOOK_INSTALLER" ]]; then
  echo ""
  echo "Installing git hooks ..."
  # install-hooks.sh cds to the git root and validates the hooks dir RELATIVE
  # to it; derive the dir from the installer's own location (.council/tools/
  # hooks for the isolated layout, tools/hooks in the source repo).
  HOOKS_ARG="$(dirname "${HOOK_INSTALLER#"$TARGET_ABS"/}")/hooks"
  bash "$HOOK_INSTALLER" "$HOOKS_ARG" 2>/dev/null || echo "  WARNING: hook installation failed"
fi

# ---------------------------------------------------------------------------
# Telemetry config (opt-in diagnostics)
# ---------------------------------------------------------------------------
if [[ "$ENABLE_TELEMETRY" == "1" ]]; then
  TELEMETRY_DIR="$TARGET_ABS/.council/telemetry"
  mkdir -p "$TELEMETRY_DIR/diagnostics"
  mkdir -p "$TELEMETRY_DIR/metrics"

  TELEMETRY_CFG="$TARGET_ABS/.council/telemetry.yml"
  if [[ ! -f "$TELEMETRY_CFG" ]]; then
    cat > "$TELEMETRY_CFG" <<TELEOF
enabled: true
project_name: ${PROJECT_NAME}
redact_symbols: false
max_file_size_mb: 10
max_total_dir_mb: 50
retention_days: 30
collect:
TELEOF
    echo "  [telemetry] created .council/telemetry.yml"
  else
    echo "  [telemetry] telemetry.yml already exists — skipped (overlay-safe)"
  fi

  cat > "$TELEMETRY_DIR/.gitignore" <<'GITEOF'
# Telemetry data — collected diagnostics (opt-in, manual export).
# See RUNBOOK.md §Telemetry for details.
*.jsonl
GITEOF

  cat > "$TELEMETRY_DIR/README.md" <<'READMEEOF'
# Telemetry Directory

This directory holds opt-in diagnostics data collected by the Council framework.

## Checklist

| Item | Status |
|------|--------|
| `*.jsonl` files are listed in `.gitignore` | Not collected (safe) |
| Diagnostics are local, manual export only | Collected (manual) |
| No data leaves the host automatically | Not collected |
| Export via `--bundle` is the only path | Collected (manual) |
| `check_all.py` never initiates collection | Not collected |

## How to disable

Create the file `.council/opt-out-telemetry` to prevent any collection.

See `RUNBOOK.md` for the full Telemetry section.
READMEEOF

  echo "  [telemetry] created diagnostics/, metrics/, .gitignore, README.md"
fi

  rm -rf "${ROLLBACK_STASH:-$TARGET_ABS/.council-rollback}"
}

# verify_section_council — AC-5 required-file check (returns status, NEVER
# exits: the orchestrator owns process termination).
verify_section_council() {
  local MISSING=() f
  for f in .council/tools/check_all.py .council/update.sh AGENTS.md .council/docs/spec/documentation-rules/index.md; do
    [[ -f "$TARGET_ABS/$f" ]] || MISSING+=("$f")
  done
  # TA-3 pointer contract: whenever the seed feature exists (host-rules
  # template in archive OR a seeded file at host root), council.local.yaml
  # must carry the host_rules key.  A missing file or missing key fails
  # verify, so the orchestrator's marker-skip path reinstalls the section
  # instead of silently skipping a host whose pointer was removed or never
  # written.
  if [[ -f "$SCRIPT_DIR/host-rules/hosts/${PROJECT_NAME}.md" ]] \
     || [[ -f "$TARGET_ABS/HOST-CODING-RULES.md" ]]; then
    if [[ ! -f "$TARGET_ABS/council.local.yaml" ]] \
       || ! grep -q '^host_rules:' "$TARGET_ABS/council.local.yaml"; then
      MISSING+=("council.local.yaml (host_rules pointer)")
    fi
  fi
  if [[ ${#MISSING[@]} -gt 0 ]]; then
    echo "  [section council] verify FAILED — missing:" >&2
    for m in "${MISSING[@]}"; do echo "    - $m" >&2; done
    return 1
  fi
  return 0
}

# rollback_section_council — best-effort council-world rollback (the full
# three-world uninstall contract is plan item 3).  Restores the snapshot
# taken at section start (.council-rollback/council.tar, OUTSIDE .council);
# with no snapshot (init mode wiped a pre-existing .council without one)
# removes the partial tree.
rollback_section_council() {
  if [[ -f "$TARGET_ABS/.council-rollback/council.tar" ]]; then
    rm -rf "$TARGET_ABS/.council"
    tar -C "$TARGET_ABS" -xf "$TARGET_ABS/.council-rollback/council.tar"
    echo "  [section council] rolled back from snapshot"
  else
    rm -rf "$TARGET_ABS/.council"
    echo "  [section council] removed partial .council (init-mode rollback)"
  fi
  rm -rf "$TARGET_ABS/.council-rollback"
}
