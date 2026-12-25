#!/usr/bin/env bash
# Usage: bash tests/lint-chains.sh <file>
# Fails when a line calls a case helper (a function that counts a case) and then continues with && || or ;
# The helper counts one case and the rest of the chain would run uncounted, so a failing link would pass unseen.
# Chain the conditions inside the helper instead (upx "<description>" '<a && b>'). Helpers are the functions of the
# file that count a case (count=$((count + 1)) in any spacing, ((count++)), ((count += 1))), plus the functions that call one.
# Leading VAR=value words (SHA=abc check ...) are skipped before the helper is recognised.
# Prints "<line>: <text>" per offender and exits 1; exits 0 when there is none. Quoted text and $( ) are skipped.
# It also fails when a function name is defined twice: the second definition replaces the first for every later caller. The same
# one-line definition written again changes nothing and passes (a block of the suite that runs on its own carries one).
[ -f "${1:-}" ] || { echo "usage: lint-chains.sh <file>" >&2; exit 2; }
awk '
function skipparen(s, j,   d, c) { # s[j] is an opening parenthesis: the index of its partner
  d = 0
  for (; j <= length(s); j++) {
    c = substr(s, j, 1)
    if (c == "\\") { j++; continue }
    if (c == "\047") { j = index(substr(s, j + 1), "\047") + j; continue }
    if (c == "\"") { j = skipdq(s, j); continue }
    if (c == "(") d++
    else if (c == ")") { d--; if (d == 0) return j }
  }
  return length(s)
}
function skipdq(s, j,   c) { # s[j] is a double quote: the index of the closing one
  for (j++; j <= length(s); j++) {
    c = substr(s, j, 1)
    if (c == "\\") { j++; continue }
    if (c == "\"") return j
    if (c == "$" && substr(s, j + 1, 1) == "(") j = skipparen(s, j + 1)
  }
  return length(s)
}
# The word that ends a here-document opened on this line, "" when none is. A << inside quotes, a comment or <<< opens none.
function heredoc(s,   j, k, c, t) {
  for (j = 1; j <= length(s); j++) {
    c = substr(s, j, 1)
    if (c == "\\") j++
    else if (c == "$" && substr(s, j + 1, 1) == "\047") { for (j += 2; j <= length(s) && substr(s, j, 1) != "\047"; j++) if (substr(s, j, 1) == "\\") j++ }
    else if (c == "\047") { k = index(substr(s, j + 1), "\047"); if (k) j += k }
    # a double quote that is not closed on the line is read on as code: "$(cat <<E opens a here-document
    else if (c == "\"") { k = skipdq(s, j); if (k > j && substr(s, k, 1) == "\"") j = k }
    else if (c == "#" && (j == 1 || substr(s, j - 1, 1) ~ /[ \t]/)) return ""
    else if (substr(s, j, 3) == "<<<") j += 2
    else if (match(substr(s, j), /^<<-?[ ]*["\047]?[A-Za-z_][A-Za-z_0-9]*["\047]?/)) { t = substr(s, j, RLENGTH); gsub(/^<<-?[ ]*["\047]?|["\047]$/, "", t); return t }
  }
  return ""
}
function word(s, j,   w) { w = ""; while (substr(s, j, 1) ~ /[A-Za-z_0-9]/) { w = w substr(s, j, 1); j++ } return w }
# Logical lines: a backslash at the end joins the next line.
# Here-document bodies are data, not calls: skipped.
{ if (term != "") { if ($0 == term) term = ""; next } }
{ if (pending != "") { cur = pending " " $0; startnr = pstart } else { cur = $0; startnr = FNR }
  if (cur ~ /\\$/) { pending = substr(cur, 1, length(cur) - 1); pstart = startnr; next }
  pending = ""
  n++; lines[n] = cur; nr[n] = startnr
  term = heredoc(cur) }
