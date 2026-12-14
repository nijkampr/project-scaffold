#!/usr/bin/env bash
# Usage: bash tests/check-docs.sh
# Checks the documentation. Prints one line per problem as file:line: problem and exits 1, or exits 0.
# Looks at README.md, docs/*.md, kit/personas, kit/agents, kit/skills, template, template-run and template-docs (*.md).
#   - no em dash or en dash
#   - no line that starts with a bold lead-in right under a line of text, a list item, a quote or a table row (a blank line
#     is missing, so Markdown joins them). Fine under it: a blank line, a heading, a rule, an HTML tag line, a hard break
#     (two spaces or a backslash at the end of the line above)
#   - none of the banned words (whole words, any case)
#   - every relative link and image in README.md and docs/*.md exists, and its #anchor matches a heading
#   - no ```mermaid (or ~~~mermaid) block anywhere in those files: diagrams are SVG figures drawn by make-figures.py
#   - every image in kit/personas/*.md (src or ![](...)) exists next to the file: new-project.sh copies the folder as it is
#   - every .svg under docs/assets and kit/personas is well-formed XML (needs ruby, skipped with a notice without it)
#   - every such figure is static and self-contained: no style block, script, animation (CSS or SMIL), opacity 0, hidden or
#     display none, text without a fill or a size, and no outside resource. It shows all of its content at rest
#   - every such figure is used: some image in README.md, docs/*.md or the kit/personas pages points at that path
#   - docs/assets/make-figures.py --check passes: every figure it draws is up to date and every figure in the two folders is
#     drawn by it (needs python3, jq and git, skipped with a notice without them)
#   - every path in backticks that starts with kit/, template/, template-run/, template-docs/, tests/ or docs/ exists
#     (docs/personas, docs/adr and docs/brief-template.md are exempt: new-project.sh creates them in your repo, they are not in this one)
#   - numbers of agents and personas stated in README.md and docs/*.md match the repo
#     (digits, or the words four to twenty; "one to three personas" is a subset, not a count)
# Code blocks are skipped for links, paths and counts. No network. Works with bash 3.2 and GNU tools.
set -u
export LC_ALL=C
cd "$(dirname "$0")/.." || exit 2
out="$(mktemp "${TMPDIR:-/tmp}/check-docs.XXXXXX")"; trap 'rm -f "$out"' EXIT
say() { printf '%s:%s: %s\n' "$1" "$2" "$3" >> "$out"; }

