#!/usr/bin/env bash
# PreToolUse on Bash: refuse a few commands when the call comes from a helper agent (scout, reviewer, a builder).
# Refused: gh pr merge (any flags), a merge through gh api (the pulls/N/merge endpoint, the mergePullRequest mutation),
# and a git push to the default branch: forced or not, HEAD:main, +main, refs/heads/main, a delete, and a bare git push
# (or git push origin, or HEAD) while the checkout is on the default branch.
# The main session is never touched: only a call with an agent_id in its input is looked at.
# This catches mistakes. It is not a security boundary: Bash has other ways to do the same thing (a script, a variable
# holding the command, eval, a tool that calls git for you). The boundary is the ruleset on GitHub.
# How: the command is split on ; && || | & ( ) and newlines (not inside quotes, and without heredoc bodies), and each part
# is judged by its first words: after VAR=x, command, exec, env, time, nohup, sudo, rtk, timeout N, then/do/else/{/!, then git (-C dir, -c k=v, --git-dir ...) or
# gh (-R repo ...). A command that only mentions these words (grep, echo, a commit message, a PR body) is let through.
# A # that starts a word is a comment up to the end of the line. Not looked into: bash -c, xargs, eval, scripts.
# In doubt, it allows: a wrong refusal in the middle of a build costs more than a missed odd spelling.
# The default branch comes from refs/remotes/origin/HEAD, else whichever of main and master exists, else both. No network.
# Odd input, no jq, a command over 30000 characters: it exits quietly and allows. Never blocks anything but the above.
# Settings (environment variables):
#   CC_AGENT_GUARD_OFF    1 switches the hook off (set it in the env block of settings.json or in the shell that starts
#                         Claude Code, like the other CC_ variables)

[ "${CC_AGENT_GUARD_OFF:-0}" = "1" ] && exit 0
IN="$(cat)"
# Cheap exits before anything is started: the main session (no agent_id in the input) and commands without merge or push.
case "$IN" in *agent_id*) ;; *) exit 0 ;; esac
case "$IN" in *merge*|*push*) ;; *) exit 0 ;; esac
command -v jq >/dev/null 2>&1 || exit 0

