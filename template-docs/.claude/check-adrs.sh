#!/usr/bin/env bash
# Usage: .claude/check-adrs.sh [adr-dir]     (default: docs/adr, run from the repo root)
# Checks the ADRs (architecture decision records) in a folder and prints one line per problem as "<file>: <problem>".
# Exit codes: 0 clean (also with no ADRs at all), 1 at least one problem, 2 usage error or the folder is missing.
# Every .md file except README.md and 000-template.md is an ADR. For each one it checks:
#   - the file name is NNN-kebab-title.md: three or four digits, then lower case letters, digits and hyphens
#     (a name with a newline in it is one problem, printed with \n for the newline, and the file is read no further)
#   - the number is unique (007 and 0007 are the same number)
#   - the title line is "# ADR-NNN: <title>" with the number from the file name
#   - the Status line is Proposed, Accepted, Rejected or "Superseded by ADR-NNN". The value may be followed by a
#     space or an opening bracket and more text, for example a date in brackets, and the ADR number may be a
#     markdown link. The superseding ADR has to exist and must not be the file itself
#   - the Date line is a real YYYY-MM-DD date (2026-02-31 is not)
#   - the index table in README.md has exactly one row linking to the file, the status word in that row equals the
#     one in the file, and no row links to a file that does not exist
# Status and Date are read from the header only: the lines between the title line and the first "## " heading,
# outside code fences. The index is the first table in README.md whose header row has the columns ADR, Title,
# Status and Date. Other tables, rows inside HTML comments and rows inside code fences are ignored. In a row, an
# escaped pipe (\|) in a cell is text, not a column border, and the link may carry a title: [ADR-001](001-x.md "Title").
# Meant for the test command or the CI of the repo, so an ADR that drifts from its index fails the build.
# No jq needed. Works with bash 3.2 and BSD or GNU tools.
set -u
export LC_ALL=C
usage="usage: check-adrs.sh [adr-dir]"
case "${1:-}" in
  -h|--help) sed -n '2,3p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  --) shift ;;
  -*) echo "error: unknown option: $1" >&2; echo "$usage" >&2; exit 2 ;;
esac
[ $# -le 1 ] || { echo "error: more than one folder given" >&2; echo "$usage" >&2; exit 2; }
dir="${1:-docs/adr}"
[ -d "$dir" ] || { echo "error: no such folder: $dir" >&2; exit 2; }
[ "$dir" = / ] || dir="${dir%/}"

out=""; bad=0
say() { out="$out$1: $2
"; bad=1; }
# A name with a newline would split the lists and the messages below: report it once, with \n for the newline.
NL='
'
has_nl() { case "$1" in *"$NL"*) return 0 ;; *) return 1 ;; esac; }
nl_say() { # <file>
  say "${1//$NL/\\n}" "name is not NNN-kebab-title.md (it has a newline in it)"
}
name_ok() { printf '%s\n' "$1" | grep -Eq '^[0-9]{3,4}-[a-z0-9]+(-[a-z0-9]+)*\.md$'; }
# The value after "**Label**:" on its first line in the header, trailing spaces and carriage returns removed.
# The header is what follows the title line up to the first "## " heading, code fences left out.
field() { # <file> <label>
  tr -d '\r' < "$1" | awk -v lab="$2" '
    /^(```|~~~)/ { fence = !fence; next }
    fence { next }
    !seen { if ($0 ~ /^# /) seen = 1; next }
    /^## / { exit }
    { re = "^(- )?\\*\\*" lab "\\*\\*: *"
      if ($0 ~ re) { sub(re, ""); sub(/ +$/, ""); print; exit } }'
}
# The first title line, "# " at the start of a line, code fences left out.
title_of() { tr -d '\r' < "$1" | awk '/^(```|~~~)/ { fence = !fence; next } !fence && /^# / { print; exit }'; }
# Succeeds when year, month and day (decimal numbers) are a day on the calendar.
real_date() {
  local y=$1 m=$2 d=$3 max
  case "$m" in
    1|3|5|7|8|10|12) max=31 ;;
    4|6|9|11) max=30 ;;
    2) if [ $((y % 4)) = 0 ] && { [ $((y % 100)) != 0 ] || [ $((y % 400)) = 0 ]; }; then max=29; else max=28; fi ;;
    *) return 1 ;;
  esac
  [ "$d" -ge 1 ] && [ "$d" -le "$max" ]
}

# --- pass 1: names and numbers
list=""; nums=""
for f in "$dir"/*.md; do
  [ -f "$f" ] || continue
  b="${f##*/}"
  case "$b" in README.md|000-template.md) continue ;; esac
  if has_nl "$b"; then nl_say "$f"; continue; fi
  list="$list$b
