#!/usr/bin/env bash
# Does the change that has not been reviewed yet need a review?
#
# Usage:  review-needed.sh <base>    (run inside a git repo)
# <base> is the commit the unreviewed work started from, or the commit of the last review. It is compared with the working tree:
# committed, staged and unstaged changes, plus untracked files that are not ignored.
#
# One line on stdout:
#   review: yes (312 lines, over 200)                  exit 0
#   review: yes (risk path: .github/workflows/ci.yml)  exit 0
#   review: no (87 lines, no risk path)                exit 0
#   review: yes (could not measure: <reason>)          exit 2
# It never says no when a command failed or git warned.
#
# Counted: added plus deleted lines. Not counted: *.md, docs/ at the root of the repo, CHANGELOG*, binary files.
# REVIEW_LINES        yes when more lines than this are counted (default 200)
# .claude/review-paths  at the root of the repo: one shell glob per line. A changed file that matches one means yes at any size.
#                     "*" also matches "/". A pattern that ends in "/" matches everything under that folder.
#                     A change to the list itself, or to a .gitattributes in any folder, always means yes.

# Under sh the loops below would read nothing and the answer would be a wrong "no".
if [ -z "${BASH_VERSION:-}" ]; then echo "review: yes (could not measure: run it with bash)"; exit 2; fi
set -u
export LC_ALL=C

# A file name or an argument may hold a newline: the answer stays one line.
answer() { printf 'review: %s\n' "${1//[[:cntrl:]]/?}"; }
unknown() { answer "yes (could not measure: $1)"; exit 2; }

[ "$#" -eq 1 ] && [ -n "$1" ] || unknown "give one argument, the base commit"
limit=${REVIEW_LINES-200}
case "$limit" in ''|*[!0-9]*) unknown "REVIEW_LINES is not a positive whole number: $limit" ;; esac
# Nine digits at most: a longer number does not fit the arithmetic of every bash.
[ "${#limit}" -le 9 ] && [ "$((10#$limit))" -gt 0 ] || unknown "REVIEW_LINES is not a positive whole number: $limit"
limit=$((10#$limit))

top=$(git rev-parse --show-toplevel 2>/dev/null) && [ -n "$top" ] && cd "$top" 2>/dev/null || unknown "not inside a git work tree"
base=$(git rev-parse --verify -q "$1^{commit}" 2>/dev/null) || unknown "unknown base: $1"

work=$(mktemp -d "${TMPDIR:-/tmp}/review-needed.XXXXXX" 2>/dev/null) || unknown "no temporary folder"
trap 'rm -rf "$work"' EXIT
# Into files first: a failure of git is then seen, which it is not at the start of a pipe.
# --no-renames lists a renamed file as one deleted and one added, so the old path takes part in the risk check.
git diff --numstat -z --no-renames --ignore-submodules=none "$base" -- > "$work/tracked" 2>"$work/warnings" \
  || unknown "git diff failed"
git ls-files -z --others --exclude-standard > "$work/untracked" 2>>"$work/warnings" || unknown "git ls-files failed"
# git only warns, and exits 0, when it cannot read a folder, and the lists then lack its files. The warning about line
# endings, which a repo with core.autocrlf gives for any edit, says nothing about what is listed.
# The patterns are git's whole lines (the last two of git before 2.37), so a path that holds the same words does not pass.
while IFS= read -r w; do
  case "$w" in
    "warning: in the working copy of '"*"', LF will be replaced by CRLF the next time Git touches it") ;;
    "warning: in the working copy of '"*"', CRLF will be replaced by LF the next time Git touches it") ;;
    "warning: LF will be replaced by CRLF in "*.|"warning: CRLF will be replaced by LF in "*.) ;;
    "The file will have its original line endings in your working directory") ;;
    *) unknown "git warned: $w" ;;
  esac
done < "$work/warnings"

patterns=()
list=.claude/review-paths
if [ -e "$list" ] || [ -L "$list" ]; then
  [ -f "$list" ] && [ -r "$list" ] || unknown "cannot read $list"
  while IFS= read -r p || [ -n "$p" ]; do
    # a byte order mark, which some editors put first, would keep the first pattern from matching
    p=${p#$'\xef\xbb\xbf'}
    p=${p%$'\r'}
    p=${p#"${p%%[![:space:]]*}"}; p=${p%"${p##*[![:space:]]}"}
    case "$p" in ''|'#'*) continue ;; esac
    p=${p#./}; p=${p#/}
    # a folder: everything under it
    case "$p" in */) p="$p*" ;; esac
    patterns[${#patterns[@]}]=$p
  done < "$list"
fi

total=0
risk=""
listchanged=""
# seen <path> <lines>: one changed file
seen() {
  local i=0
  # The list itself, whatever it says: a change could otherwise take its own path off it. And .gitattributes, which can
  # make git take text for binary, counted as 0 lines.
  [ "$1" != "$list" ] || { listchanged=1; [ -n "$risk" ] || risk=$1; }
  [ -n "$risk" ] || [ "${1##*/}" != .gitattributes ] || risk=$1
  while [ -z "$risk" ] && [ "$i" -lt "${#patterns[@]}" ]; do
    # unquoted on purpose: the line of the list is a glob
    case "$1" in ${patterns[$i]}) risk=$1 ;; esac
    i=$((i + 1))
  done
  case "$1" in docs/*) return 0 ;; esac
  case "${1##*/}" in *.md|CHANGELOG*) return 0 ;; esac
  total=$((total + $2))
}

tab=$'\t'
# one record: added <tab> deleted <tab> path. A binary file has "-" for both numbers.
while IFS= read -r -d '' rec; do
  added=${rec%%"$tab"*}; rec=${rec#*"$tab"}
  deleted=${rec%%"$tab"*}; path=${rec#*"$tab"}
  [ "$added" != - ] || added=0
  [ "$deleted" != - ] || deleted=0
  seen "$path" $((added + deleted))
done < "$work/tracked"

# A sparse checkout can leave the list out: git has it, the disk does not, and that is not "no list". A deleted list
# is in the diff and answers yes by itself.
if [ ! -e "$list" ] && [ ! -L "$list" ] && [ -z "$listchanged" ]; then
  kept=$(git ls-files -- "$list" 2>/dev/null) || unknown "git ls-files failed"
  [ -z "$kept" ] || unknown "$list is tracked but not checked out"
fi

while IFS= read -r -d '' path; do
  # a folder is a repository of its own (a linked worktree too): git lists it whole, and it is not part of this change
  case "$path" in */) continue ;; esac
  if [ -L "$path" ]; then
    n=1
  else
    # git counts, so that a binary file and a last line without a newline are treated as in the tracked part.
    # --no-index exits 1 when the two differ.
    # "./", because git reads a file named "-" as stdin, which here is the list of files.
    git diff --no-index --numstat -- /dev/null "./$path" > "$work/one" 2>/dev/null </dev/null
    [ "$?" -le 1 ] || unknown "cannot count the untracked path $path"
    # even an empty file gets a line, so no line means that git failed
    IFS="$tab" read -r n _ < "$work/one" || unknown "cannot count the untracked path $path"
    [ "$n" != - ] || n=0
  fi
  seen "$path" "$n"
done < "$work/untracked"

if [ -n "$risk" ]; then answer "yes (risk path: $risk)"
elif [ "$total" -gt "$limit" ]; then answer "yes ($total lines, over $limit)"
else answer "no ($total lines, no risk path)"
fi
exit 0
