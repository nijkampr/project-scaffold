#!/usr/bin/env bash
# Usage: new-project.sh [--run] [--docs] [--personas] <path-to-repo>
#   default:     CLAUDE.md + ledger. Enough to just build.
#   --docs:      also an ADR folder (docs/adr/ with index and template), a brief template and .claude/check-adrs.sh.
#   --run:       also handoff, builder rules, ci-green.sh, gate.sh, the review personas and the --docs files (long multi-PR runs).
#   --personas:  only add the review personas to docs/personas/ (with --docs: those and the --docs files).
# Never overwrites. An existing CLAUDE.md is left alone: the template is saved next to it with a merge prompt.
# Works on macOS (bash 3.2, BSD tools) and Linux (GNU tools). Run it with bash: bash new-project.sh <repo>
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
usage="usage: new-project.sh [--run] [--docs] [--personas] <path-to-repo>"
personas=0; run=0; pers_only=0; docs=0; dst=""
while [ $# -gt 0 ]; do
  case "$1" in
    --run) personas=1; run=1; docs=1 ;;
    --docs) docs=1 ;;
    --personas) personas=1; pers_only=1 ;;
    -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "error: unknown option: $1" >&2; echo "$usage" >&2; exit 2 ;;
    *) [ -z "$dst" ] || { echo "error: more than one path given" >&2; echo "$usage" >&2; exit 2; }; dst=$1 ;;
  esac; shift
done
# --personas alone adds only the personas; --run (with or without --personas) adds the full run kit.
if [ "$run" = 1 ]; then sets="template template-run"; elif [ "$pers_only" = 1 ]; then sets=""; else sets="template"; fi
if [ "$docs" = 1 ]; then sets="$sets template-docs"; sets="${sets# }"; fi
[ -n "$dst" ] || { echo "error: no repo path given" >&2; echo "$usage" >&2; exit 2; }
[ -d "$dst" ] || { echo "error: no such directory: $dst" >&2; exit 2; }
[ -d "$here/template" ] && { [ "$docs" = 0 ] || [ -d "$here/template-docs" ]; } || { echo "error: the template folders next to new-project.sh are missing. Run new-project.sh from inside the scaffold folder." >&2; exit 1; }

# --- prerequisites ---
missing=""
command -v git >/dev/null 2>&1 || missing="$missing git"
if [ "$run" = 1 ]; then for t in gh jq; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done; fi
if [ -n "$missing" ]; then
  echo "error: missing required tools:$missing" >&2
  case "$(uname -s)" in
    Darwin) echo "Install them with Homebrew (https://brew.sh):  brew install$missing" >&2 ;;
    *)      echo "Debian/Ubuntu:  sudo apt-get install$missing   (gh: see https://cli.github.com)" >&2
            echo "Fedora/RHEL:    sudo dnf install$missing" >&2
            echo "Alpine:         sudo apk add$missing" >&2 ;;
  esac
  echo "Then run this script again. Nothing was changed." >&2
  exit 1
fi

claudify=0; added=0; skipped=0; pers=0
if ! git -C "$dst" rev-parse --git-dir >/dev/null 2>&1; then
  echo "warning: $dst is not a git repo. Run 'git init' there first (continuing anyway)." >&2
fi
copy() { # <src-root> <relative-file> <dest-root>
  local t="$3/$2"
  if [ -e "$t" ] || [ -L "$t" ]; then echo "skip (exists): ${t#$dst/}"; skipped=$((skipped + 1)); return; fi
  mkdir -p "$(dirname "$t")"; cp -p "$1/$2" "$t"; echo "added: ${t#$dst/}"; added=$((added + 1))
}
listfile="$(mktemp "${TMPDIR:-/tmp}/scaffold-list.XXXXXX")"; trap 'rm -f "$listfile"' EXIT
for s in $sets; do
  (cd "$here/$s" && find . -type f) > "$listfile"
  while read -r f; do
    f=${f#./}
    if [ "$f" = "CLAUDE.md" ] && { [ -e "$dst/CLAUDE.md" ] || [ -L "$dst/CLAUDE.md" ]; }; then
      claudify=1
      if [ -e "$dst/.claude/scaffold-CLAUDE.md" ]; then echo "skip (exists): .claude/scaffold-CLAUDE.md, a merge may be in progress"; skipped=$((skipped + 1)); continue; fi
      mkdir -p "$dst/.claude"; cp -p "$here/$s/$f" "$dst/.claude/scaffold-CLAUDE.md"
      echo "CLAUDE.md exists: template saved as .claude/scaffold-CLAUDE.md, nothing merged"; continue
    fi
    copy "$here/$s" "$f" "$dst"
  done < "$listfile"
done
if [ "$personas" = 1 ]; then
  (cd "$here/kit/personas" && find . -type f) > "$listfile"
  while read -r f; do pers=$((pers + 1)); copy "$here/kit/personas" "${f#./}" "$dst/docs/personas"; done < "$listfile"
fi

echo
echo "What happened: $added file(s) added to $dst, $skipped skipped because they already exist (nothing was overwritten)."
echo "What next:"
if [ -z "$sets" ]; then
  echo "  Review personas only: nothing else was added."
else
  case " $sets " in *" template "*)
    if [ "$claudify" = 1 ]; then
  echo "  In a Claude session in that repo:"
  echo "  Claudify this repo: merge .claude/scaffold-CLAUDE.md into the existing CLAUDE.md. Keep what is repo-specific, drop duplicates and rules that contradict each other (ask me when two conflict), move feature specs and long reference to docs/ with a pointer, stay under ~1,500 words, then delete .claude/scaffold-CLAUDE.md. Show me the diff before you commit."
else
  echo "  Open Claude in that repo and say:"
  echo "  Fill in CLAUDE.md from what you see in this repo. Keep it under 1,500 words. Ask me for the boundaries."
  echo "  (Or fill it in by hand: replace every <...>.)"
    fi ;;
  esac
fi
if [ "$docs" = 1 ]; then echo "  Decisions and docs: fill in the first brief (docs/brief-template.md) or ADR (docs/adr/000-template.md), and add .claude/check-adrs.sh to your test command or CI."; fi
if [ "$pers" -gt 0 ]; then echo "  docs/personas/ ($pers review persona files) is part of your repo now: commit it so reviewers share it."; fi
if [ "$run" = 1 ]; then echo "  Run kit: .claude/ci-green.sh and .claude/gate.sh need the gh CLI logged in (gh auth login)."; fi
exit 0
