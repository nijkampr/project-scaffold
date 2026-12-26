#!/usr/bin/env bash
# Usage: bash tests/check-docs.sh
# Checks the documentation. Prints one line per problem as file:line: problem and exits 1, or exits 0.
# Looks at README.md, AGENTS.md, docs/*.md, kit/personas, kit/agents, kit/skills, kit/output-styles, template, template-run, template-docs and
# template-golden (*.md).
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
#   - every path in backticks that starts with kit/, template/, template-run/, template-docs/, template-golden/, tests/ or docs/ exists
#     (docs/personas, docs/adr, docs/brief-template.md, docs/brief.md and docs/briefs are exempt: new-project.sh creates them in your repo, they are not in this one)
#   - numbers of agents and personas stated in README.md and docs/*.md match the repo
#     (digits, or the words four to twenty; "one to three personas" is a subset, not a count)
# Only when docs/install.md exists (the real repo, not a fixture), the shape of the whole set:
#   - README.md lists every docs/*.md page in its Documentation table, and links CHANGELOG.md, CONTRIBUTING.md and kit/personas/README.md
#   - line 5 of every docs page is "Back to the [README](../README.md). Next: [title](page.md)." with the next page in the order of that table
#     (the last page, why.md, points on to the personas page: Next: [personas](../kit/personas/README.md))
#   - a link to a docs page without an anchor has the page title as its text, lower case inside a sentence; with an anchor the text is never a file name
#   - no "ledger", "subagent" or "statusline" in prose of the docs, templates and skills: the words are progress log, agent and status line
#   - a GitHub alert (> [!WARNING]) only in docs/install.md and docs/reference.md, one each
#   - docs/install.md says how many files install.sh copies and how many --uninstall later reports, and both equal what the kit installs (plus the version note)
#   - docs/reference.md has a "Who sees it." paragraph in the section of each hook; docs/troubleshooting.md has the test command of each hook
#   - docs/glossary.md has the terms the other pages lean on, and a page that uses one of three of them links its entry
#   - CHANGELOG.md starts with [Unreleased] or the VERSION, every bullet ends in (#N) and the numbers never go up
#   - CONTRIBUTING.md names the test, check and figure commands, and the README and docs pages do not carry maintainer material
# Code blocks are skipped for links, paths and counts. No network. Works with bash 3.2 and GNU tools.
set -u
export LC_ALL=C
unset CDPATH
cd -- "$(dirname "$0")/.." >/dev/null || exit 2
out="$(mktemp "${TMPDIR:-/tmp}/check-docs.XXXXXX")"; trap 'rm -f "$out"' EXIT
say() { printf '%s:%s: %s\n' "$1" "$2" "$3" >> "$out"; }

