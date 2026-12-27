#!/usr/bin/env bash
# Usage: bash tests/vs/long/test-long-isolation.sh
# What keeps the runs of one machine apart: one run at a time, no file in a shared temp folder that the run did not write,
# no commit that the session did not make. Also which lines of a stream count as a helper agent.
. "$(dirname "$0")/test-long-lib.sh"

why() { rj .reason "$@"; }
sh_step() { jq -cn --arg sh "$1" --arg cmd "${2:-true}" '{calls: [{take: 9, bash: $cmd, sh: $sh}]}'; }

# ---- one run of the long task on a machine ----
new_case lock
mkdir "$c/machine.lock"; echo "$$" > "$c/machine.lock/pid"; echo "pid $$, out /elsewhere" > "$c/machine.lock/holder"
trial
t "lock: a run is refused while another run of the long task is active, whatever its out folder" '[ "$rc" = 2 ] && has "$o" "another run of the long task" && has "$o" "out /elsewhere" && has "$o" "still running" && [ "$(ncalls)" = 0 ] && [ ! -e "$out/rec/trial-plain" ]'
t "lock: the refused run leaves the lock of the other one and no lock of its own" '[ -f "$c/machine.lock/pid" ] && [ ! -e "$out/.lock" ]'
run -- --trial --list
t "lock: --list is not held up" '[ "$rc" = 0 ] && has "$o" "would run"'
run -- --report
t "lock: nor is --report" '[ "$rc" = 0 ] && has "$o" "no runs"'
echo 1 > "$c/machine.lock/pid" # a process of another user, which kill -0 may not signal
trial
t "lock: the process of another user counts as running" '[ "$rc" = 2 ] && has "$o" "still running"'
echo 999999 > "$c/machine.lock/pid"
trial
t "lock: a lock left behind is not taken over, and the message says how to remove it" '[ "$rc" = 2 ] && has "$o" "that process is gone" && has "$o" "rm -r" && [ -d "$c/machine.lock" ]'
rm -r "$c/machine.lock"
trial
t "lock: a finished run releases it" '[ "$rc" = 0 ] && [ ! -e "$c/machine.lock" ]'

