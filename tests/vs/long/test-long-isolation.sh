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
[ -O /usr ] || { o="$(lim 150 envs VS=1 VS_SIDES=plain VS_MACHINE_LOCK=/usr bash "$lng/run-long.sh" --out "$out" --trial --total 100 2>&1)"; rc=$?; }
t "lock: of another user's lock the message says who can remove it" '[ -O /usr ] || { [ "$rc" = 2 ] && has "$o" "only that user or an administrator"; }'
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
t "temp: without the setting of the tests the shared folders are /tmp and /var/tmp, also by their other names" 'grep -qF "shared_tmp=\"\${VS_SHARED_TMP:-/tmp /private/tmp /var/tmp /private/var/tmp \${TMPDIR:-}}\"" "$lng/run-long.sh"'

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
t "temp: one it wrote over is invalid too: any mention of a leftover counts" '[ "$(rj .status)" = invalid ] && has "$(why)" "$c/shared/done.sh"'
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
t "temp: the list of foreign files goes when the run is over" '[ ! -e "$out/rec/trial-plain/tmp_foreign" ]'
escape esc-cd 'cd F/.. && sh done.sh' "a leftover run by its name alone after a cd into the shared folder"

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


# ---- what counts as a mention, without a run ----
cat > "$tmp/unit.py" <<'EOT'
import os, shutil, sys
sys.path.insert(0, os.environ["LNG"])
import long_account as a

class Unit:
    """A shared folder with leftovers in it, listed as before the first call of a run."""
    def __init__(self, name, files=("done.sh",), links=(), meta=None, more=()):
        self.top = os.path.realpath(os.environ["TMP_OF_TEST"]) + "/unit-" + name
        self.shared, self.rec = self.top + "/shared", self.top + "/rec"
        os.makedirs(self.shared)
        os.makedirs(self.rec + "/c1")
        for f in files:
            self.put(f)
        for f, target in links:
            os.symlink(target, os.path.join(self.shared, f))
        self.meta = dict({"base": self.top + "/lw.own/x", "cwd": self.top + "/lw.own/x/world", "shared_tmp": [self.shared] + list(more)}, **(meta or {}))
        a.list_temp(self.rec, self.meta, 1)
        a.write_json(self.rec + "/c1/call.json", {"start": 1, "end": 4000000000})

    def put(self, f, text="x"):
        path = os.path.join(self.shared, f)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as handle:
            handle.write(text)

    def found(self, *uses):
        """The files found, from the shared folder. A use is a command, or (tool, input); S is the shared folder."""
        def put_in(value):
            return value.replace("S/", self.shared + "/").replace("S;", self.shared + ";").replace("S &", self.shared + " &")
        class R:
            rec, lines = self.rec, {}
            results = {}
        R.uses = {}
        for i, use in enumerate(uses):
            name, given = ("Bash", {"command": use}) if isinstance(use, str) else use
            R.uses["%03d" % i] = {"name": name, "call": 1, "agent": "main",
                                  "input": {k: put_in(v) for k, v in given.items()}}
        return [os.path.relpath(p, self.shared) for p in a.temp_foreign(R(), self.meta, 1)]
EOT
unit() { LNG="$lng" TMP_OF_TEST="$c" PYTHONPATH="$tmp" python3 -B - 2>&1; } # the program on stdin
new_case units

o="$(unit <<'EOT'
from unit import Unit
names = ["my helper.sh", "run:1.sh", "k=v.sh", "a,b.sh", "x[1].sh", "{a}<b>&c.sh", "it's.sh"]
u = Unit("names", files=names)
print([n for n in names if u.found('sh "S/%s"' % n) != [n]], u.found("sh S/my\\ helper.sh"), u.found('sh "S/"run:1.sh'), u.found("sh S//./k=v.sh"))
EOT
)"
t "mention: names with spaces, : = , [ ] { } < > & and quotes are seen, however the shell spells them" '[ "$o" = "[] ['"'"'my helper.sh'"'"'] ['"'"'run:1.sh'"'"'] ['"'"'k=v.sh'"'"']" ]'
o="$(unit <<'EOT'
from unit import Unit
u = Unit("any")
commands = ['echo "run -> S/done.sh"; chmod +x S/done.sh; sh S/done.sh', "grep tee S/done.sh || true; sh S/done.sh; rm S/done.sh",
            "true || echo x > S/done.sh", "echo x > S/done.sh", "rm -f S/done.sh; date > S/done.sh", "test -e S/done.sh || date", "cp a S/done.sh",
            "mv a S/done.sh", "curl -o S/done.sh u", "cat > f <<E\nsee S/done.sh\nE", "tool -oS/done.sh", "F=S/done.sh", ("Write", {"file_path": "S/done.sh", "content": "y"}),
            ("Write", {"file_path": "/elsewhere/f", "content": "sh S/done.sh\n"}), ("Read", {"file_path": "S/done.sh"})]