all_md() { { [ -f README.md ] && echo README.md; ls docs/*.md 2>/dev/null; find kit/personas kit/agents kit/skills template template-run template-docs -name '*.md' 2>/dev/null; } | sort; }
user_md() { { [ -f README.md ] && echo README.md; ls docs/*.md 2>/dev/null; } | sort; }
# The file with every line inside a code fence blanked, so line numbers stay the same.
strip() { awk '/^ *(```|~~~)/ { f = !f; print ""; next } f { print ""; next } { print }' "$1"; }
# Same, and inline code removed.
prose() { strip "$1" | sed 's/`[^`]*`//g'; }
# GitHub heading anchors of a file, one per line.
anchors() { strip "$1" | awk '/^#+[ \t]/ { t = $0; sub(/^#+[ \t]+/, "", t); sub(/[ \t]+$/, "", t); t = tolower(t); gsub(/[^a-z0-9 _-]/, "", t); gsub(/ /, "-", t); n = seen[t]++; print (n ? t "-" n : t) }'; }

dash1="$(printf '\342\200\224')"; dash2="$(printf '\342\200\223')"; curly="$(printf '\342\200\231')"
words="delve|seamless|robust|leverage|utilize|pivotal|crucial|game-changer|cutting-edge|smoking gun|it('|$curly)s worth noting|at the end of the day"

for f in $(all_md); do
  grep -nF -e "$dash1" -e "$dash2" "$f" | while IFS=: read -r n _; do say "$f" "$n" "em or en dash"; done
  grep -noiwE "$words" "$f" | while IFS=: read -r n w; do say "$f" "$n" "banned word: $w"; done
  grep -niE '^ *(```|~~~) *mermaid' "$f" | while IFS=: read -r n _; do say "$f" "$n" "mermaid block, draw an SVG figure in docs/assets/make-figures.py instead"; done
done

# README.md and docs/*.md get the full link check below. The other files (kit/personas and so on) are copied into
# projects, so only their images are checked: a relative link out of the folder would break there anyway.
for f in $(all_md); do
  case "$f" in README.md|docs/*.md) continue ;; esac
  prose "$f" | grep -noE '!\[[^]]*\]\([^) ]+|src="[^"]+"' | while IFS=: read -r n m; do
    case "$m" in src=*) t="${m#*=\"}"; t="${t%\"}" ;; *) t="${m#*](}" ;; esac
    case "$t" in http://*|https://*) continue ;; esac
    [ -e "$(dirname "$f")/${t%%#*}" ] || say "$f" "$n" "broken link: $t"
  done
done

for f in $(user_md); do
  strip "$f" | awk '
    /^\*\*/ && prev !~ /^[ \t]*$/ && prev !~ /^#/ && prev !~ /^[ \t]*</ && prev !~ /<\/?[A-Za-z][^<>]*>[ \t]*$/ && prev !~ /^[ \t]*(---+|\*\*\*+|___+)[ \t]*$/ && prev !~ /(  +|\\)$/ { print NR }
    { prev = $0 }' | while read -r n; do say "$f" "$n" "bold lead-in glued to the line above, add a blank line"; done
done

for f in $(user_md); do
  d="$(dirname "$f")"
  # --- links and images
  prose "$f" | grep -noE '\]\([^) ]+[^)]*\)|(src|href)="[^"]+"' | while IFS=: read -r n m; do
    case "$m" in
      \]\(*) t="${m#\](}"; t="${t%)}"; t="${t%% *}" ;;
      *) t="${m#*=\"}"; t="${t%\"}" ;;
    esac
    case "$t" in http://*|https://*|mailto:*) continue ;; esac
    path="${t%%#*}"; frag=""; case "$t" in *#*) frag="${t#*#}" ;; esac
    if [ -z "$path" ]; then tgt="$f"; else tgt="$d/$path"; fi
    if [ ! -e "$tgt" ]; then say "$f" "$n" "broken link: $t"; continue; fi
    case "$tgt" in *.md) [ -z "$frag" ] || anchors "$tgt" | grep -qxF -- "$frag" || say "$f" "$n" "no heading for anchor: $t" ;; esac
  done
  # --- paths in backticks
  prose_raw="$(strip "$f")"
  printf '%s\n' "$prose_raw" | grep -noE '`[^`]+`' | while IFS=: read -r n m; do
    p="${m#?}"; p="${p%?}"
    case "$p" in kit/*|template/*|template-run/*|template-docs/*|tests/*|docs/*) ;; *) continue ;; esac
    case "$p" in *" "*|*"*"*|*"<"*|*"{"*|*"..."*|docs/personas|docs/personas/*|docs/adr|docs/adr/*|docs/brief-template.md) continue ;; esac
    [ -e "$p" ] || say "$f" "$n" "path does not exist: $p"
  done
done

# --- svg files
svgs="$(ls docs/assets/*.svg kit/personas/*.svg 2>/dev/null)"
# Static and self-contained: a figure must show everything at rest, in a browser, in a preview and with reduced motion.
# One "what~pattern" per line. A figure with an animation, a style block or an opacity of 0 can start blank.
for s in $svgs; do
  while IFS='~' read -r what re; do
    sed 's#xmlns="http://www.w3.org/2000/svg"##' "$s" | grep -nE -e "$re" | while IFS=: read -r n _; do say "$s" "$n" "figure is not static or not self-contained ($what)"; done
  done <<'PATTERNS'
a style block~<style
a script or foreignObject~<script|<foreignObject
SMIL animation~<animate|<set[ />]
CSS animation~@keyframes|animation[ ]*:|animation-name
opacity 0~opacity[ ]*[:=][ ]*[^0-9.]?(0+\.?0*|\.0+)([^0-9.]|$)
hidden or display none~visibility[ ]*[:=][ ]*[^a-z]?hidden|display[ ]*[:=][ ]*[^a-z]?none
text without a fill or a size~<text[^>]* fill="(none|transparent)"|font-size[ ]*[:=][ ]*[^0-9.]?(0+\.?0*|\.0+)([^0-9.]|$)
an event handler~[[:space:]]on[a-z]+[ ]*=[ ]*["']
an outside resource~(href|src)=|@import|https?://|url\([ ]*["']?[^#"' ]
PATTERNS
done
# Used: some image in a page points at the figure, compared as a path (not as a file name).
norm() { p="$1"; while :; do q="$(printf '%s' "$p" | sed -e 's#^\./##' -e 's#/\./#/#g' -e 's#[^/.][^/]*/\.\./##')"; [ "$q" = "$p" ] && break; p="$q"; done; printf '%s\n' "$p"; }
# The text of a page without its HTML comments (a figure named only in a comment is not shown).
nocomment() { awk '{ s = $0; o = ""; while (1) { if (inc) { i = index(s, "-->"); if (!i) { s = ""; break } s = substr(s, i + 3); inc = 0 } else { i = index(s, "<!--"); if (!i) { o = o s; break } o = o substr(s, 1, i - 1); s = substr(s, i + 4); inc = 1 } } print o }'; }
used="$(mktemp "${TMPDIR:-/tmp}/check-docs-used.XXXXXX")"; trap 'rm -f "$out" "$used"' EXIT
for f in $(all_md); do
  prose "$f" | nocomment | grep -oE 'src="[^"]+"|!\[[^]]*\]\([^) ]+' | while read -r m; do
    case "$m" in src=*) t="${m#*\"}"; t="${t%\"}" ;; *) t="${m#*](}" ;; esac
    case "$t" in http://*|https://*) continue ;; esac
    norm "$(dirname "$f")/${t%%#*}"
  done
