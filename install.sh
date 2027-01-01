#!/usr/bin/env bash
# Usage: install.sh [--update | --check | --uninstall | --help]
# Run it once per machine. It installs the agents, personas, skills, hooks, an output style and the status line into ~/.claude.
#   install.sh              add what is missing, overwrite nothing
#   install.sh --check      change nothing, say for each kit file whether it is the same, missing or different
#   install.sh --update     replace the kit files you changed (the old copy is saved first), add the missing ones
#   install.sh --uninstall  remove the kit files you have not changed (the kit copy, or an older kit version that the manifest lists)
# The output style (Direct) is installed but not switched on: see docs/reference.md.
# The details of each mode follow.
# No option: adds what is missing and never overwrites. A file that already exists is listed as skipped, and the closing
#   text says how many of those differ from the kit. An existing settings.json is never touched: the kit's settings are
#   saved as ~/.claude/settings.scaffold.json, with a prompt for merging them. A settings.json that is already the kit's
#   own file is reported as up to date, with nothing to merge. A folder or a symlink in the place of settings.scaffold.json
#   is left alone, as with --update.
#   Without a settings.json, the kit's file becomes yours. Before it is written, the script lists what it sets: model opus
#   at medium effort, Haiku for subagents without a model, compaction and tool search, the hooks and status line, and empty
#   commit and PR sign-off lines. The same goes for --update in a home folder without one.
# --check: changes nothing. Prints same, missing, differs or not a regular file for each kit file. Exit 0 when all are the same, 1 when not.
# --update: moves a file that differs to ~/.claude/backups/scaffold-<date>-<time>/ (same path below it) and puts the kit copy
#   in its place. The backup folder is named on screen before the first move. Missing files are added. An existing
#   settings.json is never touched. Files that are symlinks, and files in a folder that is a symlink, are skipped.
# --uninstall: removes only the files this kit installed that you have not changed: still identical to the kit copy, or identical to
#   the copy an earlier run installed, which ~/.claude/scaffold-manifest records (the manifest is trusted: a file whose checksum matches
#   its entry counts as untouched). Files you changed are kept and listed. Nothing else in ~/.claude is touched.
# Install, --update and --uninstall also remove a temp file that a killed run left next to a kit file (<file>.scaffold-tmp.<pid>, and
#   scaffold-manifest.tmp.<pid>) when no process with that pid runs and the file is older than 5 minutes. Only names built from the kit's own paths are looked at.
# ~/.claude/scaffold-version records the kit version (VERSION, plus the short git SHA of a checkout). Install writes it when it is missing,
#   --update rewrites it, --check prints it next to the kit's, --uninstall removes it.
# Works on macOS (bash 3.2, BSD tools) and Linux (GNU tools). Run it with bash: bash install.sh
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -eu
# An exported CDPATH makes cd print the folder, which would put two lines into $here.
unset CDPATH
here="$(cd -- "$(dirname -- "$0")" >/dev/null && pwd)"
TAB="$(printf '\t')"

mode=install
for arg in "$@"; do
  case "$arg" in
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    --uninstall|--update|--check)
      m="${arg#--}"
      if [ "$mode" != install ]; then echo "error: use only one of --update, --check, --uninstall (try --help)" >&2; exit 2; fi
      mode="$m" ;;
    *) echo "error: unknown option: $arg (try --help)" >&2; exit 2 ;;
  esac
done

# An empty HOME would put everything in /.claude. An unset one is the same mistake, and set -u would stop with a bash message.
[ -n "${HOME:-}" ] || { echo "error: HOME is empty or not set, so there is no ~/.claude to install into. Set HOME to your home folder and run this again. Nothing was changed." >&2; exit 1; }
C="$HOME/.claude"
NL="$(printf '\nx')"; NL="${NL%x}"
case "$HOME" in *"$NL"*) echo "error: \$HOME contains a newline, which this script cannot handle. Nothing was changed." >&2; exit 1 ;; esac
case "$here" in *"$NL"*) echo "error: the scaffold folder path contains a newline, which this script cannot handle. Nothing was changed." >&2; exit 1 ;; esac

case "$here" in *"$TAB"*) echo "error: the scaffold folder path contains a tab, which this script cannot handle. Nothing was changed." >&2; exit 1 ;; esac
# Run as root with a user's HOME (sudo keeps HOME on macOS) it would leave root-owned files in ~/.claude, and that user could not write them any more.
if [ "$mode" != check ] && [ "$(id -u 2>/dev/null)" = 0 ] && [ -d "$HOME" ] && [ -z "$(find "$HOME" -maxdepth 0 -user root 2>/dev/null)" ]; then
  echo "error: this runs as root, but $HOME belongs to another user, so the files in ~/.claude would belong to root. Run it as that user, without sudo. Nothing was changed." >&2; exit 1
fi

[ -d "$here/kit" ] || { echo "error: $here/kit not found. Run install.sh from inside the scaffold folder." >&2; exit 1; }

# --- prerequisites (install and update) ---
if [ "$mode" = install ] || [ "$mode" = update ]; then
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

# The kit version: the first line of VERSION, plus the short SHA when this folder is the top of a git checkout. Never fails without git.
kit_version() {
  local v sha="" top
  v=$(head -1 "$here/VERSION" 2>/dev/null | tr -d '[:space:]') || v=""
  [ -n "$v" ] || v=unknown
  if command -v git >/dev/null 2>&1; then
    top=$(git -C "$here" rev-parse --show-toplevel 2>/dev/null) || top=""
    if [ -n "$top" ] && [ "$top" = "$(cd "$here" && pwd -P)" ]; then sha=$(git -C "$here" rev-parse --short HEAD 2>/dev/null) || sha=""; fi
  fi
  printf '%s' "$v${sha:+ $sha}"
}
vfile="$C/scaffold-version"
# <overwrite 0|1>: write the version note. A symlink or a folder in its place is left alone.
write_version() {
  if [ -L "$vfile" ] || { [ -e "$vfile" ] && { [ ! -f "$vfile" ] || [ "$1" = 0 ]; }; }; then return 0; fi
  mkdir -p "$C" && printf '%s\n' "$(kit_version)" > "$vfile" || echo "warning: could not write ~/.claude/scaffold-version" >&2
  return 0
}

