# The time limit of the test scripts, sourced by tests/run-tests.sh and tests/vs/test-runner.sh. (timeout(1) is not on a stock
# macOS.) Needs pgrep. Works with bash 3.2.
# lim <seconds> <command...>: runs the command and kills it, with everything below it, after the limit, so a hang fails a case
# instead of the whole run. A command cut off returns 143, any other keeps its own exit code.
# lim_below <pid>: freezes every process below that one and prints their ids. Frozen, none of them can start a new one unseen.
# A process whose parent already ended is no longer below anything and is not found.
lim_below() {
  local c
  for c in $(pgrep -P "$1" 2>/dev/null); do kill -STOP "$c" 2>/dev/null; echo "$c"; lim_below "$c"; done
}
# lim_kill <pid>: ends the process and everything below it. It stays frozen until those below are gone (TERM, then KILL a second
# later for one that ignores it), so it cannot see them die and exit with a code of its own.
lim_kill() {
  local below
  kill -STOP "$1" 2>/dev/null || return 0
  below=$(lim_below "$1")
  [ -z "$below" ] || { kill $below; kill -CONT $below; sleep 1; kill -KILL $below; } 2>/dev/null
  kill "$1" 2>/dev/null; kill -CONT "$1" 2>/dev/null
}
# The watchdog closes its output at once, or a command substitution would wait for its sleep.
lim() {
  local secs=$1 p w rc; shift
  "$@" & p=$!
  ( exec >/dev/null 2>&1; sleep "$secs"; lim_kill "$p" ) & w=$!
  wait "$p"; rc=$?
  pkill -P "$w" 2>/dev/null; kill "$w" 2>/dev/null; wait "$w" 2>/dev/null
  return $rc
}