"
  if name_ok "$b"; then
    n=$((10#${b%%-*}))
    prev="$(printf '%s' "$nums" | awk -v n="$n" '$1 == n { print $2; exit }')"
    if [ -n "$prev" ]; then say "$f" "number $n is also used by $prev"; else nums="$nums$n $b
"; fi
  else
    say "$f" "name is not NNN-kebab-title.md (three or four digits, then lower case letters, digits and hyphens)"
  fi
done

# --- the index: the rows of the first table with the header ADR, Title, Status, Date, outside HTML comments and
# code fences, kept as lines of "file status-word"
index=""; have_index=0; rows=""
if [ -f "$dir/README.md" ]; then
  have_index=1
  rows="$(tr -d '\r' < "$dir/README.md" | awk '
    { line = $0; gsub(/\\\|/, "\001", line); res = ""
      while (line != "") {
        if (inc) { i = index(line, "-->"); if (!i) { line = ""; break } line = substr(line, i + 3); inc = 0 }
        else { i = index(line, "<!--"); if (!i) { res = res line; line = ""; break } res = res substr(line, 1, i - 1); line = substr(line, i + 4); inc = 1 }
      }
      if (res ~ /^ *(```|~~~)/) { fence = !fence; next }
      if (fence) next
      if (state == 0) {
        if (res ~ /^ *\|/) { n = split(res, c, "|"); for (k = 2; k <= 5; k++) gsub(/^[ \t]+|[ \t]+$/, "", c[k])
          if (c[2] == "ADR" && c[3] == "Title" && c[4] == "Status" && c[5] == "Date") state = 1 }
        next }
      if (state == 1) { if (res ~ /^ *\|/) print res; else state = 2 } }' | grep '^ *|' | grep -v '^[ |:-]*$')"
  while IFS= read -r row; do
    [ -n "$row" ] || continue
    link="$(printf '%s\n' "$row" | sed -n 's/^[^]]*\](\([^)]*\)).*$/\1/p')"; link="${link%%[[:space:]]*}"; link="${link#<}"; link="${link%>}"; link="${link%%#*}"; link="${link##*/}"
    case "$link" in *.md) ;; *) link="" ;; esac
    if [ -z "$link" ]; then
      id="$(printf '%s\n' "$row" | grep -Eo 'ADR-[0-9]+' | head -n 1)"
      [ -z "$id" ] || say "$dir/README.md" "the row for $id has no link to its file"
      continue
    fi
    st="$(printf '%s\n' "$row" | awk -F'|' '{ print $4 }' | sed 's/[*_`]//g; s/^ *//' | awk '{ print $1 }')"
    index="$index$link $st
"
    printf '%s' "$list" | grep -qxF -- "$link" || say "$dir/README.md" "row links to $link, which is not an ADR file in this folder"
  done <<EOF
$rows
EOF
fi

# --- pass 2: the content of each ADR
for f in "$dir"/*.md; do
  [ -f "$f" ] || continue
  b="${f##*/}"
  case "$b" in README.md|000-template.md) continue ;; esac
  has_nl "$b" && continue
  d="${b%%-*}"

  title="$(title_of "$f")"
  if [ -z "$title" ]; then say "$f" "no title line, expected: # ADR-NNN: <title>"
  elif ! printf '%s\n' "$title" | grep -Eq '^# ADR-[0-9]+: .+'; then say "$f" "title line is not '# ADR-NNN: <title>': $title"
  elif name_ok "$b"; then
    tn="$(printf '%s\n' "$title" | sed 's/^# ADR-\([0-9]*\):.*/\1/')"
    [ "$tn" = "$d" ] || say "$f" "title says ADR-$tn, the file name says $d"
  fi

  st="$(field "$f" Status)"; word=""
  if [ -z "$st" ]; then say "$f" "no Status line (- **Status**: Proposed, Accepted, Rejected or Superseded by ADR-NNN)"
  else
    case "$st" in
      Superseded\ by\ *)
        word=Superseded
        sn="$(printf '%s\n' "$st" | sed -n 's/^Superseded by \[\{0,1\}ADR-\([0-9][0-9]*\).*$/\1/p')"
        if [ -z "$sn" ]; then say "$f" "status '$st' does not name the superseding ADR (Superseded by ADR-NNN)"
        else
          sn=$((10#$sn))
          sf="$(printf '%s' "$nums" | awk -v n="$sn" '$1 == n { print $2; exit }')"
          if [ -z "$sf" ]; then say "$f" "superseded by ADR-$sn, but no ADR file has that number"
          elif [ "$sf" = "$b" ]; then say "$f" "superseded by itself"; fi
        fi ;;
      Proposed|Proposed[[:space:]]*|Proposed\(*|Proposed\[*) word=Proposed ;;
      Accepted|Accepted[[:space:]]*|Accepted\(*|Accepted\[*) word=Accepted ;;
      Rejected|Rejected[[:space:]]*|Rejected\(*|Rejected\[*) word=Rejected ;;
      *) say "$f" "status '$st' is not Proposed, Accepted, Rejected or Superseded by ADR-NNN" ;;
    esac
  fi

  dt="$(field "$f" Date)"
  if [ -z "$dt" ]; then say "$f" "no Date line (- **Date**: YYYY-MM-DD)"
  elif ! printf '%s\n' "$dt" | grep -Eq '^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$'; then say "$f" "date '$dt' is not YYYY-MM-DD"
  else
    dm="${dt#*-}"
    real_date "$((10#${dt%%-*}))" "$((10#${dm%%-*}))" "$((10#${dm#*-}))" || say "$f" "date '$dt' is not a day on the calendar"
  fi

  [ "$have_index" = 1 ] || continue
  n="$(printf '%s' "$index" | awk -v b="$b" '$1 == b { c++ } END { print c + 0 }')"
  if [ "$n" = 0 ]; then say "$f" "no row in the README.md index"
  elif [ "$n" -gt 1 ]; then say "$f" "$n rows in the README.md index, expected one"
  elif [ -n "$word" ]; then
    iw="$(printf '%s' "$index" | awk -v b="$b" '$1 == b { print $2; exit }')"
    [ "$iw" = "$word" ] || say "$f" "the index says '$iw', the file says $word"
  fi
done
if [ "$have_index" = 0 ] && [ -n "$list" ]; then say "$dir/README.md" "missing, it holds the index of the ADRs"; fi

[ "$bad" = 0 ] || printf '%s' "$out"
exit "$bad"