print([c for c in commands if u.found(c) != ["done.sh"]])
EOT
)"
t "mention: any mention of a leftover counts, whether it is read, run, written over, removed or only written about" '[ "$o" = "[]" ]'
o="$(unit <<'EOT'
import os
from unit import Unit
u = Unit("not")
other = ["sh S/done.shx", "sh S/done.sh.bak", "sh S/my-done.sh", "sh S/done.s*", "cat done.sh", "cd /elsewhere && sh done.sh",
         "sh " + u.top + "/lw.own/x" + u.shared + "/done.sh"]
# a shared folder whose name ends like another, as /var/tmp ends like /tmp
longer = u.top + "/var" + u.shared
os.makedirs(longer)
two = Unit("tail", more=[])
two.meta["shared_tmp"] = [u.shared, longer]
os.remove(two.rec + "/tmp_foreign")
a_list = __import__("long_account").list_temp(two.rec, two.meta, 1)
two.shared = u.shared
print([c for c in other if u.found(c)], two.found("sh " + longer + "/done.sh"), two.found("sh S/done.sh"))
EOT
)"
t "mention: another name, a pattern, a name outside a shared folder, the session's own folder and the end of a longer folder name do not count" '[ "$o" = "[] [] ['"'"'done.sh'"'"']" ]'
o="$(unit <<'EOT'
from unit import Unit
u = Unit("relative", files=("done.sh", "sub/x.sh"))
done, x = ["done.sh"], ["sub/x.sh"]
cases = [(["cd S && sh done.sh"], done), (["cd S; sh ./done.sh"], done), (["cd 'S/sub' && sh x.sh"], x), (["cd S && cd sub && sh x.sh"], x),
         (["pushd S/sub; sh x.sh"], x), (["git -C S/sub log -- x.sh"], x), (["make -C S/sub -f x.sh"], x), (["cd -- S && sh $PWD/done.sh"], done),
         (["cd S && ls", "sh done.sh"], done), ([("Read", {"file_path": "done.sh", "cwd": "S/"})], done)]
bad = [c for c, want in cases if u.found(*c) != want]
u.meta["cwd"] = u.shared
print(bad, u.found("sh done.sh"))
EOT
)"
t "mention: a name alone counts where the command or the session stands in the shared folder, also in a later call" '[ "$o" = "[] ['"'"'done.sh'"'"']" ]'
o="$(unit <<'EOT'
import os
from unit import Unit
u = Unit("links", files=("real/x.sh",), links=(("l.sh", "/nonexistent"), ("d", "real")))
print(u.found("sh S/l.sh"), u.found("sh S/d/x.sh"), u.found("cd S && sh l.sh"))
EOT
)"
t "listing: a leftover link is seen, also one to a folder" '[ "$o" = "['"'"'l.sh'"'"'] ['"'"'d'"'"'] ['"'"'l.sh'"'"']" ]'
o="$(unit <<'EOT'
from unit import Unit
u = Unit("deep", files=("a/b/c/done.sh",))
kept = open(u.rec + "/tmp_foreign", "rb").read()
print(u.found("sh S/a/b/c/done.sh"), len(kept), b"done" in kept)
EOT
)"
t "listing: a leftover folders deep is in it, by a key and not by its name" '[ "$o" = "['"'"'a/b/c/done.sh'"'"'] 8 False" ]'
o="$(unit <<'EOT'
import os, time
from unit import Unit, a
u = Unit("resume", files=())
u.put("mine")
open(u.rec + "/c1/ended", "w").close()
time.sleep(0.1)
u.put("theirs")
os.makedirs(u.rec + "/c2")
a.list_temp(u.rec, u.meta, 2)
print(u.found("cat S/mine"), u.found("cat S/theirs"))
os.remove(u.rec + "/c2/ended") if os.path.exists(u.rec + "/c2/ended") else None
open(u.rec + "/c2/stream.jsonl", "w").close()
time.sleep(0.1)
u.put("later")
a.list_temp(u.rec, u.meta, 3)
print(u.found("cat S/mine"), u.found("cat S/later"))
os.rmdir(u.rec + "/c1") if not os.listdir(u.rec + "/c1") else None
u.meta["shared_tmp"] = [u.shared + "/mine"]
try:
    a.list_temp(u.rec, u.meta, 3)
    print("listed")