END {
  # Function bodies: a one-line function ends on its own line, a longer one at a line that starts with a brace.
  for (i = 1; i <= n; i++) if (match(lines[i], /^[A-Za-z_][A-Za-z_0-9]*\(\) *\{/)) {
    name = substr(lines[i], 1, index(lines[i], "(") - 1); body = lines[i]; k = i
    if (lines[i] ~ /\{ *(#.*)?$/) { while (k < n && lines[k + 1] !~ /^\}/) { k++; body = body "\n" lines[k] } }
    fbody[name] = body; fname[++nf] = name
  }
  # count=$((count + 1)) in any spacing, ((count++)) and ((count += 1))
  pat = "count[ ]*=[ ]*[$][(][(][ ]*count[ ]*[+][ ]*1[ ]*[)][)]|[(][(][ ]*count[ ]*([+][+]|[+]=[ ]*1)[ ]*[)][)]"
  for (i = 1; i <= nf; i++) if (match(fbody[fname[i]], pat)) helper[fname[i]] = 1
  for (pass = 0; pass < 3; pass++) for (i = 1; i <= nf; i++) { f = fname[i]; if (f in helper) continue
    b = fbody[f]; sub(/^[^{]*\{/, "", b)
    for (h in helper) if (match(b, "(^|[^A-Za-z_0-9])" h "([^A-Za-z_0-9]|$)")) { helper[f] = 1; break } }
  bad = 0
  for (i = 1; i <= n; i++) {
    s = lines[i]; if (s ~ /^[ \t]*#/) continue
    whole = s; sub(/^[ \t]+/, "", whole)
    while (match(s, /(^|;|&&|[|][|]|[{]|(^|[ \t])(then|do|else))[ \t]*[A-Za-z_][A-Za-z_0-9]*[(][)][ \t]*[{]/)) {
      name = substr(s, RSTART, RLENGTH); s = substr(s, RSTART + RLENGTH)
      sub(/[(][)][ \t]*[{]$/, "", name); sub(/^.*[^A-Za-z_0-9]/, "", name)
      one = (index(whole, name "()") == 1 && whole ~ /[}]$/) ? whole : ""
      if (!(name in seen)) { seen[name] = nr[i]; was[name] = one }
      else if (one == "" || one != was[name]) { print nr[i] ": function " name " is defined twice, first at line " seen[name]; bad = 1 }
    }
  }
  for (i = 1; i <= n; i++) {
    s = lines[i]
    if (s ~ /^[ \t]*#/ || s ~ /^[A-Za-z_][A-Za-z_0-9]*\(\)/) continue
    atstart = 1; active = 0; hit = 0; j = 1; len = length(s)
    while (j <= len && !hit) {
      c = substr(s, j, 1); c2 = substr(s, j, 2)
      if (c == " " || c == "\t") { j++; continue }
      if (c == "\047") { j = index(substr(s, j + 1), "\047") + j + 1; atstart = 0; continue }
      if (c == "\"") { j = skipdq(s, j) + 1; atstart = 0; continue }
      if (c == "$" && substr(s, j + 1, 1) == "(") { j = skipparen(s, j + 1) + 1; atstart = 0; continue }
      if (c == "(") { j = skipparen(s, j) + 1; atstart = 1; active = 0; continue }
      if (c == "\\") { j += 2; continue }
      if (c == "#" && (j == 1 || substr(s, j - 1, 1) ~ /[ \t]/)) break
      if (c2 == "&&" || c2 == "||") { if (active) hit = 1; atstart = 1; active = 0; j += 2; continue }
      if (c == ";") { rest = substr(s, j + 1); sub(/^[ \t]+/, "", rest)
        if (active && rest != "" && rest !~ /^(done|fi|esac|then|do|\})([^A-Za-z_0-9]|$)/ && rest !~ /^#/) hit = 1
        atstart = 1; active = 0; j++; continue }
      if (c == "|" || c == "&") { atstart = 1; active = 0; j++; continue }
      if (atstart) { w = word(s, j)
        if (w != "" && substr(s, j + length(w), 1) == "=") { # a leading VAR=value word: skip it, the command comes next
          j += length(w) + 1
          while (j <= len && substr(s, j, 1) !~ /[ \t]/) {
            c = substr(s, j, 1)
            if (c == "\047") j = index(substr(s, j + 1), "\047") + j + 1
            else if (c == "\"") j = skipdq(s, j) + 1
            else if (c == "$" && substr(s, j + 1, 1) == "(") j = skipparen(s, j + 1) + 1
            else if (c == "\\") j += 2
            else j++
          }
          continue }
        if (w != "") { atstart = 0
          if (w == "if" || w == "then" || w == "do" || w == "else" || w == "while" || w == "until" || w == "for") atstart = 1
          else active = (w in helper) && substr(s, j + length(w), 1) != "="
          j += length(w); continue }
        atstart = 0 }
      j++
    }
    if (hit) { print nr[i] ": " lines[i]; bad = 1 }
  }
  exit bad
}' "$1"