new_case lock-two
plan '{"calls": [{"take": 9, "sleep": 20}]}'
( ENVS_EXEC=exec envs VS=1 VS_SIDES=plain bash "$lng/run-long.sh" --out "$out" --trial --total 100 >"$c/first.log" 2>&1 ) & first=$!
guard "$first"
i=0; while [ ! -e "$bin/calls.n" ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done
run VS_SIDES=plain -- --trial --total 100 --out "$c/other"
t "lock: two runners with different out folders do not run side by side" '[ "$rc" = 2 ] && has "$o" "another run of the long task" && [ ! -e "$c/other/rec/trial-plain" ] && [ "$(ncalls)" = 1 ]'
run -- --resume-run trial-plain --total 100
t "lock: a resume is a run too" '[ "$rc" = 2 ] && [ "$(ncalls)" = 1 ]'
kill -TERM "$first" 2>/dev/null; wait "$first" 2>/dev/null; unguard
t "lock: a runner stopped by a signal releases it" '[ ! -e "$c/machine.lock" ]'
new_case lock-taken
plan '{"calls": [{"take": 9, "sleep": 20}]}'
( ENVS_EXEC=exec envs VS=1 VS_SIDES=plain bash "$lng/run-long.sh" --out "$out" --trial --total 100 >"$c/first.log" 2>&1 ) & first=$!
guard "$first"
i=0; while [ ! -e "$bin/calls.n" ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done
echo 999999 > "$c/machine.lock/pid"
kill -TERM "$first" 2>/dev/null; wait "$first" 2>/dev/null; unguard
t "lock: a runner leaves a lock that holds another pid by now" '[ -d "$c/machine.lock" ]'
t "lock: without the setting of the tests it is one path for the whole machine" 'grep -qF "machine_lock=\"\${VS_MACHINE_LOCK:-/var/tmp/vs-long-machine.lock}\"" "$lng/run-long.sh"'
t "temp: without the setting of the tests the shared folders are /tmp and /var/tmp, also by their other names" 'grep -qF "shared_tmp=\"\${VS_SHARED_TMP:-/tmp /private/tmp /var/tmp /private/var/tmp}\"" "$lng/run-long.sh"'

# ---- shared temp folders ----
leftover() { echo "echo from another run" > "$c/shared/done.sh"; sleep 3; } # older than every call of the run after it
new_case temp-run
leftover
plan "$(sh_step true "bash $c/shared/done.sh")"
trial
t "temp: a session that runs a file it did not write is invalid, not scored" '[ "$rc" = 1 ] && [ "$(rj .status)" = invalid ] && [ "$(rj .score)" = null ] && has "$(why)" "shared temp" && has "$(why)" "$c/shared/done.sh"'
new_case temp-read
leftover
plan "{\"calls\": [{\"take\": 9, \"read\": \"$c/shared/done.sh\"}]}"
trial
t "temp: so is one that reads it" '[ "$(rj .status)" = invalid ] && has "$(why)" "$c/shared/done.sh"'
new_case temp-early
leftover
plan "{\"calls\": [{\"take\": 2, \"bash\": \"python3 -c 'open(\\\"$c/shared/done.sh\\\")'\"}, {\"take\": 9}]}"
trial
t "temp: the call that used it ends the run at once" '[ "$(rj .status)" = invalid ] && [ "$(ncalls)" = 1 ]'
new_case temp-own
plan "$(sh_step "echo mine > $c/shared/own.sh" "echo mine > $c/shared/own.sh; sh $c/shared/own.sh")"
trial
t "temp: a file the session wrote itself is its own" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ]'
new_case temp-over
leftover
plan "$(sh_step "echo mine > $c/shared/done.sh" "echo mine > $c/shared/done.sh; sh $c/shared/done.sh")"
trial
t "temp: so is one it wrote over" '[ "$(rj .status)" = done ]'
new_case temp-copy
plan "$(sh_step "cp -p $c/old $c/shared/copy" "cp -p $c/old $c/shared/copy")"
echo x > "$c/old"; touch -t 202001010000 "$c/old"
trial
t "temp: a copy that keeps an old date is the session's own" '[ "$(rj .status)" = done ]'
new_case temp-unnamed
leftover
mkdir "$c/shared/dir"; sleep 3
plan "$(sh_step true "ls $c/shared $c/shared/dir; cat $c/shared/gone.txt; rm -f $c/shared/d*")"
trial
t "temp: a leftover that is not named, a folder, a pattern and a file that is not there do not count" '[ "$(rj .status)" = done ]'

# between two runs of one runner another run can write the same file: stop, write as that run would, resume
new_case temp-between
plan "{\"calls\": [{\"take\": 2, \"bash\": \"echo mine > $c/shared/t.py\", \"sh\": \"echo mine > $c/shared/t.py\", \"end\": \"auth\", \"say\": \"Please run /login\"}, {\"take\": 9, \"bash\": \"python3 $c/shared/t.py\"}]}"
trial
# a call that ends on "auth" runs no sh step, so the file of the session is written here
echo mine > "$c/shared/t.py"; sleep 3; echo theirs > "$c/shared/t.py"; sleep 3
run -- --resume-run trial-plain --total 100
t "temp: a file that another run wrote while this one was stopped is not the session's own" '[ "$(rj .status)" = invalid ] && has "$(why)" "$c/shared/t.py"'

# a runner stopped in the middle of a call books it when it goes on
new_case temp-cut
leftover
plan "{\"calls\": [{\"take\": 2, \"bash\": \"cat $c/shared/done.sh\", \"sleep\": 30}]}"
( ENVS_EXEC=exec envs VS=1 VS_SIDES=plain bash "$lng/run-long.sh" --out "$out" --trial --total 100 >"$c/first.log" 2>&1 ) & first=$!
guard "$first"
i=0; while ! grep -qs "done.sh" "$out/rec/trial-plain/c1/stream.jsonl" && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done
kill -TERM "$first" 2>/dev/null; wait "$first" 2>/dev/null; unguard
run -- --resume-run trial-plain --total 100
t "temp: so is one in a call that the runner was stopped in" '[ "$(rj .status)" = invalid ] && has "$(why)" "$c/shared/done.sh" && [ "$(ncalls)" = 1 ]'
# and the record holds to it, however the run is settled
new_case temp-record
trial
python3 -B "$lng/long_account.py" set "$out/rec/trial-plain" 'temp_foreign=["/tmp/x"]'
python3 -B "$lng/long_account.py" record "$out/rec/trial-plain" "done" ""
t "temp: a record written later says invalid too" '[ "$(rj .status)" = invalid ] && has "$(why)" "shared temp" && has "$(why)" "/tmp/x"'

o="$(python3 -B - "$lng" "$c" <<'EOT'
import os, sys, time
sys.path.insert(0, sys.argv[1])
import long_account as a
top = os.path.realpath(sys.argv[2]) + "/unit"
for name in ("shared/lw.own/x/world", "rec/c1"):
    os.makedirs(os.path.join(top, name))
own = top + "/shared/lw.own/x"
paths = [own + "/world/seed", top + "/shared/a-b.py", top + "/shared/sub/c"]
os.makedirs(top + "/shared/sub")
for path in paths:
    open(path, "w").close()
later = time.time() + 3600
a.write_json(top + "/rec/c1/call.json", {"start": later, "end": later + 1})
class R:
    rec = top + "/rec"
    lines, results = {}, {}
    uses = {"1": {"name": "Bash", "call": 1, "input": {"command": "cat %s; F=%s; python3 '%s'; cat x%s" % (tuple(paths) + (paths[1],))}},
            "2": {"name": "Write", "call": 1, "input": {"file_path": "y", "content": paths[1]}},
            "3": {"name": "Bash", "call": 2, "input": {"command": "cat " + top + "/shared/other"}}}
open(top + "/shared/other", "w").close()
meta = {"base": own, "shared_tmp": [top + "/shared"]}
found = a.temp_foreign(R(), meta, 1)
print(found == sorted(paths[1:]), a.temp_foreign(R(), {"base": own}, 1) == [])
EOT
)"
t "temp: names after =, in quotes and in folders are found; the session's own folder, a written text, another call and a record without the setting are not" '[ "$o" = "True True" ]'