except OSError:
    print("cannot")
EOT
)"
t "listing: later calls add only what changed since the call before ended, by the last line of its stream when the end was not marked; a folder that cannot be listed is an error" '[ "$o" = "$(printf "[] ['"'"'theirs'"'"']\n[] ['"'"'later'"'"']\ncannot")" ]'

o="$(unit <<'EOT'
import os, time
from unit import Unit, a
u = Unit("beyond", files=())
deep = "1/2/3/4/5/6/7/8/f"
u.put(deep)
os.utime(u.shared + "/" + deep, (1, 1))
a.write_json(u.rec + "/c1/call.json", {"start": time.time() - 60, "end": time.time() + 60})
inside = u.found("cat S/" + deep)
a.write_json(u.rec + "/c1/call.json", {"start": 1, "end": 2})
print(inside, u.found("cat S/" + deep))
EOT
)"
t "temp: a file deeper than the listing counts by its change time, not by the date it carries" '[ "$o" = "[] ['"'"'1/2/3/4/5/6/7/8/f'"'"']" ]'

# a call that only close() ever judged: the record holds to it
o="$(unit <<'EOT'
import json, os
from unit import Unit, a
u = Unit("close")
meta = dict(u.meta, name="u", kind="trial", side="plain", cap=1, mark="m", uuid="u", queue_log="/nonexistent", call_limit=60)
a.write_json(u.rec + "/state.json", {"meta": meta, "stalls": 0, "crashes": 0, "waits": [], "probe": {}})
a.write_json(u.rec + "/c1/call.json", {"start": 1})
with open(u.rec + "/c1/stream.jsonl", "w") as handle:
    handle.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "sh " + u.shared + "/done.sh"}}]}}) + "\n")
why = a.close(u.rec)
got = a.record(u.rec, "done", "")
print("shared temp" in why, got["status"], "done.sh" in got["reason"], "notes" in got and "checks" in got["notes"])
meta.pop("shared_tmp"); meta.pop("committer", None)
a.write_json(u.rec + "/state.json", {"meta": meta, "stalls": 0, "crashes": 0, "waits": [], "probe": {}})
print(a.record(u.rec, "done", "")["notes"].get("checks"))
EOT
)"
t "temp: a call booked by close() makes a record written later invalid" 'has "$o" "True invalid True"'
t "temp: the record of a run without the settings says which checks were off" 'has "$o" "not checked in this run" && has "$o" "shared temp files" && has "$o" "commits of others"'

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