# Said before a new ~/.claude/settings.json is written from the kit, so nobody learns what it sets afterwards.
settings_notice() {
  echo "No ~/.claude/settings.json yet, so the kit's file is written there. It sets:"
  echo "  - model opus at medium effort"
  echo "  - Haiku for subagents that have no model of their own (CLAUDE_CODE_SUBAGENT_MODEL=haiku)"
  echo "  - compaction at 30% of a 1M-token window, and tool search on"
  echo "  - the three hooks and the status line"
  echo "  - one permission rule: reading the review personas in ~/.claude/personas/ without asking"
  echo "  - empty commit and PR sign-off lines (no attribution trailer)"
  echo "Change what does not fit you in ~/.claude/settings.json afterwards."
}

# Said when your settings.json does not run the agent guard: the file is installed, but nothing calls it until you add the entry.
guardoff=0
guard_notice() {
  local f="$qh/kit/settings.example.json"
  [ -f "$C/hooks/agent-guard.sh" ] && [ -f "$C/settings.json" ] && ! grep -q "agent-guard.sh" "$C/settings.json" 2>/dev/null || return 0
  [ -f "$C/settings.scaffold.json" ] && f="~/.claude/settings.scaffold.json"
  guardoff=1
  echo "The agent guard (hooks/agent-guard.sh) is installed but off: your settings.json does not run it. Add the PreToolUse entry with matcher Bash from $f."
}

# Said when your settings.json denies the installed personas, or does not list the rule that allows them. Only the exact rule is
# looked for: another rule of yours may allow the folder too, so the second notice claims no refusal.
personas_notice() {
  local rule='Read(~/.claude/personas/**)'
  [ -d "$C/personas" ] && [ -f "$C/settings.json" ] || return 0
  if jq -e --arg r "$rule" '.permissions.deny | index($r)' "$C/settings.json" >/dev/null 2>&1; then
    echo "Your settings.json denies reading the review personas: $rule is under permissions.deny, and a deny rule wins over an allow rule. Remove it there if the reviewer should read the installed personas."
  elif ! jq -e --arg r "$rule" '.permissions.allow | index($r)' "$C/settings.json" >/dev/null 2>&1; then
    echo "Your settings.json does not list the rule $rule under permissions.allow. Unless another rule of yours already allows that folder, the reviewer is asked or refused when it reads a persona there."
  fi
}

# Said when settings.json is the kit's own file but an earlier run left a settings.scaffold.json behind. Never deleted here.
scaffold_leftover() {
  if [ -e "$C/settings.scaffold.json" ] || [ -L "$C/settings.scaffold.json" ]; then
    echo "~/.claude/settings.scaffold.json is left over from an earlier run: your settings.json is the kit's own file now, so you can delete it."
  fi
}