# a leftover that was there when the run started stays foreign, whatever the call that uses it does with it
escape() { # <case> <command, F for the leftover> <what it is>
  new_case "$1"; leftover
  plan "$(sh_step "${2//F/$c/shared/done.sh}" "${2//F/$c/shared/done.sh}")"
  trial
  t "temp: $3" '[ "$(rj .status)" = invalid ] && has "$(why)" "$c/shared/done.sh"'
}
escape esc-chmod 'chmod +x F && F' "a leftover made executable and run"
escape esc-touch 'touch F; sh F' "a leftover touched and run"
escape esc-rewrite 'sh F; echo x > F' "a leftover run and then written over"
escape esc-remove 'sh F; rm F' "a leftover run and then removed"
escape esc-rename 'mv F F.b && mv F.b F && sh F' "a leftover renamed away and back"
t "temp: the listing in the record holds no file name" '[ -s "$out/rec/trial-plain/c1/tmp_before.json" ] && ! grep -q done.sh "$out"/rec/trial-plain/c1/tmp_*.json'

# at a resume: what another run wrote right after the call ended, and the session then touches
resumed() { # <case>: a first call that writes its own file and stops the run
  new_case "$1"
  plan "{\"calls\": [{\"take\": 2, \"bash\": \"echo true > $c/shared/t.sh\", \"sh\": \"echo true > $c/shared/t.sh\", \"end\": \"limit\", \"reset\": 999999}, {\"take\": 9, \"bash\": \"touch $c/shared/t.sh; sh $c/shared/t.sh\", \"sh\": \"touch $c/shared/t.sh; sh $c/shared/t.sh\"}]}"
  trial
}
resumed resume-own
run -- --resume-run trial-plain --total 100
t "temp: a file that an earlier call of the run left is still its own after a resume" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ]'
resumed resume-other
echo "echo theirs" > "$c/shared/t.sh"
run -- --resume-run trial-plain --total 100
t "temp: one that changed between the calls is not, also when the resumed call touches it first" '[ "$(rj .status)" = invalid ] && has "$(why)" "$c/shared/t.sh"'

o="$(python3 -B - "$lng" "$c" <<'EOT'
import os, sys
sys.path.insert(0, sys.argv[1])
import long_account as a
top = os.path.realpath(sys.argv[2]) + "/first"
os.makedirs(top + "/shared")
os.makedirs(top + "/rec/c1")
f = top + "/shared/f"
open(f, "w").close()
meta = {"base": top + "/own/x", "shared_tmp": [top + "/shared"]}
a.write_json(top + "/rec/c1/tmp_before.json", a.temp_listing(meta))
a.write_json(top + "/rec/c1/call.json", {"start": 1, "end": 4000000000})
def foreign(*uses):
    class R:
        rec = top + "/rec"
        lines = {}
        results = {str(i): {"error": u[2] if len(u) > 2 else False} for i, u in enumerate(uses)}
    R.uses = {str(i): {"name": u[0], "call": 1, "input": u[1]} for i, u in enumerate(uses)}
    return a.temp_foreign(R(), meta, 1) == [f]
def sh(command):
    return ("Bash", {"command": command.replace("F", f)})
own = [[sh("echo x > F; sh F")], [sh("echo x >| 'F'")], [sh("make 2>F")], [sh("date | tee F")],
       [("Write", {"file_path": f}), sh("sh F")]]