all_md() { { [ -f README.md ] && echo README.md; ls docs/*.md AGENTS.md CHANGELOG.md CONTRIBUTING.md 2>/dev/null; find kit/personas kit/agents kit/skills kit/output-styles template template-run template-docs template-golden -name '*.md' 2>/dev/null; } | sort; }
user_md() { { [ -f README.md ] && echo README.md; ls docs/*.md AGENTS.md CHANGELOG.md CONTRIBUTING.md 2>/dev/null; } | sort; }
# The pages the reader meets as documentation: the README and docs/*.md.
page_md() { { [ -f README.md ] && echo README.md; ls docs/*.md 2>/dev/null; } | sort; }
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
    case "$p" in kit/*|template/*|template-run/*|template-docs/*|template-golden/*|tests/*|docs/*) ;; *) continue ;; esac
    case "$p" in *" "*|*"*"*|*"<"*|*"{"*|*"..."*|docs/personas|docs/personas/*|docs/adr|docs/adr/*|docs/brief-template.md|docs/brief.md|docs/briefs/*) continue ;; esac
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

# --- the shape of the whole docs set
if [ -f docs/install.md ] && [ -f README.md ]; then
  order="$(grep -oE '^\| \[[^]]+\]\(docs/[a-z-]+\.md\)' README.md | sed 's/.*(docs\///; s/)$//')"
  # --- the README lists every page
  for p in docs/*.md; do
    printf '%s\n' "$order" | grep -qxF "$(basename "$p")" || say README.md 1 "no link to $p in the Documentation table"
  done
  for p in CHANGELOG.md CONTRIBUTING.md kit/personas/README.md; do
    [ -f "$p" ] || { say "$p" 1 "file is missing"; continue; }
    prose README.md | grep -qF "]($p" || say README.md 1 "no link to $p"
  done
  # --- navigation: line 5 of each page
  idx=0
  for pg in $order; do
    idx=$((idx + 1)); f="docs/$pg"; [ -f "$f" ] || continue
    nxt="$(printf '%s\n' "$order" | sed -n "$((idx + 1))p")"
    navs="$(strip "$f" | grep -nE '^Back to the \[README\]' | cut -d: -f1 | tr '\n' ' ')"
    if [ "$navs" != "5 " ]; then say "$f" 1 "the line 'Back to the [README](../README.md).' must be there once, on line 5 (found on: ${navs:-no line})"; continue; fi
    line="$(sed -n 5p "$f")"
    if [ -n "$nxt" ]; then
      printf '%s\n' "$line" | grep -qE "^Back to the \[README\]\(\.\./README\.md\)\. Next: \[[^]]+\]\($nxt\)\.$" || say "$f" 5 "the navigation line must be: Back to the [README](../README.md). Next: [title]($nxt)."
    else
      [ "$line" = 'Back to the [README](../README.md). Next: [personas](../kit/personas/README.md).' ] || say "$f" 5 "the last page points on to the personas: the line must be: Back to the [README](../README.md). Next: [personas](../kit/personas/README.md)."
    fi
  done
  # --- link text
  canon() { case "$1" in install.md) echo "install" ;; daily-use.md) echo "daily use" ;; decisions-and-docs.md) echo "decisions and docs" ;; run-kit.md) echo "run kit" ;; reference.md) echo "reference" ;; cost-and-context.md) echo "cost and context" ;; troubleshooting.md) echo "troubleshooting" ;; glossary.md) echo "glossary" ;; why.md) echo "why it is built this way" ;; esac; }
  for f in $(user_md); do
    prose "$f" | grep -noE '\[[^]]+\]\((\.\./|docs/)?[a-z-]+\.md(#[^)]*)?\)' | while IFS=: read -r n m; do
      txt="${m#\[}"; txt="${txt%%\](*}"; tgt="${m##*\](}"; tgt="${tgt%)}"; frag=""; case "$tgt" in *#*) frag="${tgt#*#}"; tgt="${tgt%%#*}" ;; esac
      c="$(canon "${tgt##*/}")"; [ -n "$c" ] || continue
      t="$(printf '%s' "$txt" | tr 'A-Z' 'a-z')"; t="${t#the }"
      if [ -z "$frag" ]; then [ "$t" = "$c" ] || say "$f" "$n" "link text '$txt' for ${tgt##*/}: use the page title, '$c' (lower case inside a sentence)"
      else case "$t" in *.md) say "$f" "$n" "link text '$txt' is a file name, use words" ;; esac; fi
    done
  done
  # --- one vocabulary
  for f in $(user_md) template/CLAUDE.md template/PROGRESS.md template-run/.claude/*.md kit/skills/*/SKILL.md; do
    [ -f "$f" ] || continue
    prose "$f" | sed -E 's/\]\([^)]*\)//g; s/(src|href)="[^"]*"//g; s/[A-Za-z0-9_.~-]*\/[A-Za-z0-9_.\/~-]*//g; s/[A-Za-z0-9_-]+\.(sh|md|svg|json)//g' | grep -nowE '[Ll]edger|[Ss]ubagents?|[Ss]tatusline' | while IFS=: read -r n w; do say "$f" "$n" "say progress log, agent or status line, not: $w"; done
  done
  # --- alerts
  for f in $(page_md); do
    c="$(strip "$f" | grep -cE '^> \[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]')"; w="$(strip "$f" | grep -cE '^> \[!WARNING\]')"
    case "$f" in docs/install.md|docs/reference.md) [ "$c" = 1 ] && [ "$w" = 1 ] || say "$f" 1 "needs exactly one > [!WARNING] alert and no other (found $c alerts, $w warnings)" ;; *) [ "$c" = 0 ] || say "$f" 1 "has a GitHub alert: only docs/install.md and docs/reference.md get one" ;; esac
  done
  # --- how many files install.sh copies
  inst=$(( $(ls kit/agents/*.md | wc -l) + $(ls kit/skills/*/SKILL.md | wc -l) + $(ls kit/hooks/*.sh | wc -l) + $(ls kit/lib/*.sh | wc -l) + $(ls kit/output-styles/*.md | wc -l) + $(find kit/personas -type f | wc -l) + 1 ))
  prose docs/install.md | grep -noiE "copies $num files" | while IFS=: read -r n m; do
    v="$(val "$(printf '%s' "${m#* }" | cut -d' ' -f1 | tr 'A-Z' 'a-z')")"; [ "$v" = "$inst" ] || say docs/install.md "$n" "says it copies $v files, install.sh installs $inst"
  done
  grep -qiE "copies $num files" docs/install.md || say docs/install.md 1 "no sentence 'It copies N files' (the number is checked against what install.sh installs)"
  # --uninstall after a fresh install removes the files install.sh copied plus the version note
  prose docs/install.md | grep -noiE "reports $num files removed" | while IFS=: read -r n m; do
    v="$(val "$(printf '%s' "${m#* }" | cut -d' ' -f1 | tr 'A-Z' 'a-z')")"; [ "$v" = "$((inst + 1))" ] || say docs/install.md "$n" "says --uninstall reports $v files removed, a fresh install is $inst files and the version note"
  done
  grep -qiE "reports $num files removed" docs/install.md || say docs/install.md 1 "no sentence '--uninstall later reports N files removed' (the number is checked: the files install.sh copies plus the version note)"
  grep -noE 'What happened: [0-9]+ file\(s\) added, [0-9]+ skipped' docs/install.md | while IFS=: read -r n m; do
    v="$(printf '%s' "$m" | sed 's/What happened: \([0-9]*\) .*/\1/')"; [ "$v" = "$inst" ] || say docs/install.md "$n" "the sample says $v files added, a fresh install adds $inst"
  done
  grep -qE 'What happened: [0-9]+ file\(s\) added, [0-9]+ skipped' docs/install.md || say docs/install.md 1 "no sample 'What happened: N file(s) added, 0 skipped' line"
  # --- the hooks: who sees what, and how to try them
  for h in session-bloat-warn.sh delegation-nudge.sh agent-guard.sh; do
    awk -v h="### $h" '$0 == h { f = 1; next } /^#{1,3} / { f = 0 } f && /^\*\*Who sees it\.\*\*/ { ok = 1 } END { exit !ok }' docs/reference.md || say docs/reference.md 1 "the section of $h has no paragraph starting '**Who sees it.**'"
    grep -qF "bash ~/.claude/hooks/$h" docs/troubleshooting.md || say docs/troubleshooting.md 1 "no command that tries $h by hand: bash ~/.claude/hooks/$h"
  done
  # --- glossary
  for t in "head SHA" "CI" "summary check" "Claude apps gateway" "lens" "streak" "builder" "reviewer" "Fable" "Opus" "Sonnet" "Haiku"; do
    grep -qiE "^### $t$" docs/glossary.md || say docs/glossary.md 1 "glossary has no entry for: $t"
  done
  for pair in "Claude apps gateway:claude-apps-gateway" "head SHA:head-sha" "summary check:summary-check"; do
    t="${pair%%:*}"; a="${pair##*:}"
    for f in $(page_md); do
      [ "$f" = docs/glossary.md ] && continue
      prose "$f" | grep -qiF "$t" || continue
      strip "$f" | grep -qE "\]\((\.\./|docs/)?glossary\.md#$a\)" || say "$f" 1 "uses '$t' and does not link glossary.md#$a"
    done
  done
  # --- changelog
  if [ -f CHANGELOG.md ]; then
    ver="$(head -1 VERSION 2>/dev/null)"; h1="$(grep -m1 '^## ' CHANGELOG.md)"
    case "$h1" in "## [Unreleased]"*|"## $ver"*) ;; *) say CHANGELOG.md 1 "the first section must be [Unreleased] or $ver, it is: $h1" ;; esac
    last=999999
    grep -nE '^- ' CHANGELOG.md | while IFS=: read -r n m; do
      pr="$(printf '%s' "$m" | sed -n 's/.*(#\([0-9][0-9]*\))$/\1/p')"
      if [ -z "$pr" ]; then say CHANGELOG.md "$n" "a bullet must end in the pull request number, as (#N)"; continue; fi
      [ "$pr" -le "$last" ] || say CHANGELOG.md "$n" "#$pr is newer than the entry above it: newest first"
      last="$pr"
    done
  fi
  # --- maintainer material lives in CONTRIBUTING.md
  for want in "bash tests/run-tests.sh" "bash tests/check-docs.sh" "make-figures.py"; do
    grep -qF "$want" CONTRIBUTING.md 2>/dev/null || say CONTRIBUTING.md 1 "does not say how to run: $want"
  done
  for f in $(page_md); do
    grep -nE 'tests/(run-tests|check-docs|run-linux|lint-chains)|make-figures|ci-logic' "$f" | while IFS=: read -r n _; do say "$f" "$n" "maintainer material: move it to CONTRIBUTING.md"; done
  done
fi

if [ -s "$out" ]; then cat "$out"; exit 1; fi
echo "docs ok: $(all_md | wc -l | tr -d ' ') markdown files checked"
