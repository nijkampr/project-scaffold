#!/usr/bin/env bash
# Usage: new-project.sh [--dry-run] [--run] [--docs | --no-docs] [--personas] [--golden] <path-to-repo>
#   default:     CLAUDE.md, STANDING-RULES.md (the rules that hold for every task) and the progress log. Enough to just build.
#   --docs:      also an ADR folder (docs/adr/ with index and template), a brief template and .claude/check-adrs.sh.
#   --run:       also handoff, builder rules, ci-green.sh, gate.sh, gate.conf, pr-text-check.sh, the review personas and the --docs files (long multi-PR runs).
#   --no-docs:   with --run, leave the --docs files out. Without --run it changes nothing. With --docs it is an error (exit 2).
#   --personas:  only add the review personas to docs/personas/ (with --docs: those and the --docs files).
#   --golden:    also .claude/golden/: a runner and one example case for checking, with real claude -p calls, that Claude still
#                behaves as the repo needs. Opt-in on its own, --run does not add it. It composes with every other flag.
#   --dry-run:   print what would be added or skipped and write nothing. Exit 0.
# A temp file that a killed run left next to a file (<file>.scaffold-tmp.<pid>) is removed when no process has that pid and it is
#   older than 5 minutes. A dry run says it would remove it.
# Never overwrites a file of yours. The one file it replaces is a CLAUDE.md that is still an earlier kit template, byte for byte.
# A STANDING-RULES.md that exists is never written. A skipped file is marked as the same as the kit copy or as different from it.
# An existing CLAUDE.md is left alone. When it is still the kit's current template, it is skipped like any other file that exists.
#   When it is an earlier version of the template, byte for byte, it is updated (a symlink is left alone). When you changed it, the template is saved as .claude/scaffold-CLAUDE.md with a
#   merge prompt. When CLAUDE.md only imports AGENTS.md, or only AGENTS.md exists, the prompt names AGENTS.md as the file to merge into.
# The progress log is PROGRESS.md at the repo root. A .claude/PROGRESS.md from an older kit counts as the log: no second one is added,
#   and the old file is not moved or changed. With both, both stay and a note says which one counts.
# It also writes .claude/scaffold-version (kit version and, in a git checkout, the short SHA), so you can tell later which kit the files came from.
#   The note is not a kit file: it is never compared with the kit copy and never counted as same or differs. The first line stays as it
#   was written. On a re-run with another kit version it prints which version the repo was set up with and which one runs now, and
#   when files were added in that run it adds a second line, "updated with <version> on <date>" (later updates replace that line).
# Works on macOS (bash 3.2, BSD tools) and Linux (GNU tools). Run it with bash: bash new-project.sh <repo>
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -eu
# An exported CDPATH makes cd print the folder, which would put two lines into $here.
unset CDPATH
here="$(cd -- "$(dirname -- "$0")" >/dev/null && pwd)"
usage="usage: new-project.sh [--dry-run] [--run] [--docs | --no-docs] [--personas] [--golden] <path-to-repo>"
personas=0; run=0; pers_only=0; golden=0; docs=0; docs_flag=0; nodocs=0; dry=0; dst=""
while [ $# -gt 0 ]; do
  case "$1" in
    --run) personas=1; run=1 ;;
    --docs) docs_flag=1 ;;
    --no-docs) nodocs=1 ;;
    --dry-run) dry=1 ;;
    --personas) personas=1; pers_only=1 ;;
    --golden) golden=1 ;;
    -h|--help) sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "error: unknown option: $1" >&2; echo "$usage" >&2; exit 2 ;;
    *) [ -z "$dst" ] || { echo "error: more than one path given" >&2; echo "$usage" >&2; exit 2; }; dst=$1 ;;
  esac; shift