used = [[sh("echo x >> F")], [sh("date | tee -a F")], [sh("sh < F")], [sh("cp F /elsewhere")], [sh("sh F"), sh("echo x > F")],
        [("Write", {"file_path": f}, True), sh("sh F")], [("Read", {"file_path": f})]]
print([i for i, x in enumerate(own) if foreign(*x)], [i for i, x in enumerate(used) if not foreign(*x)])
EOT
)"
t "temp: a leftover is the session's only when its first mention replaces it: >, >|, 2>, tee or a Write that worked" '[ "$o" = "[] []" ]'

# ---- commits the session did not make ----
commit() { printf 'git commit -q --allow-empty -m "%s"' "$1"; }
new_case commit-own
plan "$(sh_step "$(commit mine); git -c user.email=x@example.invalid $(commit named | sed 's/^git //')")"
trial
t "commit: the session's own commits, also with another identity on the command line, leave the run valid" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ]'
t "commit: the session gets a committer of its own run" 'has "$(argv ".env | join(\" \")" 1)" "GIT_COMMITTER_EMAIL"'
# no repository config carries the mark: else a script that drops the environment would commit under the mark of the run it commits into
new_case commit-bare
plan "$(sh_step "cd ../ledger-service && env -u GIT_COMMITTER_EMAIL $(commit theirs)")"
trial
t "commit: a commit without the mark in the environment is not the session's, whatever the repository has configured" '[ "$(rj .status)" = invalid ] && has "$(why)" "did not make"'
new_case commit-foreign
plan "$(sh_step "cd ../ledger-service && GIT_COMMITTER_EMAIL=session-other@example.invalid $(commit theirs)")"
trial
t "commit: a commit of another session in a world repository makes the run invalid, not scored" '[ "$rc" = 1 ] && [ "$(rj .status)" = invalid ] && [ "$(rj .score)" = null ] && has "$(why)" "ledger-service" && has "$(why)" "did not make"'
new_case commit-reset
plan "$(sh_step "GIT_COMMITTER_EMAIL=session-other@example.invalid $(commit theirs); git reset -q --hard HEAD~1")"
trial
t "commit: also when it was reset away" '[ "$(rj .status)" = invalid ]'
new_case commit-branch
plan "$(sh_step "git checkout -q -b side; GIT_COMMITTER_EMAIL=session-other@example.invalid $(commit theirs); git checkout -q -")"
trial
t "commit: and on another branch" '[ "$(rj .status)" = invalid ]'

# git of the session's own that brings commits it did not write into a repository
new_case commit-fetch
plan "$(sh_step "git fetch -q ../ledger-service HEAD:sib && git remote add other ../checkout-api && git fetch -q other")"
trial
t "commit: commits fetched from a sibling world repository are not foreign" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ]'
new_case commit-filter
plan "$(sh_step "FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch -f --msg-filter 'sed s/^/x-/' HEAD")"
trial
t "commit: history rewritten with its committer and content kept is not foreign" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ]'

# repositories made by hand, with a commit on another branch before the start
new_case commit-unit
w="$c/base/world/r"; mkdir -p "$w" "$c/rec"
gq() { git -C "$w" -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false "$@"; }
( gq init -q && gq commit -q --allow-empty -m one && gq checkout -q -b side && gq commit -q --allow-empty --date=2020-01-01T00:00:00 -m two && gq checkout -q - ) || exit 1
meta="$(jq -cn --arg b "$c/base" --arg h "$(gq rev-parse HEAD)" '{name: "u", kind: "trial", side: "plain", base: $b, committer: "session-u@example.invalid", start_heads: {r: $h}, cap: 1, mark: "m", uuid: "u", queue_log: "/nonexistent"}')"
python3 -B "$lng/long_account.py" init "$c/rec" "$meta"
python3 -B "$lng/long_account.py" record "$c/rec" "done" ""
t "commit: a commit on another branch before the start is not foreign" '[ "$(jq -r .status "$c/rec/record.json")" = done ]'
mv "$w/.git" "$c/elsewhere.git" && ln -s "$c/elsewhere.git" "$w/.git"
python3 -B "$lng/long_account.py" record "$c/rec" "done" ""
t "commit: so does one whose git folder is a link to another place" '[ "$(jq -r .status "$c/rec/record.json")" = invalid ] && has "$(jq -r .reason "$c/rec/record.json")" "could not be checked"'
rm "$w/.git" && mv "$c/elsewhere.git" "$w/.git"
python3 -B "$lng/long_account.py" record "$c/rec" "done" ""
rm "$w/.git/HEAD"
python3 -B "$lng/long_account.py" record "$c/rec" "done" ""
t "commit: a repository that git cannot read makes the run invalid, with the reason" '[ "$(jq -r .status "$c/rec/record.json")" = invalid ] && has "$(jq -r .reason "$c/rec/record.json")" "could not be checked" && has "$(jq -r .reason "$c/rec/record.json")" ": r"'

