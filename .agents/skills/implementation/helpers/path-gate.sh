#!/usr/bin/env bash
# path-gate.sh — Implementation Worker governance gate.
# Usage: path-gate.sh <worktree-dir> <whitelist-file>
# Checks every changed path in the worktree (git diff HEAD + untracked) against
# the whitelist and an unconditional deny list. Exit 0 = allowed, 1 = blocked
# (caller must stop the cycle with BLOCKED_GOVERNANCE), 2 = usage/internal error.
set -u

WORKTREE="${1:-}"; WHITELIST="${2:-}"
if [ -z "$WORKTREE" ] || [ -z "$WHITELIST" ]; then
  echo "usage: path-gate.sh <worktree-dir> <whitelist-file>" >&2; exit 2
fi
[ -d "$WORKTREE" ] || { echo "not a directory: $WORKTREE" >&2; exit 2; }
[ -f "$WHITELIST" ] || { echo "no whitelist file: $WHITELIST" >&2; exit 2; }

# Normalize the worktree root once; all path comparisons below resolve through
# realpath so symlink layouts (Host B) and traversal forms cannot bypass the
# deny check (D7 blocking requirement).
REAL_WT="$(realpath "$WORKTREE")"

# Owner-line (IMP-2 D7): installer operations (install/update flows performed
# by the installer outside cycle roles) are excluded from this DENY by this
# named clause; this gate runs only inside cycle worktrees, so the exclusion
# is documented, not enforced here. New installer operations require a named
# change to this clause — never an open-ended carve-out.

# Unconditional deny list — never writable by any cycle (AGENTS.md §2 Write Rule,
# §1.7 tooling separation; ADR-013 policy file). The decomposition manifest and
# contracts are denied unconditionally too (D4; the directory is a brief
# parameter — default `decomposition`, override with DECOMPOSITION_DIR).
DENY='^(docs/|fallback/|AGENTS\.md|CHANGELOGS/|defaults/|\.opencode/|documenter_policy\.yml|archive/|sessions/|\.agents/skills/documentation/|docs-manifest\.yaml)'
DECOMP_DIR="${DECOMPOSITION_DIR:-decomposition}"
DECOMP_DIR="${DECOMP_DIR%/}"

# Tier 2+ / ADR-013 markers scanned in changed content (protective grep).
TIER2='(write_handler|OperatorSurface|active_tier|allowed_operations|briefing_ref)'

# Path-emitting git calls run with `-c core.quotePath=false`: otherwise git
# octal-escapes non-ASCII names (repo is RU-first, so realistic), and the
# quoted form bypasses the realpath DENY case, the DENY regex and the
# whitelist glob alike (review R1). The `git diff HEAD` content call below
# needs no such flag — its lines are content, not paths.
mapfile -t CHANGED < <(git -C "$WORKTREE" -c core.quotePath=false diff --name-only HEAD 2>/dev/null; \
                       git -C "$WORKTREE" -c core.quotePath=false ls-files --others --exclude-standard 2>/dev/null)
if [ "${#CHANGED[@]}" -eq 0 ]; then
  echo "no changed files"; exit 0
fi

fail=0
for p in "${CHANGED[@]}"; do
  # D7: unconditional DENY of `.council/**` WRITES for cycle roles. Resolve
  # against the real worktree root first — reads are legal, writes are not,
  # and anchored-regex prefix matching would be bypassed by symlink layouts.
  # Trailing slash in the prefix keeps lookalikes (.councilx, .council-backup,
  # notcouncil) legal.
  ABS="$(realpath -m -- "$REAL_WT/$p")"
  case "$ABS" in
    "$REAL_WT/.council/"*)
      echo "BLOCKED deny-council-write: $p"; fail=1; continue ;;
  esac
  case "$p" in
    "$DECOMP_DIR/modules.yaml"|"$DECOMP_DIR/contracts.md")
      echo "BLOCKED deny-decomposition: $p"; fail=1; continue ;;
  esac
  if [[ "$p" =~ $DENY ]]; then
    echo "BLOCKED deny-path: $p"; fail=1; continue
  fi
  allowed=0
  while IFS= read -r pat; do
    [[ -z "$pat" || "$pat" == \#* ]] && continue
    # shellcheck disable=SC2254
    case "$p" in $pat) allowed=1 ;; esac
  done < "$WHITELIST"
  if [ "$allowed" -ne 1 ]; then
    echo "BLOCKED not-whitelisted: $p"; fail=1
  fi
done

# Tier 2+ content scan. Two sides, one verdict:
#   (a) tracked side — only ADDED diff lines count; context lines are
#       unchanged content, not a write. Added lines are selected BY POSITION
#       (R2): an awk hunk-walk takes the new-side line count from each '@@'
#       header and emits only '+' lines inside hunks. A text filter cannot do
#       this job: a first added line starting with '++' renders as '+++' in
#       the diff and is textually indistinguishable from a '+++ b/<path>'
#       file header, so both '^+++' and '^++' exclusions let it slip (review
#       R2 / test_17); the hunk-count walk has no such ambiguity.
#       New-side budget accounting (test_18/test_19): the '@@' count covers
#       NEW-side lines only, so 'rem' is decremented only by lines belonging
#       to that side — context lines (including truly empty ones), added
#       lines, and any other non-deletion lines. Deleted lines ('-') and the
#       "\ No newline at end of file" marker ('\') are OLD-side artifacts and
#       do not consume the window; spending the budget on them would exhaust
#       `rem` before a later added marker line and conceal it.
#   (b) untracked side — `git diff HEAD` never shows untracked content, so the
#       full contents of every untracked regular file are scanned too.
if git -C "$WORKTREE" diff HEAD 2>/dev/null \
     | awk '
         /^@@/ { n = $3; sub(/^\+/, "", n); split(n, a, ",")
                 rem = (a[2] == "" ? 1 : a[2]); next }
         rem > 0 { c = substr($0, 1, 1)
                   if (c != "-" && c != "\\") { rem--; if (c == "+") print } }
       ' \
     | grep -Eq "$TIER2"; then
  echo "BLOCKED tier2-marker in diff"; fail=1
fi
while IFS= read -r p; do
  [ -z "$p" ] && continue
  f="$REAL_WT/$p"
  # Skip missing / non-regular entries defensively; -I keeps binary-safe.
  [ -f "$f" ] || continue
  if grep -EqI -- "$TIER2" "$f" 2>/dev/null; then
    echo "BLOCKED tier2-marker in diff"; fail=1
  fi
done < <(git -C "$WORKTREE" -c core.quotePath=false ls-files --others --exclude-standard 2>/dev/null)

if [ "$fail" -ne 0 ]; then
  echo "path-gate: BLOCKED_GOVERNANCE"; exit 1
fi
# The PASS line carries the changed paths verbatim — real, unquoted names
# (R1): the acceptance spec (test_16) requires the gate to print the real
# name on success too, not only on BLOCKED lines. Informational only; the
# exit code is unchanged.
echo "path-gate: PASS (${#CHANGED[@]} paths): ${CHANGED[*]}"
exit 0