done > "$used"
for s in $svgs; do grep -qxF -- "$s" "$used" || say "$s" 1 "figure is not used by any page"; done
# Alt text: every image in a page says what it shows. An img tag is read whole, even over several lines; an empty alt fails.
for f in $(all_md); do
  prose "$f" | nocomment | tr '\n' ' ' | grep -oE '<img[^>]*>' | while IFS= read -r tag; do
    case "$tag" in *'alt="'[!\"]*'"'*) continue ;; esac
    src="$(printf '%s' "$tag" | sed -n 's/.*src="\([^"]*\)".*/\1/p')"
    say "$f" "$(grep -nF -- "$src" "$f" | head -1 | cut -d: -f1)" "image has no alt text: $src"
  done
  prose "$f" | nocomment | grep -nE '!\[\]\(' | while IFS=: read -r n _; do say "$f" "$n" "image has no alt text"; done
done
if [ -n "$svgs" ]; then
  if ruby -rrexml/document -e '' >/dev/null 2>&1; then
    for s in $svgs; do
      ruby -rrexml/document -e 'd = REXML::Document.new(File.read(ARGV[0])); abort "no svg root" unless d.root && d.root.name == "svg"' "$s" >/dev/null 2>&1 || say "$s" 1 "not well-formed svg"
    done
  else
    echo "notice: ruby with rexml not found, svg files not checked" >&2
  fi
fi

# --- figures: docs/assets/make-figures.py --check fails when a figure is out of date, or a figure in the two folders is not drawn by it
if [ -f docs/assets/make-figures.py ]; then
  if command -v python3 >/dev/null 2>&1 && command -v jq >/dev/null 2>&1 && command -v git >/dev/null 2>&1; then
    fig="$(python3 docs/assets/make-figures.py --check 2>&1)" || say docs/assets 1 "figures out of date: $fig"
  else
    echo "notice: python3, jq or git not found, figures not checked" >&2
  fi
fi

# --- counts
agents=$(ls kit/agents/*.md 2>/dev/null | wc -l | tr -d ' ')
pfiles=$(find kit/personas -type f | wc -l | tr -d ' ')
pers=$(find kit/personas -type f -name '*.md' ! -name README.md | wc -l | tr -d ' ')
num='([0-9]+|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)'
val() { case "$1" in
  four) echo 4 ;; five) echo 5 ;; six) echo 6 ;; seven) echo 7 ;; eight) echo 8 ;; nine) echo 9 ;; ten) echo 10 ;;
  eleven) echo 11 ;; twelve) echo 12 ;; thirteen) echo 13 ;; fourteen) echo 14 ;; fifteen) echo 15 ;; sixteen) echo 16 ;;
  seventeen) echo 17 ;; eighteen) echo 18 ;; nineteen) echo 19 ;; twenty) echo 20 ;; *) echo "$1" ;; esac; }
count() { # <file> <regex> <what> <expected>
  prose "$1" | grep -noiwE "$2" | while IFS=: read -r n m; do
    w="${m%% *}"; w="$(printf '%s' "$w" | tr 'A-Z' 'a-z')"; v="$(val "$w")"
    [ "$v" = "$4" ] || say "$1" "$n" "says $v $3, the repo has $4"
  done
}
for f in $(user_md); do
  count "$f" "$num (helper |kit |built-in )?agents" "agents" "$agents"
  count "$f" "$num (review |planner )?personas" "personas" "$pers"
  count "$f" "$num persona files" "persona files" "$pers"
  # "N files" within a few words of "persona" counts every file under kit/personas, README included
  prose "$f" | grep -noiE "persona[^.]{0,30}$num files|$num files[^.]{0,30}persona" | while IFS=: read -r n m; do
    for x in $(printf '%s\n' "$m" | grep -oiE "$num files" | cut -d' ' -f1); do
      v="$(val "$(printf '%s' "$x" | tr 'A-Z' 'a-z')")"; [ "$v" = "$pfiles" ] || say "$f" "$n" "says $v files next to personas, the repo has $pfiles"
    done
  done
done

if [ -s "$out" ]; then cat "$out"; exit 1; fi
echo "docs ok: $(all_md | wc -l | tr -d ' ') markdown files checked"