done
if [ "$docs_flag" = 1 ] && [ "$nodocs" = 1 ]; then echo "error: --docs and --no-docs contradict each other. Use one of them." >&2; echo "$usage" >&2; exit 2; fi
# --run brings the --docs files unless --no-docs says otherwise.
if [ "$docs_flag" = 1 ] || { [ "$run" = 1 ] && [ "$nodocs" = 0 ]; }; then docs=1; fi
# --personas alone adds only the personas; --run (with or without --personas) adds the full run kit.
if [ "$run" = 1 ]; then sets="template template-run"; elif [ "$pers_only" = 1 ]; then sets=""; else sets="template"; fi
if [ "$docs" = 1 ]; then sets="$sets template-docs"; sets="${sets# }"; fi
if [ "$golden" = 1 ]; then sets="$sets template-golden"; sets="${sets# }"; fi
[ -n "$dst" ] || { echo "error: no repo path given" >&2; echo "$usage" >&2; exit 2; }
[ -d "$dst" ] || { echo "error: no such directory: $dst" >&2; exit 2; }
# Your home folder is no project: --run would write CLAUDE.md into it and the run kit into ~/.claude, next to your own settings.
if { [ -n "${HOME:-}" ] && [ "$dst" -ef "$HOME" ]; } || [ "$dst" -ef / ]; then
  echo "error: $dst is your home folder (or the root of the disk), not a project. Give the path of a repo, for example: bash $0 ~/projects/my-app. Nothing was changed." >&2; exit 1
fi
[ -d "$here/template" ] && { [ "$docs" = 0 ] || [ -d "$here/template-docs" ]; } && { [ "$golden" = 0 ] || [ -d "$here/template-golden" ]; } || { echo "error: the template folders next to new-project.sh are missing. Run new-project.sh from inside the scaffold folder." >&2; exit 1; }

# --- prerequisites ---
missing=""
command -v git >/dev/null 2>&1 || missing="$missing git"
if [ "$run" = 1 ]; then for t in gh jq; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done; fi
if [ -n "$missing" ] && [ "$dry" = 1 ]; then
  echo "note: these tools are missing and a real run needs them:$missing"
elif [ -n "$missing" ]; then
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

unread=0; claudify=0; updated=0; added=0; skipped=0; differ=0; pers=0; target=CLAUDE.md; why=""
if ! git -C "$dst" rev-parse --git-dir >/dev/null 2>&1; then
  echo "warning: $dst is not a git repo. Run 'git init' there first (continuing anyway)." >&2
fi
if [ "$dry" = 1 ]; then add_word="would add"; saved_word="would be saved"; update_word="would update"; else add_word="added"; saved_word="saved"; update_word="updated"; fi
curtmp=""
# Where the files of a kit folder (<folder> is relative to the kit) come from. Finder, editors and git ignore rules do not belong in a
# project: .DS_Store, swap and backup files and the editors' own folders are left out, and so is everything git ignores in a checkout.
kit_checkout=0
if command -v git >/dev/null 2>&1; then
  ktop=$(git -C "$here" rev-parse --show-toplevel 2>/dev/null) || ktop=""
  if [ -n "$ktop" ] && [ "$ktop" = "$(cd "$here" && pwd -P)" ]; then kit_checkout=1; fi