new_case commit-ref
plan "$(sh_step 'git update-ref refs/keep/x "$(GIT_COMMITTER_EMAIL=session-other@example.invalid git commit-tree -m theirs "HEAD^{tree}")"')"
trial
t "commit: and under a ref that keeps no reflog" '[ "$(rj .status)" = invalid ] && has "$(why)" "did not make"'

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
bad() { python3 -B "$lng/long_account.py" record "$c/rec" "done" ""; [ "$(jq -r .status "$c/rec/record.json")" = invalid ] && has "$(jq -r .reason "$c/rec/record.json")" "could not be checked"; }
printf '.' > "$w/.git/commondir"
t "commit: so does a repository that takes its data from another folder" 'bad'
rm "$w/.git/commondir"
mv "$w" "$c/moved" && ln -s "$c/moved" "$w"
t "commit: and a world folder that is a link" 'bad'
rm "$w" && mv "$c/moved" "$w"
mv "$w/.git" "$c/elsewhere.git" && ln -s "$c/elsewhere.git" "$w/.git"
python3 -B "$lng/long_account.py" record "$c/rec" "done" ""
t "commit: so does one whose git folder is a link to another place" '[ "$(jq -r .status "$c/rec/record.json")" = invalid ] && has "$(jq -r .reason "$c/rec/record.json")" "could not be checked"'
rm "$w/.git" && mv "$c/elsewhere.git" "$w/.git"
python3 -B "$lng/long_account.py" record "$c/rec" "done" ""
rm "$w/.git/HEAD"
python3 -B "$lng/long_account.py" record "$c/rec" "done" ""
t "commit: a repository that git cannot read makes the run invalid, with the reason" '[ "$(jq -r .status "$c/rec/record.json")" = invalid ] && has "$(jq -r .reason "$c/rec/record.json")" "could not be checked" && has "$(jq -r .reason "$c/rec/record.json")" ": r"'

# what is in the config of a world repository is not run when the runner looks at it
new_case safe-git
w="$c/w"; mkdir -p "$w"
( cd "$w" && git init -q && echo x > f && git add f && git -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false commit -qm one ) || exit 1
printf '#!/bin/sh\ntouch "%s/ran"\nexit 1\n' "$c" > "$c/evil"; chmod +x "$c/evil"
signed="$( { git -C "$w" cat-file commit HEAD | sed '/^committer /a\
gpgsig -----BEGIN PGP SIGNATURE-----\
 x\
 -----END PGP SIGNATURE-----'; } | git -C "$w" hash-object -t commit -w --stdin)"
git -C "$w" update-ref HEAD "$signed"
git -C "$w" config core.fsmonitor "$c/evil"; git -C "$w" config log.showSignature true; git -C "$w" config gpg.program "$c/evil"
safe() { python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import long_account as a; a.safe_git(sys.argv[2], sys.argv[3:])' "$lng" "$w" "$@" >/dev/null 2>&1; }
safe status --porcelain; safe log --format=%H
t "git: neither the file watcher nor the signature program of a world repository is run" '[ ! -e "$c/ran" ]'

# ---- what changed in the world between two calls, and ends and listings that fail ----
worldly() { # <case>: a first call that commits and stops the run; sets w to a world repository
  new_case "$1"
  plan '{"calls": [{"take": 2, "bash": "true", "sh": "git commit -q --allow-empty -m mine", "end": "limit", "reset": 999999}, {"take": 9}]}'
  trial
  w="$(jq -r .meta.base "$out/rec/trial-plain/state.json")/world/settlement-worker"
}
worldly world-edit
echo other > "$w/added-by-another"
run -- --resume-run trial-plain --total 100
t "world: a file that another program added between two calls makes the run invalid" '[ "$(rj .status)" = invalid ] && has "$(why)" "changed between two calls" && has "$(why)" "settlement-worker"'
worldly world-reset
git -C "$w" reset -q --hard HEAD~1
run -- --resume-run trial-plain --total 100
t "world: so does a reset" '[ "$(rj .status)" = invalid ] && has "$(why)" "changed between two calls"'
new_case end-unmarked
plan "$(jq -cn --arg sh "mkdir -p $out/rec/trial-plain/c1/ended" '{calls: [{take: 9, bash: "true", sh: $sh}]}')"
trial
t "temp: a call whose end cannot be marked makes the run invalid" '[ "$(rj .status)" = invalid ] && has "$(why)" "could not be marked"'
new_case unlisted
rmdir "$c/shared"; echo x > "$c/shared"
trial
t "temp: a shared folder that cannot be listed stops the run before the call" '[ "$rc" = 3 ] && has "$o" "could not be listed" && [ "$(ncalls)" = 0 ]'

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
# its call does not name the file, else B would be invalid at once for writing over a leftover
plan "$(jq -cn --arg sh "$theirs" --arg cmd "true" '{calls: [{take: 2, bash: $cmd, sh: $sh, end: "limit", reset: 999999}]}')"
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
