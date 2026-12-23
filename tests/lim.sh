# The time limit of the test scripts, sourced by tests/run-tests.sh and tests/vs/test-runner.sh. (timeout(1) is not on a stock
# macOS.) Needs pgrep and pkill. Works with bash 3.2.
# lim <seconds> <command...>: runs the command and kills it, with everything below it, after the limit, so a hang fails a case
# instead of the whole run. A command cut off returns 143 when TERM ends it, and its own exit code when it traps TERM and exits
# with one. A command that ends in time keeps its exit code. The command itself is only sent TERM: one that ignores it, or whose
# TERM trap does not end (a loop of its own, or new processes again and again), still hangs the run.
command -v pgrep >/dev/null 2>&1 && command -v pkill >/dev/null 2>&1 || [ -n "${lim_warned-}" ] ||
  { lim_warned=1; echo "warning: lim: pgrep or pkill is missing, so processes below a command that runs over its limit survive"; }
# lim_below <pid>: freezes every process below that one and prints their ids. Frozen, none of them can start a new one unseen.
# A process whose parent already ended is no longer below anything and is not found.
lim_below() {
  local c
  for c in $(pgrep -P "$1" 2>/dev/null); do kill -STOP "$c" 2>/dev/null; echo "$c"; lim_below "$c"; done
}
# lim_kill <pid>: ends the process and everything below it, in this order: freeze all, send the process TERM and let it run (it
# handles its TERM while those below are still there, and can stop them itself), a moment later send TERM to those below and let
# them run, and after a second freeze what is left or was started since and KILL it. Those below get no TERM while the process
# handles its own: macOS kills a frozen process at once on TERM, and the process would see it die.
# What the command started by then, its TERM trap included, is looked for once, about a second after its TERM.
# Not found, and so left running: a process whose parent ends before the list is made, for example one that a TERM trap starts
# just before it exits.
lim_kill() {
  local below left c
  kill -STOP "$1" 2>/dev/null || return 0
  below=$(lim_below "$1")
  kill "$1" 2>/dev/null; kill -CONT "$1" 2>/dev/null
  sleep 0.2; kill $below 2>/dev/null; kill -CONT $below 2>/dev/null; sleep 1
  left=""
  for c in $below; do kill -STOP "$c" 2>/dev/null && left="$left $c $(lim_below "$c")"; done
  # the process itself may still be cleaning up: what it started since is killed, it is not
  kill -STOP "$1" 2>/dev/null && { left="$left $(lim_below "$1")"; kill -CONT "$1" 2>/dev/null; }
  kill -KILL $left 2>/dev/null
}
# The watchdog closes its output at once, or a command substitution would wait for its sleep. Once it starts to kill it ignores
# TERM (and so does what it runs), so that the cleanup below cannot stop it halfway when the command ends first.
lim() {
  local secs=$1 p w rc; shift
  "$@" & p=$!
  ( exec >/dev/null 2>&1; sleep "$secs" || exit; trap '' TERM; set +e; lim_kill "$p" ) & w=$!
  while :; do
    # (the status is taken in a list: under set -e a bare wait that returns non-zero would end the shell here)
    wait "$p" && rc=0 || rc=$?
    # with job control on (set -m), bash 5 also returns when the job is only stopped, as lim_kill does: 128 plus the stop signal
    case $rc in 14[5-9]|150) ;; *) break ;; esac
    # ended meanwhile, or a command that exits with such a code itself: its status is the answer
    kill -0 "$p" 2>/dev/null || { wait "$p" && rc=0 || rc=$?; break; }
    sleep 0.05
  done
  { pkill -P "$w"; kill "$w"; wait "$w"; } 2>/dev/null || :
  return $rc
}
