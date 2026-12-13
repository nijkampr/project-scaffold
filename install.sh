#!/usr/bin/env bash
# Usage: install.sh [--uninstall]
# Once per machine. Installs the subagents, hooks and statusline into ~/.claude.
# Never overwrites: existing files are listed as skipped. An existing settings.json is left alone and
# the kit's settings are saved as ~/.claude/settings.scaffold.json with a merge prompt.
# --uninstall: removes only files this kit installed that are still identical to the kit copy.
#   Files you changed are kept and listed. Nothing else in ~/.claude is touched.
# Works on macOS (bash 3.2, BSD tools) and Linux (GNU tools). Run it with bash: bash install.sh
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
C="$HOME/.claude"
TAB="$(printf '\t')"

mode=install
case "${1:-}" in
  "") ;;
  --uninstall) mode=uninstall ;;
  -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  *) echo "error: unknown option: $1 (try --help)" >&2; exit 2 ;;
esac

[ -d "$here/kit" ] || { echo "error: $here/kit not found. Run install.sh from inside the scaffold folder." >&2; exit 1; }

# --- prerequisites (install only) ---
if [ "$mode" = install ]; then
  missing=""
  for t in jq git; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
  if [ -n "$missing" ]; then
    echo "error: missing required tools:$missing" >&2
    case "$(uname -s)" in
      Darwin) echo "Install them with Homebrew (https://brew.sh):  brew install$missing" >&2
              echo "(git alone can also come from: xcode-select --install)" >&2 ;;
      *)      echo "Debian/Ubuntu:  sudo apt-get install$missing" >&2
              echo "Fedora/RHEL:    sudo dnf install$missing" >&2
              echo "Alpine:         sudo apk add$missing" >&2 ;;
    esac
    echo "Then run this script again. Nothing was changed." >&2
    exit 1
  fi
fi

# What the kit installs, one "source<TAB>destination" pair per line.
plan() {
  local f
  for f in "$here"/kit/agents/*.md; do [ -e "$f" ] && printf '%s\t%s\n' "$f" "$C/agents/$(basename "$f")"; done
  for f in "$here"/kit/hooks/*.sh;  do [ -e "$f" ] && printf '%s\t%s\n' "$f" "$C/hooks/$(basename "$f")"; done
  printf '%s\t%s\n' "$here/kit/lib/statusline-cost.sh" "$C/lib/statusline-cost.sh"
  printf '%s\t%s\n' "$here/kit/lib/statusline-command.sh" "$C/statusline-command.sh"
  printf '%s\t%s\n' "$here/kit/settings.example.json" "$C/settings.json"
  printf '%s\t%s\n' "$here/kit/settings.example.json" "$C/settings.scaffold.json"
  return 0
}

if [ "$mode" = uninstall ]; then
  removed=0; kept=0; absent=0; keptlist=""
  planfile="$(mktemp "${TMPDIR:-/tmp}/scaffold-plan.XXXXXX")"; trap 'rm -f "$planfile"' EXIT
  plan > "$planfile"
  while IFS="$TAB" read -r src dest; do
    if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then absent=$((absent + 1)); continue; fi
    if [ -f "$dest" ] && [ ! -L "$dest" ] && cmp -s "$src" "$dest"; then
      rm -f "$dest"; echo "removed: ${dest#$HOME/}"; removed=$((removed + 1))
    else
      keptlist="$keptlist  ${dest#$HOME/}
"; kept=$((kept + 1))
    fi
  done < "$planfile"
  for d in agents hooks lib; do rmdir "$C/$d" 2>/dev/null || true; done
  echo
  echo "What happened: removed $removed file(s) that were still identical to the kit copy."
  if [ "$kept" -gt 0 ]; then
    echo "Left in place because they differ from the kit (you changed them, or they are yours):"
    printf '%s' "$keptlist"
    echo "Delete those by hand if you really want them gone."
  fi
  [ "$absent" -gt 0 ] && echo "$absent kit file(s) were not installed, nothing to do for those."
  echo "What next: if you merged kit hooks or statusLine entries into ~/.claude/settings.json, remove those entries by hand."
  exit 0
fi

added=0; skipped=0
put() { # <src> <dest>
  if [ -e "$2" ] || [ -L "$2" ]; then echo "skip (exists): ${2#$HOME/}"; skipped=$((skipped + 1)); return; fi
  mkdir -p "$(dirname "$2")"; cp -p "$1" "$2"
  case "$2" in *.sh) chmod +x "$2" ;; esac
  echo "added: ${2#$HOME/}"; added=$((added + 1))
}
for f in "$here"/kit/agents/*.md; do put "$f" "$C/agents/$(basename "$f")"; done
for f in "$here"/kit/hooks/*.sh; do put "$f" "$C/hooks/$(basename "$f")"; done
put "$here/kit/lib/statusline-cost.sh" "$C/lib/statusline-cost.sh"
put "$here/kit/lib/statusline-command.sh" "$C/statusline-command.sh"
merge=0; fresh=0
if [ -e "$C/settings.json" ]; then
  # Rewriting the scaffold copy is fine: it is always a straight copy of the kit file.
  cp "$here/kit/settings.example.json" "$C/settings.scaffold.json"
  merge=1
else
  put "$here/kit/settings.example.json" "$C/settings.json"
  fresh=1
fi

echo
echo "What happened: $added file(s) added, $skipped skipped because they already exist (nothing was overwritten)."
if [ "$merge" = 1 ]; then
  echo "~/.claude/settings.json exists: kit settings saved as ~/.claude/settings.scaffold.json."
  echo "Merge with Claude: 'Merge ~/.claude/settings.scaffold.json into ~/.claude/settings.json: add the env, hooks and statusLine entries that are missing, keep mine where they differ and tell me which, then delete the scaffold file.'"
fi
echo "Subagents went to ~/.claude/agents, hooks to ~/.claude/hooks, statusline to ~/.claude/statusline-command.sh and ~/.claude/lib."
if [ "$fresh" = 1 ]; then
  echo
  echo "WARNING: a new ~/.claude/settings.json was written from the kit. It sets model opus, effort medium,"
  echo "CLAUDE_CODE_SUBAGENT_MODEL=haiku (subagents fall back to Haiku), compaction and tool-search env vars,"
  echo "and empty commit and PR attribution lines."
  echo "Review it and change what does not fit you: open ~/.claude/settings.json."
fi
echo
echo "What next:"
echo "  1. Restart Claude Code to load the agents and hooks."
echo "  2. Optional: the statusline cost fields need ccusage (npm i -g ccusage). Without it they are simply hidden."
echo "  3. New project: $here/new-project.sh [--run] <repo>"
echo "  Undo: $here/install.sh --uninstall"