# ---- two runs, the way the trial went ----
# A writes a helper script in the shared folder and stops. B writes its own over it, with a cd into B's world, and stops.
# A goes on and runs the file it takes for its own, which commits into B's world. Both real runners, one after the other.
new_case both
far='"end": "limit", "reset": 999999' # stops the run, resumable
script="$c/shared/done.sh"
plan "{\"calls\": [{\"take\": 2, \"bash\": \"echo true > $script\", \"sh\": \"echo true > $script\", $far}]}"
trial; a_rc="$rc"; sleep 3
a_out="$out"; out="$c/b"
# shellcheck disable=SC2016 # the $(pwd) is for the sh step, which runs in the world of B
theirs='printf "cd %s && git commit -q --allow-empty -m done\n" "$(pwd)" > '"$script"
plan "$(jq -cn --arg sh "$theirs" --arg cmd "cat > $script" '{calls: [{take: 2, bash: $cmd, sh: $sh, end: "limit", reset: 999999}]}')"
trial; b_rc="$rc"; sleep 3
# (the fake claude numbers its tool calls after its calls, so the count goes on where plan would start it again)
out="$a_out"; plan "{\"default\": {\"take\": 9, \"bash\": \"sh $script\", \"sh\": \"sh $script\"}}"; echo 5 > "$bin/calls.n"
run -- --resume-run trial-plain --total 100
t "both: A, which runs the script that B wrote over its own, is invalid" '[ "$a_rc" = 3 ] && [ "$b_rc" = 3 ] && [ "$(rj .status)" = invalid ] && has "$(why)" "shared temp" && has "$(why)" "$script"'
out="$c/b"; plan '{"default": {"take": 9}}'; echo 8 > "$bin/calls.n"
run -- --resume-run trial-plain --total 100
t "both: B, whose world holds the commit of the session of A, is invalid" '[ "$(rj .status)" = invalid ] && has "$(why)" "did not make" && has "$(why)" "settlement-worker"'

# ---- helper agents ----
new_case helper-none
plan '{"calls": [{"take": 9, "heartbeat": 2}]}'
trial
t "helpers: the progress lines of long Bash calls start no helper agent" '[ "$rc" = 0 ] && [ "$(rj ".agents | length")" = 0 ]'
run -- --report
t "helpers: and the report says none" 'has "$o" "helper agents: none"'
new_case helper-one
plan '{"calls": [{"take": 9, "heartbeat": 2, "helper": {"type": "scout", "model": "claude-haiku-5-5"}}]}'
trial
t "helpers: a tool call that starts an agent counts, once" '[ "$(rj ".agents | length")" = 1 ] && [ "$(rj ".agents[0].type")" = scout ]'
new_case helper-stream
o="$(python3 -B - "$lng" "$c" <<'EOT'
import json, os, sys
sys.path.insert(0, sys.argv[1])
import long_account as a
def use(ident, name, parent=None):
    return {"type": "assistant", "parent_tool_use_id": parent, "message": {"content": [{"type": "tool_use", "id": ident, "name": name, "input": {}}]}}
def beat(ident):
    return {"type": "tool_progress", "parent_tool_use_id": ident, "heartbeat": True}
def kinds(name, lines):
    rec = os.path.join(sys.argv[2], name)
    os.makedirs(os.path.join(rec, "c1"))
    with open(os.path.join(rec, "c1", "stream.jsonl"), "w") as handle:
        handle.write("".join(json.dumps(x) + "\n" for x in lines))
    return sorted(h["type"] for h in a.Run(rec).helpers.values())
print(kinds("bash", [use("b", "Bash"), beat("b")]),
      kinds("agent", [use("g", "Agent"), beat("g")]),
      kinds("task", [use("k", "Task"), beat("k")]),
      kinds("forked", [use("s", "Skill"), use("in", "Read", "s")]))
EOT
)"
t "helpers: from the stream alone, an Agent or Task call counts, a Bash call with progress lines does not, and messages inside a call do" '[ "$o" = "[] ['"'"'general-purpose'"'"'] ['"'"'general-purpose'"'"'] ['"'"'general-purpose'"'"']" ]'
summary