# The review personas, with their README and figure. Not under agents/: they would be listed as agents there.
persona_files=("$here"/kit/personas/*.md "$here"/kit/personas/*.svg "$here"/kit/personas/*/*.md)
# What the kit installs, one "source<TAB>destination" pair per line.
plan() {
  local f
  for f in "$here"/kit/agents/*.md; do [ -e "$f" ] && printf '%s\t%s\n' "$f" "$C/agents/$(basename "$f")"; done
  for f in "$here"/kit/skills/*/SKILL.md; do [ -e "$f" ] && printf '%s\t%s\n' "$f" "$C/skills/$(basename "$(dirname "$f")")/SKILL.md"; done
  for f in "$here"/kit/hooks/*.sh;  do [ -e "$f" ] && printf '%s\t%s\n' "$f" "$C/hooks/$(basename "$f")"; done
  for f in "$here"/kit/output-styles/*.md; do [ -e "$f" ] && printf '%s\t%s\n' "$f" "$C/output-styles/$(basename "$f")"; done
  for f in "${persona_files[@]}"; do [ -e "$f" ] && printf '%s\t%s\n' "$f" "$C/personas/${f#"$here/kit/personas/"}"; done
  printf '%s\t%s\n' "$here/kit/lib/statusline-cost.sh" "$C/lib/statusline-cost.sh"
  printf '%s\t%s\n' "$here/kit/lib/review-needed.sh" "$C/lib/review-needed.sh"
  printf '%s\t%s\n' "$here/kit/lib/statusline-command.sh" "$C/statusline-command.sh"
  printf '%s\t%s\n' "$here/kit/settings.example.json" "$C/settings.json"
  printf '%s\t%s\n' "$here/kit/settings.example.json" "$C/settings.scaffold.json"
  return 0
}

curtmp=""
planfile="$(mktemp "${TMPDIR:-/tmp}/scaffold-plan.XXXXXX")"; trap 'rm -f "$planfile"; [ -z "$curtmp" ] || rm -f "$curtmp"' EXIT
plan > "$planfile"

# same, missing or differs: how the file at <dest> compares with the kit copy <src>
status() {
  if [ ! -e "$2" ] && [ ! -L "$2" ]; then echo missing
  elif [ -f "$2" ] && cmp -s "$1" "$2"; then echo same
  else echo differs; fi
}
rel() { printf '%s' "${1#"$HOME"/}"; }
qh=$(printf '%q' "$here")
# true when a folder between ~/.claude and <dest> is a symlink (~/.claude itself may be one): a write there would land somewhere else
parent_link() {
  local d=${1%/*}
  while [ "$d" != "$C" ] && [ "$d" != "" ] && [ "$d" != / ]; do [ -L "$d" ] && return 0; d=${d%/*}; done
  return 1
}
# Copy <src> to <dest> through a temp file in the same folder, so a copy that stops half way (a full disk) never leaves a cut-off <dest>
# that a later run would take for the user's file. <new> 1: never replace an existing <dest>. Returns 0 done, 1 failed, 2 <dest> showed up meanwhile.
safe_cp() { # <src> <dest> <new 0|1> [cp options]
  local src=$1 dest=$2 new=$3; shift 3
  curtmp="$dest.scaffold-tmp.$$"
  if ! cp "$@" "$src" "$curtmp"; then rm -f "$curtmp"; curtmp=""; return 1; fi
  if [ "$new" = 1 ]; then
    # mv -n that skips exits 0 on BSD and macOS, and non-zero on coreutils 9.2 and later: the temp file still being there is the sign, not the exit code.
    mverr=$(mv -n "$curtmp" "$dest" 2>&1) || true
    if [ -e "$curtmp" ]; then
      rm -f "$curtmp"; curtmp=""
      if [ -e "$dest" ] || [ -L "$dest" ]; then return 2; fi
      [ -z "$mverr" ] || echo "$mverr" >&2
      return 1
    fi
    # The temp file is gone and nothing is at the destination: it vanished, so the file was not written.
    if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then curtmp=""; [ -z "$mverr" ] || echo "$mverr" >&2; return 1; fi
  else
    mv -f "$curtmp" "$dest" || { rm -f "$curtmp"; curtmp=""; return 1; }
  fi
  curtmp=""; return 0
}
# --- what the kit installed: ~/.claude/scaffold-manifest, one "<cksum> <size><TAB><path below ~/.claude>" per kit file, so a later
# --uninstall or --update can tell a file the kit put there (an older kit version) from one you changed.
mfile="$C/scaffold-manifest"
sum_of() { { cksum < "$1"; } 2>/dev/null | awk '{ print $1 " " $2 }'; }
manifest_get() { # <dest>: the cksum the manifest holds for the file, nothing when it has none
  [ -f "$mfile" ] && [ ! -L "$mfile" ] || return 0
  awk -F "$TAB" -v p="${1#"$C"/}" '$2 == p { print $1; exit }' "$mfile"
}
# A file that is the kit copy now is listed with that cksum. A file you changed keeps the entry an earlier run wrote, so it still counts as yours.
write_manifest() {
  local src dest was tmpm="$mfile.tmp.$$"
  { [ -L "$mfile" ] || { [ -e "$mfile" ] && [ ! -f "$mfile" ]; }; } && return 0
  {
    while IFS="$TAB" read -r src dest; do
      case "$dest" in "$C/settings.scaffold.json") continue ;; esac
      parent_link "$dest" && continue
      if [ "$(status "$src" "$dest")" = same ]; then printf '%s\t%s\n' "$(sum_of "$src")" "${dest#"$C"/}"
      elif [ -f "$dest" ] && [ ! -L "$dest" ]; then
        was=$(manifest_get "$dest"); [ -z "$was" ] || printf '%s\t%s\n' "$was" "${dest#"$C"/}"
      fi
    done < "$planfile"
  } > "$tmpm" 2>/dev/null && mv -f "$tmpm" "$mfile" 2>/dev/null || { rm -f "$tmpm"; echo "warning: could not write ~/.claude/scaffold-manifest" >&2; }
  return 0
}

# A run that was killed (kill -9, a power cut) leaves its temp file next to the kit file it was writing. Remove those, for the kit's own
# destinations only: the name has to be "<kit file>.scaffold-tmp.<digits>" or "<manifest>.tmp.<digits>", a regular file, and no process with
# that number may run, and it has to be older than 5 minutes: where ps -p is not supported (busybox) or cannot see the process (a
# container), a running install would look gone, and its young temp file stays. A folder that is a symlink is not looked into.
sweep_tmp() {
  local dest f pid
  command -v ps >/dev/null 2>&1 || return 0   # without ps nobody can say that a process is gone: remove nothing
  { while IFS="$TAB" read -r _ dest; do printf '%s.scaffold-tmp.\n' "$dest"; done < "$planfile"; printf '%s.tmp.\n' "$mfile"; } | while IFS= read -r stem; do
    case "$stem" in "$C"/*) ;; *) continue ;; esac
    parent_link "$stem" && continue
    for f in "$stem"*; do
      [ -f "$f" ] && [ ! -L "$f" ] || continue
      pid=${f#"$stem"}
      case "$pid" in ''|*[!0-9]*) continue ;; esac
      # kill -0 would also fail for a live process of another user ("not permitted"), and its temp file would go: ask ps instead.
      ps -p "$pid" >/dev/null 2>&1 && continue
      # find says nothing for a file younger than 5 minutes, and nothing where -mmin is not known: both leave the file alone.
      [ -n "$(find "$f" -prune -mmin +4 2>/dev/null)" ] || continue
      rm -f "$f" && echo "removed: $(rel "$f") (left behind by a run that was killed)"
    done
  done
}
# A folder that cannot be written makes the first mkdir or cp fail with its own message and no summary. Say it once, before anything is
# written. Only a folder this run would write into counts: a kit file that is missing there, one that --update replaces (and then
# ~/.claude/backups), a temp file of a killed run to remove, a file --uninstall removes. A read-only folder that has nothing to take stays
# as it is. A folder that does not exist yet is made inside the nearest one that does: that one is looked at.
preflight() {
  local src dest st d haveset=0 scafrel=0 was g
  { [ -e "$C/settings.json" ] || [ -L "$C/settings.json" ]; } && haveset=1
  [ "$haveset" = 1 ] && [ "$(status "$here/kit/settings.example.json" "$C/settings.json")" != same ] && scafrel=1
  {
    while IFS="$TAB" read -r src dest; do
      parent_link "$dest" && continue
      st=$(status "$src" "$dest")
      for g in "$dest".scaffold-tmp.*; do [ -f "$g" ] && [ ! -L "$g" ] && { echo "$dest"; break; }; done
      case "$dest" in
        "$C/settings.json") [ "$mode" != uninstall ] && [ "$st" = missing ] && echo "$dest"; continue ;;
        "$C/settings.scaffold.json")
          [ "$mode" != uninstall ] && [ "$scafrel" = 1 ] && { [ ! -e "$dest" ] || { [ -f "$dest" ] && [ ! -L "$dest" ]; }; } && { [ "$mode" = install ] || [ "$st" != same ]; } && echo "$dest"
          continue ;;
      esac
      case "$mode" in
        uninstall)
          [ -f "$dest" ] && [ ! -L "$dest" ] || continue
          was=""; cmp -s "$src" "$dest" || { was=$(manifest_get "$dest"); [ "$was" = "$(sum_of "$dest")" ] || was=""; cmp -s "$src" "$dest" || [ -n "$was" ] || continue; }
          echo "$dest" ;;
        *)
          if [ "$st" = missing ]; then echo "$dest"
          elif [ "$mode" = update ] && [ "$st" = differs ] && [ -f "$dest" ] && [ ! -L "$dest" ]; then echo "$dest"; echo "$C/backups/x"; fi ;;
      esac
    done < "$planfile"
    if [ "$mode" = uninstall ]; then
      [ -f "$vfile" ] && [ ! -L "$vfile" ] && echo "$vfile"
      [ -f "$mfile" ] && [ ! -L "$mfile" ] && echo "$mfile"
    fi
  } | while IFS= read -r dest; do
    d=${dest%/*}; while [ ! -e "$d" ] && [ ! -L "$d" ] && [ "$d" != / ] && [ -n "$d" ]; do d=${d%/*}; done
    echo "${d:-/}"
  done | sort -u > "$planfile.dirs"
  while IFS= read -r d; do
    [ -d "$d" ] && [ ! -w "$d" ] || continue
    rm -f "$planfile.dirs"
    echo "error: $d cannot be written (no permission, or a read-only folder), and this run has to write there. Make it writable (chmod u+w \"$d\") and run this again. Nothing was changed." >&2; exit 1
  done < "$planfile.dirs"
  rm -f "$planfile.dirs"
}
if [ "$mode" != check ]; then preflight; sweep_tmp; fi

if [ "$mode" = check ]; then
  if [ -f "$vfile" ] && [ ! -L "$vfile" ]; then inst_v="$(head -1 "$vfile")"; else inst_v="not recorded (no ~/.claude/scaffold-version)"; fi
  echo "kit version: $(kit_version)"
  echo "installed:   $inst_v"
  echo
  same=0; missing=0; differs=0; notfile=0; linked=0; haveset=0
  { [ -e "$C/settings.json" ] || [ -L "$C/settings.json" ]; } && haveset=1
  # settings.scaffold.json only matters when your settings.json is not the kit file itself.
  scafrel=0; [ "$haveset" = 1 ] && [ "$(status "$here/kit/settings.example.json" "$C/settings.json")" != same ] && scafrel=1
  while IFS="$TAB" read -r src dest; do
    case "$dest" in
      "$C/settings.json") if [ "$haveset" = 1 ]; then echo "yours: $(rel "$dest") (never compared)"; continue; fi ;;
      "$C/settings.scaffold.json") [ "$scafrel" = 1 ] || continue ;;
    esac
    if parent_link "$dest"; then echo "skipped: $(rel "$dest") (folder is a symlink)"; linked=$((linked + 1)); continue; fi
    st="$(status "$src" "$dest")"
    # --update leaves a folder, or a symlink to something that differs, alone, so it is not a "differs" for you to fix with --update.
    if [ "$st" = differs ] && { [ -L "$dest" ] || [ ! -f "$dest" ]; }; then st="not a regular file"; fi
    echo "$st: $(rel "$dest")"
    case "$st" in same) same=$((same + 1)) ;; missing) missing=$((missing + 1)) ;; differs) differs=$((differs + 1)) ;; *) notfile=$((notfile + 1)) ;; esac
  done < "$planfile"
  echo
  line="$same same, $missing missing, $differs differ from the kit copy"
  [ "$notfile" -gt 0 ] && line="$line, $notfile not a regular file"
  [ "$linked" -gt 0 ] && line="$line, $linked skipped (folder is a symlink)"
  echo "$line. Nothing was changed."
  if [ "$notfile" -gt 0 ]; then
    echo "Needs fixing by hand: a folder, or a symlink to something that differs, sits where a kit file belongs. --update skips it."
  fi
  if [ "$linked" -gt 0 ]; then
    echo "Skipped files are in a folder that is a symlink. Neither --check nor --update looks there: compare them by hand."
  fi
  if [ "$differs" -gt 0 ]; then
    echo "Next: bash $qh/install.sh --update (your copy of each file that differs is saved first, missing files are added)."
  elif [ "$missing" -gt 0 ]; then
    echo "Next: bash $qh/install.sh (adds the missing files, changes nothing else)."
  elif [ "$notfile" -eq 0 ] && [ "$linked" -eq 0 ]; then
    echo "Everything is the same as the kit. Nothing to do."
  fi
  [ $((missing + differs + notfile + linked)) -eq 0 ]; exit
fi

if [ "$mode" = uninstall ]; then
  removed=0; kept=0; absent=0; keptlist=""; linked=0; olds=0; removedrel=""
  while IFS="$TAB" read -r src dest; do
    if parent_link "$dest"; then echo "skip (folder is a symlink): $(rel "$dest")"; linked=$((linked + 1)); continue; fi
    if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then absent=$((absent + 1)); continue; fi
    # The kit copy, or the copy an earlier run installed (the manifest holds its cksum) when you have not changed it since.
    was=""; if [ -f "$dest" ] && [ ! -L "$dest" ] && ! cmp -s "$src" "$dest"; then was=$(manifest_get "$dest"); [ "$was" = "$(sum_of "$dest")" ] || was=""; fi
    if [ -f "$dest" ] && [ ! -L "$dest" ] && { cmp -s "$src" "$dest" || [ -n "$was" ]; }; then
      rm -f "$dest"; removed=$((removed + 1))
      removedrel="$removedrel${dest#$C/}
"
      if [ -n "$was" ]; then echo "removed: $(rel "$dest") (an older kit version, you had not changed it)"; olds=$((olds + 1)); else echo "removed: $(rel "$dest")"; fi
    else
      case "$dest" in
        "$C/settings.json") echo "yours, never touched: $(rel "$dest")" ;;
        *) keptlist="$keptlist  $(rel "$dest")
"; kept=$((kept + 1)) ;;
      esac
    fi
  done < "$planfile"
  if [ -f "$vfile" ] && [ ! -L "$vfile" ]; then rm -f "$vfile"; echo "removed: $(rel "$vfile")"; removed=$((removed + 1)); fi
  # The list of what the kit installed goes with it. It is not one of the kit files, so it is not counted.
  if [ -f "$mfile" ] && [ ! -L "$mfile" ]; then rm -f "$mfile"; echo "removed: $(rel "$mfile")"; fi
  for d in agents hooks lib output-styles; do rmdir "$C/$d" 2>/dev/null || true; done
  # Only the kit's own skill folders, and only when empty: a folder the user made stays.
  while IFS="$TAB" read -r src dest; do
    case "$dest" in "$C"/skills/*/SKILL.md) rmdir "${dest%/SKILL.md}" 2>/dev/null || true ;; "$C"/personas/*/*) rmdir "${dest%/*}" 2>/dev/null || true ;; esac
  done < "$planfile"
  rmdir "$C/skills" "$C/personas" 2>/dev/null || true
  echo
  echo "What happened: removed $removed file(s) you had not changed since the kit installed them."
  [ "$olds" -gt 0 ] && echo "$olds of them were an older kit version that you had not changed."
  [ "$linked" -gt 0 ] && echo "$linked kit file(s) were skipped because their folder is a symlink: the kit does not touch what is behind it."
  if [ "$kept" -gt 0 ]; then
    echo "Left in place because they differ from the kit (you changed them, or they are yours):"
    printf '%s' "$keptlist"
    echo "Delete those by hand if you really want them gone."
  fi
  [ "$absent" -gt 0 ] && echo "$absent kit file(s) were not installed, nothing to do for those."
  # settings.json is yours and is never touched. But a hook or status line entry that names a file removed above now runs a command
  # that fails (exit 127) on every tool call, prompt or screen refresh, so say which entries those are.
  stale=""; badjson=0
  if [ -n "$removedrel" ] && [ -f "$C/settings.json" ] && [ ! -L "$C/settings.json" ] && command -v jq >/dev/null 2>&1; then
    # Only hook commands (hooks.<event>[].hooks[].command) and the statusLine command, and only the whole path of a removed file
    # in one of the spellings the kit's settings use: ~/.claude/<file>, $HOME/.claude/<file>, ${HOME}/.claude/<file> or the absolute path.
    # The command is tidied first, so ~/.claude/lib/../hooks/<file>, a doubled slash and ./ read as the same path, and the absolute
    # path is the one without a trailing slash of HOME. $CLAUDE_CONFIG_DIR/<file> counts when that variable is unset or is this folder.
    cn=$(printf '%s' "$C" | sed 's#//*#/#g; s#/$##')
    ccd="${CLAUDE_CONFIG_DIR:-}"
    if [ -n "$ccd" ]; then ccd=$(printf '%s' "$ccd" | sed 's#//*#/#g; s#/$##'); [ "$ccd" = "$cn" ] || ccd="!"; fi
    stale=$(jq -r --arg rels "$removedrel" --arg c "$cn" --arg ccd "$ccd" '
      def step: gsub("/\\./"; "/") | gsub("//+"; "/") | sub("/(?!\\.\\./)[^/]+/\\.\\./"; "/");
      def tidy: until(step == .; step);
      ($rels | split("\n") | map(select(. != ""))) as $r
      | ([ $r[] as $f | ("~/.claude/" + $f), ("$HOME/.claude/" + $f), ("${HOME}/.claude/" + $f), ($c + "/" + $f)
           , (if $ccd == "" or $ccd == $c then ("$CLAUDE_CONFIG_DIR/" + $f), ("${CLAUDE_CONFIG_DIR}/" + $f) else empty end) ]) as $paths
      | paths(type == "string") as $p | getpath($p) as $v
      | select($p[-1] == "command" and (($p[0] == "statusLine") or ($p[0] == "hooks" and ($p | length) == 6 and $p[3] == "hooks")))
      | select(any($paths[]; . as $x | [$v | tidy | split($x)] | .[0][1:] | any(.[]; . == "" or (.[0:1] | test("[A-Za-z0-9._-]") | not))))
      | "  " + ($p | map(if type == "number" then "[" + tostring + "]" else "." + . end) | join("")) + ": " + ($v | gsub("[[:cntrl:]]"; " "))' "$C/settings.json" 2>/dev/null) || badjson=1
  fi
  # A settings.json that jq cannot read (malformed, or not the shape expected) must not end the run before its summary: say so once.
  if [ "$badjson" = 1 ]; then
    stale=""
    echo "warning: could not read $(rel "$C/settings.json") (is it valid JSON?), so its hook entries were not checked. Remove entries that name removed kit files by hand." >&2
  fi
  if [ -n "$stale" ]; then
    echo "What next: $(rel "$C/settings.json") still runs files that are gone. Every tool call, prompt or status line refresh runs them and fails (exit 127)."
    echo "Remove these entries by hand (this script never edits your settings), then restart Claude Code:"
    printf '%s\n' "$stale"
    echo "For a hook, remove its whole entry in the list. For statusLine, remove the statusLine key."
  else
    echo "What next: if you merged kit hooks or statusLine entries into ~/.claude/settings.json, remove those entries by hand."
  fi
  exit 0
fi

added=0; skipped=0; differing=0; updated=0; userchanged=0; same=0; linked=0; bk=""
# A step failed in --update: say which file, where the user's copy is, drop an empty backup folder, summarise, exit 1.
stopped() { # <what failed> <where your copy is>
  echo "error: $1" >&2
  echo "$2" >&2
  if [ -n "$bk" ] && [ -d "$bk" ]; then find "$bk" -depth -type d -empty -exec rmdir {} \; 2>/dev/null || true; fi
  echo "Stopped early: $added file(s) added and $updated updated before the failure. Nothing else was changed." >&2
  if [ -n "$bk" ] && [ -d "$bk" ]; then echo "Your old copies from this run are in $(rel "$bk")/." >&2; fi
  exit 1
}
put() { # <src> <dest>
  if parent_link "$2"; then echo "skip (folder is a symlink): $(rel "$2")"; linked=$((linked + 1)); return 0; fi
  if [ -e "$2" ] || [ -L "$2" ]; then
    echo "skip (exists): $(rel "$2")"; skipped=$((skipped + 1))
    [ "$(status "$1" "$2")" = differs ] && differing=$((differing + 1))
    return 0
  fi
  local rc=0
  mkdir -p "$(dirname "$2")" && safe_cp "$1" "$2" 1 -p || rc=$?
  if [ "$rc" = 2 ]; then echo "skip (exists): $(rel "$2")"; skipped=$((skipped + 1)); return 0; fi
  [ "$rc" = 0 ] || stopped "could not add $(rel "$2")." "Nothing of yours was changed for this file."
  case "$2" in *.sh) mkexec "$2" ;; esac
  echo "added: $(rel "$2")"; added=$((added + 1))
}
# One backup folder per run, made on first use. mkdir without -p fails when the folder exists, so the folder is the lock: two runs in the
# same second take different folders and never share one.
backup_dir() {
  [ -n "$bk" ] && return 0
  local base="$C/backups/scaffold-$(date +%Y%m%d-%H%M%S)" n=1
  mkdir -p "$C/backups" || return 1
  bk="$base"
  until mkdir "$bk" 2>/dev/null; do n=$((n + 1)); [ "$n" -le 500 ] || { bk=""; return 1; }; bk="$base-$n"; done
  # Said before the first move: a run that is killed half way still shows where the old copies went.
  echo "Old copies of changed files go to $(rel "$bk")/ in this run."
}
# chmod +x on a kit file. When the file is gone by now, another run moved it away between our copy and this call: that run deals with
# it, so go on. Any other failure shows chmod's own message and stops.
mkexec() {
  chmod +x "$1" 2>/dev/null && return 0
  [ -e "$1" ] || [ -L "$1" ] || return 0
  chmod +x "$1"
}
refresh() { # <src> <dest>: back up a regular file that differs, then install the kit copy
  local old="$2" saved was="" cur mverr=""
  { [ -f "$2" ] && [ ! -L "$2" ]; } || { echo "skip (not a regular file): $(rel "$2")"; skipped=$((skipped + 1)); return 0; }
  backup_dir || stopped "could not make a backup folder below ~/.claude/backups." "Your copy is still at $(rel "$2"), unchanged."
  was=$(manifest_get "$2"); cur=$(sum_of "$2"); [ -n "$was" ] && [ "$was" = "$cur" ] || was=""
  saved="$bk/${2#"$C"/}"
  if ! { mkdir -p "$(dirname "$saved")" && mverr=$(mv -n "$2" "$saved" 2>&1) && [ ! -e "$2" ] && [ ! -L "$2" ]; }; then
    # Another run moved the file away in the meantime: there is nothing to back up, the kit copy goes in.
    if [ ! -e "$2" ] && [ ! -L "$2" ]; then put "$1" "$2"; return 0; fi
    # Another run has the kit copy in place already, before or right after our move. If our move got your old copy, say where it is.
    if [ ! -L "$2" ] && [ "$(status "$1" "$2")" = same ]; then
      if [ -f "$saved" ] && ! cmp -s "$1" "$saved"; then
        echo "updated: $(rel "$2") (your old copy: $(rel "$saved"))"; updated=$((updated + 1)); userchanged=$((userchanged + 1))
      else rm -f "$saved"; same=$((same + 1)); fi
      return 0
    fi
    [ -z "$mverr" ] || echo "$mverr" >&2
    # Our move got your old copy (the backup holds it, same sum), and something (a file, a symlink, a folder) took the place of the file before
    # the kit copy went in: the kit does not write over that, and your old copy is in the backup.
    if [ -f "$saved" ] && [ "$(sum_of "$saved")" = "$cur" ] && { [ -L "$2" ] || [ -e "$2" ]; }; then
      stopped "$(rel "$2") was replaced by something else (a file, a symlink or a folder) while the update ran, so the kit copy was not written." "Your old copy is at $(rel "$saved")."
    fi
    stopped "could not move $(rel "$2") into the backup folder." "Your copy is still at $(rel "$2"), unchanged."
  fi
  # What was just moved is the kit copy itself when another run installed it between the look and the move: nothing of yours, so no backup.
  if cmp -s "$1" "$saved"; then
    rm -f "$saved"; safe_cp "$1" "$2" 0 -p || stopped "could not copy the kit file to $(rel "$2")." "It was the kit copy already, so nothing of yours is missing."
    case "$2" in *.sh) mkexec "$2" ;; esac
    same=$((same + 1)); return 0
  fi
  if ! safe_cp "$1" "$2" 0 -p; then
    if mv -f "$saved" "$2"; then stopped "could not copy the kit file to $(rel "$2")." "Your copy is back at $(rel "$2")."
    else stopped "could not copy the kit file to $(rel "$2")." "Your copy is at $(rel "$saved"). Move it back by hand."; fi
  fi
  case "$2" in *.sh) mkexec "$2" ;; esac
  if [ -n "$was" ]; then echo "updated: $(rel "$2") (an older kit version, you had not changed it; old copy: $(rel "$saved"))"
  else echo "updated: $(rel "$2") (your old copy: $(rel "$saved"))"; userchanged=$((userchanged + 1)); fi
  updated=$((updated + 1))
}

if [ "$mode" = update ]; then
  fresh=0; scaffold=0; haveset=0
  # The backup folder lives here. If it is not a plain folder, a move could land anywhere.
  if [ -L "$C/backups" ] || { [ -e "$C/backups" ] && [ ! -d "$C/backups" ]; }; then
    echo "error: ~/.claude/backups is a symlink or not a folder. --update saves your old files there, so it stopped before changing anything." >&2
    echo "Make it a plain folder or move it away, then run --update again." >&2
    exit 1
  fi
  { [ -e "$C/settings.json" ] || [ -L "$C/settings.json" ]; } && haveset=1
  # settings.scaffold.json only matters when your settings.json is not the kit file itself.
  scafrel=0; [ "$haveset" = 1 ] && [ "$(status "$here/kit/settings.example.json" "$C/settings.json")" != same ] && scafrel=1
  while IFS="$TAB" read -r src dest; do
    if parent_link "$dest"; then echo "skip (folder is a symlink): $(rel "$dest")"; linked=$((linked + 1)); continue; fi
    case "$dest" in
      "$C/settings.json") if [ "$haveset" = 0 ]; then settings_notice; put "$src" "$dest"; fresh=1; fi; continue ;;
      "$C/settings.scaffold.json")
        [ "$scafrel" = 1 ] || continue
        # A plain copy of the kit file, so there is nothing to back up.
        if [ -L "$dest" ] || { [ -e "$dest" ] && [ ! -f "$dest" ]; }; then
          echo "skip (not a regular file): $(rel "$dest")"; skipped=$((skipped + 1))
        elif [ "$(status "$src" "$dest")" != same ]; then
          { mkdir -p "$(dirname "$dest")" && safe_cp "$src" "$dest" 0; } || stopped "could not write $(rel "$dest")." "Nothing of yours was changed for this file."
          echo "updated: $(rel "$dest")"; scaffold=1
        fi
        continue ;;
    esac
    case "$(status "$src" "$dest")" in
      missing) put "$src" "$dest" ;;
      same) same=$((same + 1)) ;;
      *) if [ -f "$dest" ] && [ ! -L "$dest" ]; then refresh "$src" "$dest"
         else echo "skip (not a regular file): $(rel "$dest")"; skipped=$((skipped + 1)); fi ;;
    esac
  done < "$planfile"
  echo
  line="What happened: $added file(s) added, $updated updated, $same already the same, $skipped skipped (not a regular file)"
  [ "$linked" -gt 0 ] && line="$line, $linked skipped (folder is a symlink)"
  echo "$line."
  # A run that found nothing left to back up (another run had done it) leaves no empty folder behind.
  if [ -n "$bk" ] && [ -d "$bk" ]; then find "$bk" -depth -type d -empty -exec rmdir {} \; 2>/dev/null || true; [ -d "$bk" ] || bk=""; fi
  write_manifest
  write_version 1; echo "Kit version $(kit_version), noted in ~/.claude/scaffold-version."
  if [ -n "$bk" ]; then
    echo "Your old copies are in $(rel "$bk")/, below the same paths they had in ~/.claude."
  fi
  if [ "$haveset" = 1 ] && [ "$scafrel" = 0 ]; then scaffold_leftover; fi
  if [ "$fresh" = 0 ]; then guard_notice; personas_notice; fi
  if [ "$scaffold" = 1 ]; then
    echo "~/.claude/settings.json was not touched. Look in ~/.claude/settings.scaffold.json for new kit settings."
  fi
  if [ "$fresh" = 1 ]; then
    echo
    echo "A new ~/.claude/settings.json was written from the kit (what it sets is listed above). Review it: open ~/.claude/settings.json."
  fi
  echo
  if [ $((added + updated)) -eq 0 ] && [ "$scaffold" = 0 ] && [ "$guardoff" = 1 ]; then
    echo "What next: the files are up to date, but the agent guard is off, see above."
  elif [ $((added + updated)) -eq 0 ] && [ "$scaffold" = 0 ]; then
    if [ "$linked" -gt 0 ]; then echo "What next: nothing was changed. $linked file(s) in a folder that is a symlink were not compared, so nothing here says they match the kit."
    else echo "What next: nothing. The install is up to date."; fi
  else
    echo "What next:"
    if [ "$userchanged" -gt 0 ]; then
      echo "  1. Files you had changed (extra tools for an agent, an edited hook) are in the backup."
      echo "     Compare with diff <old copy> <new file> and put your changes back."
      echo "     For example: diff ~/.claude/backups/scaffold-.../agents/scout.md ~/.claude/agents/scout.md"
      echo "  2. Restart Claude Code to load the new files."
    else
      echo "  1. Restart Claude Code to load the new files."
    fi
  fi
  exit 0
fi

for f in "$here"/kit/agents/*.md; do put "$f" "$C/agents/$(basename "$f")"; done
for f in "$here"/kit/skills/*/SKILL.md; do put "$f" "$C/skills/$(basename "$(dirname "$f")")/SKILL.md"; done
for f in "$here"/kit/hooks/*.sh; do put "$f" "$C/hooks/$(basename "$f")"; done
for f in "$here"/kit/output-styles/*.md; do put "$f" "$C/output-styles/$(basename "$f")"; done
for f in "${persona_files[@]}"; do if [ -e "$f" ]; then put "$f" "$C/personas/${f#"$here/kit/personas/"}"; fi; done
put "$here/kit/lib/statusline-cost.sh" "$C/lib/statusline-cost.sh"
put "$here/kit/lib/review-needed.sh" "$C/lib/review-needed.sh"
put "$here/kit/lib/statusline-command.sh" "$C/statusline-command.sh"
merge=0; fresh=0; scafskip=0; setsame=0
if [ "$(status "$here/kit/settings.example.json" "$C/settings.json")" = same ]; then
  # Your settings.json is the kit's file itself: nothing to merge, and no scaffold copy to write.
  setsame=1
elif [ -e "$C/settings.json" ] || [ -L "$C/settings.json" ]; then
  # Rewriting the scaffold copy is fine: it is always a straight copy of the kit file. A folder or a symlink in its
  # place is left alone, as --update does.
  if [ -L "$C/settings.scaffold.json" ] || { [ -e "$C/settings.scaffold.json" ] && [ ! -f "$C/settings.scaffold.json" ]; }; then
    echo "skip (not a regular file): .claude/settings.scaffold.json"; scafskip=1
  else
    # A plain copy of the kit file: an earlier copy that differed (you edited it) is overwritten without a backup, so say so.
    if [ -f "$C/settings.scaffold.json" ] && ! cmp -s "$here/kit/settings.example.json" "$C/settings.scaffold.json"; then
      echo "updated: .claude/settings.scaffold.json (it differed from the kit copy; it is a plain copy, so nothing of it was kept)"
    fi
    safe_cp "$here/kit/settings.example.json" "$C/settings.scaffold.json" 0 || stopped "could not write .claude/settings.scaffold.json." "Nothing of yours was changed for this file."
  fi
  merge=1
else
  settings_notice
  put "$here/kit/settings.example.json" "$C/settings.json"
  fresh=1
fi

echo
echo "What happened: $added file(s) added, $skipped skipped because they already exist (nothing was overwritten)."
if [ "$linked" -gt 0 ]; then
  echo "$linked file(s) were skipped because their folder is a symlink: the kit does not write through it. Copy those files by hand if you want them."
fi
if [ "$differing" -gt 0 ]; then
  echo "$differing of the skipped file(s) differ from the kit copy. See which: bash $qh/install.sh --check"
  echo "Replace them with the kit copy (your old copy is saved first): bash $qh/install.sh --update"
fi
if [ "$setsame" = 1 ]; then
  echo "~/.claude/settings.json is the kit's own file: up to date, nothing to merge."
  scaffold_leftover
elif [ "$merge" = 1 ] && [ "$scafskip" = 1 ]; then
  echo "~/.claude/settings.json exists, but a folder or a symlink sits where ~/.claude/settings.scaffold.json goes, so the kit settings were not saved."
  echo "Move it away and run this script again."
elif [ "$merge" = 1 ]; then
  echo "~/.claude/settings.json exists: kit settings saved as ~/.claude/settings.scaffold.json."
  echo "Merge with Claude: 'Merge ~/.claude/settings.scaffold.json into ~/.claude/settings.json: add the env, hooks, statusLine and permissions entries that are missing, keep mine where they differ and tell me which, then delete the scaffold file.'"
fi
if [ "$fresh" = 0 ]; then guard_notice; personas_notice; fi
write_manifest
write_version 0
echo "Kit version $(kit_version), noted in ~/.claude/scaffold-version when it was not there yet."
echo "Agents went to ~/.claude/agents, review personas to ~/.claude/personas, skills to ~/.claude/skills, hooks to ~/.claude/hooks, the output style to ~/.claude/output-styles (not switched on), the status line to ~/.claude/statusline-command.sh, its cost script and review-needed.sh to ~/.claude/lib."
if [ "$fresh" = 1 ]; then
  echo
  echo "A new ~/.claude/settings.json was written from the kit (what it sets is listed above). Review it: open ~/.claude/settings.json."
fi
echo
echo "What next:"
n=1
if [ "$added" -gt 0 ]; then echo "  $n. Restart Claude Code to load the agents, skills and hooks."; n=$((n + 1)); fi
echo "  $n. Optional: the status line cost fields need ccusage (npm i -g ccusage). Without it they are simply hidden."; n=$((n + 1))
echo "  $n. Optional: the delegation reminder counts only search and query MCP tools and a fixed set of Bash reads. For other heavy reads set CC_HEAVY_MCP (an issue tracker and a wiki: getJiraIssue,getConfluencePage) and CC_HEAVY_BASH (a regex: 'az rest|logcli'). See $qh/docs/reference.md."; n=$((n + 1))
echo "  $n. New project: bash $qh/new-project.sh <repo>  (bash $qh/new-project.sh --help lists the sizes)"
echo "  Undo: $qh/install.sh --uninstall"