fi
kit_list() { # <folder below the kit>
  local f
  if [ "$kit_checkout" = 1 ] && [ ! -s "$tmpd/ignored" ]; then git -C "$here" -c core.quotePath=false ls-files --others --ignored --exclude-standard > "$tmpd/ignored" 2>/dev/null || true; fi
  (cd "$here/$1" && find . -type f) | while IFS= read -r f; do
    f=${f#./}
    case "$f" in .DS_Store|*/.DS_Store|*.swp|*.swo|*~|.idea/*|*/.idea/*|.vscode/*|*/.vscode/*) continue ;; esac
    if [ "$kit_checkout" = 1 ] && grep -qxF -- "$1/$f" "$tmpd/ignored" 2>/dev/null; then continue; fi
    printf '%s\n' "$f"
  done
}
# Said when a step fails: which file, what is done so far, exit 1. Without it set -e would stop the run with the bare message of cp.
fail() { # <what failed>
  echo "error: $1" >&2
  echo "Stopped early: $added file(s) added to $dst before the failure. Nothing else was changed. Fix the cause (permissions, a file where a folder belongs, a full disk) and run this again: files that are already there are skipped." >&2
  exit 1
}
# Copy <src> to <dest> through a temp file in the same folder: a copy that stops half way leaves no cut-off file that the next run takes for yours.
safe_copy() { # <src> <dest>
  curtmp="$2.scaffold-tmp.$$"
  { mkdir -p "$(dirname "$2")" && cp -p "$1" "$curtmp"; } || { rm -f "$curtmp"; curtmp=""; return 1; }
  # mv -n that skips exits 0 on BSD and macOS, and non-zero on coreutils 9.2 and later: the temp file still being there is the sign, not the exit code.
  mverr=$(mv -n "$curtmp" "$2" 2>&1) || true
  if [ -e "$curtmp" ]; then
    rm -f "$curtmp"; curtmp=""
    if [ -e "$2" ] || [ -L "$2" ]; then return 2; fi
    [ -z "$mverr" ] || echo "$mverr" >&2
    return 1
  fi
  # The temp file is gone and nothing is at the destination: it vanished, so the file was not written.
  if [ ! -e "$2" ] && [ ! -L "$2" ]; then curtmp=""; [ -z "$mverr" ] || echo "$mverr" >&2; return 1; fi
  curtmp=""; return 0
}
# True when the repo has a log where older kits put it (a dangling link counts: it is the user's).
old_log() { [ -e "$dst/.claude/PROGRESS.md" ] || [ -L "$dst/.claude/PROGRESS.md" ]; }
copy() { # <src-root> <relative-file> <dest-root>
  local t="$3/$2" how rc
  if [ "$3" = "$dst" ] && [ "$2" = "PROGRESS.md" ] && old_log; then
    if [ ! -e "$t" ] && [ ! -L "$t" ]; then
      echo "skip: PROGRESS.md (this repo already keeps its log in .claude/PROGRESS.md. An unattended session cannot write there: $here/docs/daily-use.md says how to move it)"; skipped=$((skipped + 1)); return
    fi
    echo "note: this repo has two progress logs: PROGRESS.md and .claude/PROGRESS.md. The one CLAUDE.md or AGENTS.md names alone counts. Else PROGRESS.md counts only with a \"Blocked / needs the owner\" heading, as the kit's log has, else .claude/PROGRESS.md. Naming the log in CLAUDE.md settles it."
  fi
  if [ -e "$t" ] || [ -L "$t" ]; then
    # Meant to be filled in, so a difference is expected and not worth a look.
    if [ "$2" = STANDING-RULES.md ]; then echo "skip (exists, your rules): STANDING-RULES.md"; skipped=$((skipped + 1)); return; fi
    if [ -f "$t" ] && cmp -s "$1/$2" "$t"; then how="same as the kit"; else how="differs from the kit"; differ=$((differ + 1)); fi
    echo "skip (exists, $how): ${t#$dst/}"; skipped=$((skipped + 1)); return
  fi
  if [ "$dry" = 0 ]; then
    rc=0; safe_copy "$1/$2" "$t" || rc=$?
    # Another run put the file there between the look and the copy: it is theirs, not an addition of this run.
    if [ "$rc" = 2 ]; then echo "skip (exists, appeared meanwhile): ${t#$dst/}"; skipped=$((skipped + 1)); return; fi
    [ "$rc" = 0 ] || fail "could not write ${t#$dst/}."
  fi
  echo "$add_word: ${t#$dst/}"; added=$((added + 1))
}
# True when CLAUDE.md holds nothing but the line @AGENTS.md (blank lines allowed), or is AGENTS.md itself.
imports_agents() {
  [ -e "$dst/AGENTS.md" ] || return 1
  [ "$dst/CLAUDE.md" -ef "$dst/AGENTS.md" ] && return 0
  [ -f "$dst/CLAUDE.md" ] && [ "$(grep -v '^[[:space:]]*$' "$dst/CLAUDE.md" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')" = "@AGENTS.md" ]
}
# True when the file at <path> is an earlier version of the kit's CLAUDE.md template (listed in kit/template-claude-md.cksums).
old_template() {
  [ -f "$1" ] && [ -f "$here/kit/template-claude-md.cksums" ] || return 1
  local sum; sum=$(cksum < "$1" | awk '{print $1" "$2}')
  grep -q "^$sum " "$here/kit/template-claude-md.cksums"
}
tmpd="$(mktemp -d "${TMPDIR:-/tmp}/scaffold-new.XXXXXX")"; trap 'rm -rf "$tmpd"; [ -z "$curtmp" ] || rm -f "$curtmp"' EXIT
listfile="$tmpd/list"
# A folder of the repo that is a symlink (.claude, docs, docs/adr, docs/personas) would take the kit's files to wherever it points, so stop
# before anything is written. A symlink as a file is another matter: it is a file that exists and is skipped, as before.
{ for s in $sets; do kit_list "$s"; done; if [ "$personas" = 1 ]; then kit_list kit/personas | sed 's|^|docs/personas/|'; fi; echo .claude/scaffold-version; } | while IFS= read -r f; do
  p=${f%/*}; [ "$p" != "$f" ] || continue
  while :; do [ ! -L "$dst/$p" ] || echo "$p"; case "$p" in */*) p=${p%/*} ;; *) break ;; esac; done
done | sort -u > "$tmpd/links"
if [ -s "$tmpd/links" ]; then
  while IFS= read -r p; do echo "error: $dst/$p is a symlink, so the kit's files would be written to wherever it points, outside this repo." >&2; done < "$tmpd/links"
  echo "Replace the link with a real folder (or run the kit from the folder it points to), then run this again. Nothing was changed." >&2
  exit 1
fi
# A folder that cannot be written makes the first mkdir or cp fail with its own message, half way, and a dry run would promise what a real
# run cannot do. Say it once, naming the folder, before anything is written or listed. Only a folder this run would write into counts: a
# kit file that is missing there, or a temp file of a killed run to remove. A read-only folder that has nothing to take stays as it is.
# A folder that does not exist yet is made inside the nearest one that does, so that one is the folder looked at.
{ { for s in $sets; do kit_list "$s"; done; if [ "$personas" = 1 ]; then kit_list kit/personas | sed 's|^|docs/personas/|'; fi; echo .claude/scaffold-version
    # The template goes to .claude/scaffold-CLAUDE.md when CLAUDE.md exists and is not the template (or an older one), or AGENTS.md exists.
    for s in $sets; do
      kit_list "$s" | grep -qx CLAUDE.md || continue
      if [ -f "$dst/CLAUDE.md" ] && [ ! -r "$dst/CLAUDE.md" ]; then :
      elif [ -f "$dst/CLAUDE.md" ] && cmp -s "$here/$s/CLAUDE.md" "$dst/CLAUDE.md"; then :
      elif old_template "$dst/CLAUDE.md"; then
        # Replaced, so the repo folder takes a write: a name that does not exist makes the loop below look at that folder.
        [ -L "$dst/CLAUDE.md" ] || echo CLAUDE.md.scaffold-tmp.new
      elif [ -e "$dst/CLAUDE.md" ] || [ -L "$dst/CLAUDE.md" ] || [ -e "$dst/AGENTS.md" ] || [ -L "$dst/AGENTS.md" ]; then echo .claude/scaffold-CLAUDE.md; fi
    done
  } | while IFS= read -r f; do
    t="$dst/$f"
    if [ "$f" = PROGRESS.md ] && [ ! -e "$t" ] && [ ! -L "$t" ] && old_log; then continue; fi
    if [ ! -e "$t" ] && [ ! -L "$t" ]; then echo "$t"; continue; fi
    for g in "$t".scaffold-tmp.*; do [ -f "$g" ] && [ ! -L "$g" ] && { echo "$g"; break; }; done
  done; } | while IFS= read -r t; do
  d=${t%/*}; while [ ! -e "$d" ] && [ ! -L "$d" ] && [ "$d" != / ] && [ -n "$d" ]; do d=${d%/*}; done
  echo "${d:-/}"
done | sort -u > "$tmpd/wdirs"
while IFS= read -r d; do
  [ -d "$d" ] && [ ! -w "$d" ] || continue
  echo "error: $d cannot be written (no permission, or a read-only folder), and this run has to add files there. Make it writable (chmod u+w \"$d\") and run this again. Nothing was changed." >&2; exit 1
done < "$tmpd/wdirs"
# A run that was killed (kill -9, a power cut) leaves <file>.scaffold-tmp.<pid> next to the file it was writing, where it could get committed.
# Remove those for the files this run would write: a regular file, not a symlink, a pid that no process has, and older than 5 minutes.
# Where ps -p is not supported (busybox) or cannot see the process (a container), a run that is still alive would look gone: its young
# temp file stays. A dry run only says what it would remove.
sweep_tmp() {
  local rel f pid word="removed"
  command -v ps >/dev/null 2>&1 || return 0   # without ps nobody can say that a process is gone: remove nothing
  [ "$dry" = 0 ] || word="would remove"
  { for s in $sets; do kit_list "$s"; done; if [ "$personas" = 1 ]; then kit_list kit/personas | sed 's|^|docs/personas/|'; fi; echo .claude/scaffold-version; echo .claude/scaffold-CLAUDE.md; echo .claude/PROGRESS.md; } | while IFS= read -r rel; do
    for f in "$dst/$rel".scaffold-tmp.*; do
      [ -f "$f" ] && [ ! -L "$f" ] || continue
      pid=${f##*.scaffold-tmp.}
      case "$pid" in ''|*[!0-9]*) continue ;; esac
      ps -p "$pid" >/dev/null 2>&1 && continue
      [ -n "$(find "$f" -prune -mmin +4 2>/dev/null)" ] || continue
      if [ "$dry" = 0 ]; then rm -f "$f" || continue; fi
      echo "$word: ${f#$dst/} (left behind by a run that was killed)"
    done
  done
}
sweep_tmp
for s in $sets; do
  kit_list "$s" > "$listfile"
  while read -r f; do
    if [ "$f" = "CLAUDE.md" ]; then
      if [ -f "$dst/CLAUDE.md" ] && [ ! -r "$dst/CLAUDE.md" ]; then
        # Not read, not compared, not replaced: the kit cannot tell what is in it.
        echo "skip (not readable): CLAUDE.md. Left alone: fix its permissions and run this again."; skipped=$((skipped + 1)); unread=1; continue
      elif [ -f "$dst/CLAUDE.md" ] && cmp -s "$here/$s/$f" "$dst/CLAUDE.md"; then
        : # still the current template: copy() below reports it as the same as the kit
      elif old_template "$dst/CLAUDE.md"; then
        # Nothing of yours is in it. A symlink is left alone: the file behind it may be shared.
        if [ -L "$dst/CLAUDE.md" ]; then echo "skip (exists, unchanged template of an older kit, a symlink): CLAUDE.md"; skipped=$((skipped + 1)); continue; fi
        if [ "$dry" = 0 ]; then
          curtmp="$dst/CLAUDE.md.scaffold-tmp.$$"
          { cp -p "$here/$s/$f" "$curtmp" && mv -f "$curtmp" "$dst/CLAUDE.md"; } || { rm -f "$curtmp"; curtmp=""; fail "could not update CLAUDE.md."; }
          curtmp=""
        fi
        echo "$update_word: CLAUDE.md (it was the unchanged template of an older kit)"; updated=$((updated + 1)); continue
      elif [ -e "$dst/CLAUDE.md" ] || [ -L "$dst/CLAUDE.md" ]; then
        claudify=1
        if imports_agents; then target=AGENTS.md; why="CLAUDE.md only imports AGENTS.md, so the rules live there"; else why="CLAUDE.md exists"; fi
      elif [ -e "$dst/AGENTS.md" ] || [ -L "$dst/AGENTS.md" ]; then
        claudify=1; target=AGENTS.md; why="AGENTS.md exists and CLAUDE.md does not, so no CLAUDE.md was created"
      fi
      if [ "$claudify" = 1 ]; then
        if [ -e "$dst/.claude/scaffold-CLAUDE.md" ] || [ -L "$dst/.claude/scaffold-CLAUDE.md" ]; then echo "skip (exists): .claude/scaffold-CLAUDE.md, a merge may be in progress"; skipped=$((skipped + 1)); continue; fi
        if [ "$dry" = 0 ]; then
          rc=0; safe_copy "$here/$s/$f" "$dst/.claude/scaffold-CLAUDE.md" || rc=$?
          if [ "$rc" = 2 ]; then echo "skip (exists, appeared meanwhile): .claude/scaffold-CLAUDE.md, a merge may be in progress"; skipped=$((skipped + 1)); continue; fi
          [ "$rc" = 0 ] || fail "could not write .claude/scaffold-CLAUDE.md."
        fi
        echo "$why: template $saved_word as .claude/scaffold-CLAUDE.md, nothing merged"; added=$((added + 1)); continue
      fi
    fi
    copy "$here/$s" "$f" "$dst"
  done < "$listfile"
done
if [ "$personas" = 1 ]; then
  kit_list kit/personas > "$listfile"
  while read -r f; do
    # The README and the figure travel with the personas but are not personas.
    case "$f" in README.md) ;; *.md) pers=$((pers + 1)) ;; esac
    copy "$here/kit/personas" "$f" "$dst/docs/personas"
  done < "$listfile"
fi

# Which kit the files came from: the version, plus the short SHA when the kit folder is a git checkout.
ver=$(head -1 "$here/VERSION" 2>/dev/null | tr -d '[:space:]') || ver=""
[ -n "$ver" ] || ver=unknown
sha=""
if command -v git >/dev/null 2>&1; then
  top=$(git -C "$here" rev-parse --show-toplevel 2>/dev/null) || top=""
  if [ -n "$top" ] && [ "$top" = "$(cd "$here" && pwd -P)" ]; then sha=$(git -C "$here" rev-parse --short HEAD 2>/dev/null) || sha=""; fi
fi
cur="$ver${sha:+ $sha}"; vf="$dst/.claude/scaffold-version"
if [ -e "$vf" ] || [ -L "$vf" ]; then
  # Not a kit file: not compared, not counted. Line 1 is what the repo was set up with, line 2 (if any) the last update.
  first=""; second=""
  if [ -f "$vf" ]; then { IFS= read -r first || true; IFS= read -r second || true; } < "$vf"; fi
  recorded=$first; case "$second" in "updated with "*" on "*) recorded=${second#updated with }; recorded=${recorded%% on *} ;; esac
  if [ -n "$first" ] && [ "$recorded" != "$cur" ]; then
    echo "version note: this repo was set up with $first, the kit running now is $cur."
    if [ "$dry" = 0 ] && [ $((added + updated)) -gt 0 ] && [ -f "$vf" ] && [ ! -L "$vf" ]; then
      printf '%s\nupdated with %s on %s\n' "$first" "$cur" "$(date +%Y-%m-%d)" > "$tmpd/note" && cat "$tmpd/note" > "$vf"
      echo "version note: .claude/scaffold-version now also says: updated with $cur."
    fi
  fi
else
  if [ "$dry" = 0 ]; then mkdir -p "$dst/.claude"; printf '%s\n' "$cur" > "$vf"; fi
  echo "$add_word: .claude/scaffold-version"; added=$((added + 1))
fi

echo
if [ "$dry" = 1 ]; then
  note=""; [ "$updated" = 0 ] || note=", $updated would be updated (an unchanged kit template)"
  echo "Dry run: $added file(s) would be added to $dst, $skipped would be skipped because they already exist$note. Nothing was written."
elif [ "$updated" = 0 ]; then
  echo "What happened: $added file(s) added to $dst, $skipped skipped because they already exist (nothing was overwritten)."
else
  echo "What happened: $added file(s) added to $dst, $skipped skipped because they already exist, $updated unchanged kit template updated (no file of yours was overwritten)."
fi
[ "$differ" -gt 0 ] && echo "$differ of the skipped file(s) differ from the kit copy: those are worth a look. The others are the same as the kit."
[ "$dry" = 1 ] && exit 0
echo "What next:"
if [ -z "$sets" ]; then
  echo "  Review personas only: no CLAUDE.md or other kit files were added, only the version note .claude/scaffold-version."
else
  case " $sets " in *" template "*)
    if [ "$unread" = 1 ]; then
  echo "  CLAUDE.md is not readable, so the kit left it alone. Fix its permissions, then run this again."
elif [ "$claudify" = 1 ]; then
  echo "  In a Claude session in that repo:"
  echo "  Claudify this repo: merge .claude/scaffold-CLAUDE.md into the existing $target. Keep what is repo-specific, drop duplicates and rules that contradict each other (ask me when two conflict), move feature specs and long reference to docs/ with a pointer, stay under ~1,500 words, then delete .claude/scaffold-CLAUDE.md. Keep the line @STANDING-RULES.md. Show me the diff before you commit."
  if [ ! -e "$dst/CLAUDE.md" ] && [ ! -L "$dst/CLAUDE.md" ]; then echo "  Claude Code reads CLAUDE.md, not AGENTS.md. This repo has no CLAUDE.md: add one that holds only the line @AGENTS.md."; fi
else
  echo "  Open Claude in that repo and say:"
  echo "  Fill in CLAUDE.md from what you see in this repo. Keep it under 1,500 words. Ask me for the boundaries."
  echo "  (Or fill it in by hand: replace every <...>.)"
    fi ;;
  esac
fi
if [ "$docs" = 1 ]; then echo "  Decisions and docs: copy docs/brief-template.md to docs/brief.md (or docs/briefs/<topic>.md) and fill that copy in. For a decision, copy docs/adr/000-template.md to docs/adr/001-<title>.md, and add .claude/check-adrs.sh to your test command or CI."; fi
if [ "$golden" = 1 ]; then echo "  Golden cases: read .claude/golden/README.md, replace the example case with your own, then GOLDEN=1 .claude/golden/run.sh. It spends real tokens and refuses to run without GOLDEN=1 (or --yes). Commit the folder."; fi
if [ "$pers" -gt 0 ]; then echo "  docs/personas/ ($pers review personas, plus a README and a figure) is part of your repo now: commit it so reviewers share it."; fi
if [ "$run" = 1 ]; then
  echo "  Run kit: .claude/ci-green.sh and .claude/gate.sh need the gh CLI logged in (gh auth login)."
  echo "  Set the per-repo defaults of the gate in .claude/gate.conf (CI_CHECK, CI_APPROVAL_LABEL), and run the gate from a detached worktree of the default branch ($here/docs/run-kit.md, The gate worktree)."
  echo "  CI_CHECK ships commented out. Without it the gate counts every check, so a PR that deletes the failing job gets GREEN. Set it to your summary check before agents open PRs."
fi
exit 0