# One jq start: a header line (kind, agent, tool, cwd joined by the unit separator), then the command as it is.
J="$(jq -r '
  def s(f): (try f catch null) | if type == "string" then . else "" end | gsub("[[:cntrl:]]"; " ");
  if type == "object" then
    ([ "object", (if (.agent_id // "") != "" then "1" else "" end), s(.tool_name), s(.cwd) ] | join("\u001f")) + "\n" + (try (.tool_input.command | if type == "string" then . else "" end) catch "")
  else empty end' <<<"$IN" 2>/dev/null)"
HEAD1="${J%%$'\n'*}"; CMD="${J#*$'\n'}"
IFS=$'\x1f' read -r kind agent tool cwd <<<"$HEAD1"
[ "$kind" = object ] && [ -n "$agent" ] && [ "$tool" = Bash ] || exit 0
[ -n "$CMD" ] && [ "${#CMD}" -le 30000 ] || exit 0
[ -n "$cwd" ] && [ -d "$cwd" ] || cwd="${CLAUDE_PROJECT_DIR:-.}"

refuse() { # <what> <instead>
  jq -nc --arg r "Refused by the agent guard: $1. $2" \
    '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $r}}'
  exit 0
}

# Split into parts, one line each, words joined by the unit separator, quotes removed. Heredoc bodies are dropped.
PARTS="$(CMD="$CMD" awk '
function endword() { if (have) { line = (nw ? line SEP : "") w; nw++ } w = ""; have = 0 }
function endpart() { endword(); if (nw) out = out line "\n"; line = ""; nw = 0 }
BEGIN {
  SEP = "\037"; s = ENVIRON["CMD"]; n = length(s); q = ""; i = 1; nh = 0
  while (i <= n) {
    c = substr(s, i, 1)
    if (q == "\047") { if (c == "\047") q = ""; else w = w c; i++; continue }
    if (q == "\"") {
      if (c == "\\") { w = w substr(s, i + 1, 1); i += 2; continue }
      if (c == "\"") q = ""; else w = w (c == "\n" ? " " : c)
      i++; continue
    }
    if (c == "\\") { d = substr(s, i + 1, 1); if (d != "\n") { w = w d; have = 1 } i += 2; continue }
    if (c == "\047" || c == "\"") { q = c; have = 1; i++; continue }
    if (c == " " || c == "\t") { endword(); i++; continue }
    if (c == "\n") {
      endpart(); i++
      for (h = 1; h <= nh; h++) {
        while (i <= n) {
          e = index(substr(s, i), "\n"); if (e == 0) { l = substr(s, i); i = n + 1 } else { l = substr(s, i, e - 1); i += e }
          sub(/\r$/, "", l); sub(/^[ \t]+/, "", l); if (l == hd[h]) break
        }
      }
      nh = 0; continue
    }
    if (c == ";" || c == "(" || c == ")" || c == "|") { endpart(); i++; continue }
    if (c == "&") {
      if (substr(s, i - 1, 1) ~ /[<>]/ || substr(s, i + 1, 1) == ">") { w = w c; have = 1; i++; continue }
      endpart(); i++; continue
    }
    if (c == "<" && substr(s, i, 2) == "<<" && substr(s, i, 3) != "<<<") {
      endword(); j = i + 2
      if (substr(s, j, 1) == "-") j++
      while (substr(s, j, 1) == " " || substr(s, j, 1) == "\t") j++
      qc = substr(s, j, 1); if (qc == "\047" || qc == "\"") j++; else qc = ""
      d = ""
      while (j <= n) { c = substr(s, j, 1); if (c ~ /[ \t\n;|&<>()\047"]/) break; d = d c; j++ }
      if (qc != "" && substr(s, j, 1) == qc) j++
      if (d != "") hd[++nh] = d
      i = j; continue
    }
    if (c == "#" && !have) { while (i <= n && substr(s, i, 1) != "\n") i++; continue }
    w = w c; have = 1; i++
  }
  endpart(); printf "%s", out
}' 2>/dev/null)"
[ -n "$PARTS" ] || exit 0

# default_branch: sets the global DEF to a name, or to "main master" when nothing says which one it is.
default_branch() { # <dir>
  local d="$1" b
  b="$(git -C "$d" symbolic-ref -q --short refs/remotes/origin/HEAD 2>/dev/null)"; b="${b#origin/}"
  if [ -n "$b" ]; then DEF="$b"; return 0; fi
  for b in main master; do
    if git -C "$d" show-ref -q --verify "refs/remotes/origin/$b" 2>/dev/null || git -C "$d" show-ref -q --verify "refs/heads/$b" 2>/dev/null; then DEF="$b"; return 0; fi
  done
  DEF="main master"
}
is_default() { case " $DEF " in *" $1 "*) return 0 ;; esac; return 1; }

abs() { case "$2" in /*) printf '%s' "$2" ;; *) printf '%s/%s' "$1" "$2" ;; esac; }

while IFS= read -r line; do
  IFS=$'\x1f' read -ra W <<<"$line"
  n=${#W[@]}; i=0
  # Words that only wrap the command.
  while [ "$i" -lt "$n" ]; do
    case "${W[$i]}" in
      [A-Za-z_]*=*|command|exec|env|time|builtin|nohup|rtk|sudo|then|do|else|\{|!) i=$((i + 1)) ;;
      timeout|gtimeout) case "${W[$((i + 1))]}" in ""|*[!0-9.smhd]*) break ;; esac; i=$((i + 2)) ;;
      *) break ;;
    esac
  done
  [ "$i" -lt "$n" ] || continue
  prog="${W[$i]##*/}"; i=$((i + 1))
  case "$prog" in
    cd)
      # cd into a folder: the later parts of this command look at that folder (matters for a bare push).
      [ "$i" -lt "$n" ] && [ -d "$(abs "$cwd" "${W[$i]}")" ] && cwd="$(cd "$(abs "$cwd" "${W[$i]}")" 2>/dev/null && pwd)"
      ;;
    gh)
      sub=; verb=; method=; fields=0; hit=; mut=0; apiend=; gq=
      while [ "$i" -lt "$n" ]; do
        a="${W[$i]}"; i=$((i + 1))
        if [ -z "$sub" ]; then
          case "$a" in -R|--repo|--hostname) i=$((i + 1)) ;; -*) ;; *) sub="$a" ;; esac
        elif [ "$sub" = pr ] && [ -z "$verb" ]; then
          case "$a" in -R|--repo) i=$((i + 1)) ;; -*) ;; *) verb="$a" ;; esac
        elif [ "$sub" = api ]; then
          # The endpoint is the first plain argument. Only it is judged for pulls/N/merge, and the text of a field only for graphql.
          case "$a" in
            -X|--method) method="${W[$i]}"; i=$((i + 1)) ;;
            -X?*) method="${a#-X}" ;;
            --method=*) method="${a#--method=}" ;;
            -f|-F|--field|--raw-field) fields=1; gq="$gq ${W[$i]}"; i=$((i + 1)) ;;
            --input) fields=1; i=$((i + 1)) ;;
            -H|--header|-q|--jq|-t|--template|--cache|--hostname) i=$((i + 1)) ;;
            -*) ;;
            *) [ -n "$apiend" ] || apiend="$a" ;;
          esac
        fi
      done
      case "$apiend" in
        *graphql) case "$gq" in *mergePullRequest*) hit="the mergePullRequest mutation"; mut=1 ;; esac ;;
        *pulls/*/merge|*pulls/*/merge\?*) hit="a merge through gh api" ;;
      esac
      MERGEMSG="A helper agent does not merge pull requests. Report to the coordinating session that the pull request is ready: it merges."
      if [ "$sub" = pr ] && [ "$verb" = merge ]; then refuse "gh pr merge" "$MERGEMSG"; fi
      if [ "$sub" = api ] && [ -n "$hit" ]; then
        # A plain GET of the merge endpoint only asks whether it is merged. Anything that would change something is refused.
        ok=0
        case "$method" in [Gg][Ee][Tt]) ok=1 ;; "") [ "$fields" = 0 ] && [ "$mut" = 0 ] && ok=1 ;; esac
        [ "$ok" = 1 ] || refuse "$hit" "$MERGEMSG"
      fi
      ;;
    git)
      dir="$cwd"; sub=
      while [ "$i" -lt "$n" ]; do
        a="${W[$i]}"; i=$((i + 1))
        case "$a" in
          -C) dir="$(abs "$dir" "${W[$i]}")"; i=$((i + 1)) ;;
          -c|--git-dir|--work-tree|--namespace|--exec-path) i=$((i + 1)) ;;
          -*) ;;
          *) sub="$a"; break ;;
        esac
      done
      [ "$sub" = push ] || continue
      refs=; nref=0; remote=; tagsonly=0; nr=0
      while [ "$i" -lt "$n" ]; do
        a="${W[$i]}"; i=$((i + 1))
        case "$a" in
          -o|--push-option|--repo|--receive-pack|--exec) i=$((i + 1)) ;;
          --tags) tagsonly=1 ;;
          -*) ;;
          *) nr=$((nr + 1)); if [ "$nr" = 1 ]; then remote="$a"; else refs="$refs"$'\n'"$a"; nref=$((nref + 1)); fi ;;
        esac
      done
      default_branch "$dir"
      cur="$(git -C "$dir" symbolic-ref -q --short HEAD 2>/dev/null)"
      if [ "$nref" = 0 ]; then
        [ "$tagsonly" = 1 ] && continue
        if [ -n "$cur" ] && is_default "$cur"; then
          refuse "git push from the default branch ($cur) with no branch named" "A helper agent does not push to the default branch. Push a feature branch instead (git push origin <feature-branch>) and report to the coordinating session."
        fi
        continue
      fi
      while IFS= read -r r; do
        [ -n "$r" ] || continue
        r="${r#+}"
        case "$r" in *:*) dst="${r##*:}" ;; *) dst="$r" ;; esac
        dst="${dst#refs/heads/}"
        [ "$dst" = HEAD ] && dst="$cur"
        if [ -n "$dst" ] && is_default "$dst"; then
          refuse "git push to the default branch ($dst)" "A helper agent does not push to the default branch. Push a feature branch instead (git push origin <feature-branch>) and report to the coordinating session."
        fi
      done <<<"$refs"
      ;;
  esac
done <<<"$PARTS"
exit 0
