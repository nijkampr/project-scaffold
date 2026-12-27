#!/usr/bin/env bash
# Usage: bash tests/vs/long/test-long-isolation.sh
# What keeps the runs of one machine apart: one run at a time, the box (a fake podman stands in for it), the refusal of a
# set without one, no commit that the session did not make and no change of the world between two calls. Also which lines
# of a stream count as a helper agent.
. "$(dirname "$0")/test-long-lib.sh"

why() { rj .reason "$@"; }
sh_step() { jq -cn --arg sh "$1" --arg cmd "${2:-true}" '{calls: [{take: 9, bash: $cmd, sh: $sh}]}'; }
# start_bg <log name> [VAR=value ...] -- <arguments>: a runner in the background, $first is its pid
start_bg() {
  local log="$1" vars=(); shift
  while [ "$1" != -- ]; do vars+=("$1"); shift; done; shift
  ( ENVS_EXEC=exec envs VS=1 VS_SIDES=plain ${vars[@]+"${vars[@]}"} bash "$lng/run-long.sh" --out "$out" "$@" >"$c/$log" 2>&1 ) & first=$!
  guard "$first"
}
await() { local i=0; while ! eval "$1" && [ "$i" -lt 600 ]; do sleep 0.2; i=$((i + 1)); done; } # <condition>
end_bg() { kill "-$1" "$first" 2>/dev/null; wait "$first" 2>/dev/null; unguard; }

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
# ---- the box ----
# the calls of the engine, one JSON array each: [engine, argument...]
blog() { jq -rs "$1" "$bin/box.log" 2>/dev/null; }
logged() { blog "[.[] | select($1)] | length"; } # <jq condition on one call>
meta() { jq -r ".meta.$1" "$out/rec/${2:-trial-plain}/state.json"; }
mounts() { blog '[.[] | select(.[1] == "run" and .[2] == "-d")][0] as $r | [range($r | length) | select($r[.] == "-v") | $r[. + 1]] | join(" ")'; }
opt() { blog "[.[] | select(.[1] == \"run\" and .[2] == \"-d\")][0] as \$r | \$r[(\$r | index(\"$1\")) + 1]"; }
volume_rms() { blog '[.[] | select(.[1] == "volume") | .[1:] | join(" ")] | join(";")'; }
# every exec is in a container that was started for it, and killed and removed before the next one starts and at the end
closed() {
  [ "$(blog 'reduce .[] as $c ({open: false, bad: 0, execs: 0};
    if $c[1] == "run" and $c[2] == "-d" then (if .open then .bad += 1 else . end) | .open = true
    elif $c[1] == "kill" then .killed = true
    elif $c[1] == "rm" and .killed then .open = false | .killed = false
    elif $c[1] == "exec" then .execs += 1 | (if .open then . else .bad += 1 end)
    else . end) | .bad == 0 and (.open | not) and .execs > 0')" = true ] && [ -z "$(ls "$bin/box.containers")" ]
}

new_case box
token=tok-box-abcdef-123456
trial VS_BOX=podman CLAUDE_CODE_OAUTH_TOKEN="$token"
u="$(meta uuid)"; base="$(meta base)"; n="vs-long-$u"
t "box: a run in a box ends like any other" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(ncalls)" = 1 ]'
t "box: mounted are the work folder of the run at its own path and the two temp volumes of this run, nothing else" '[ "$(mounts)" = "$(cd "$sb" && pwd -P)${base#"$sb"}:$base $n-tmp:/tmp $n-vartmp:/var/tmp" ]'
t "box: the container carries the run id, with the limits, the user of this shell and the image by its id" '[ "$(opt --name)" = "$n" ] && [ "$(opt --cpus)" = 2 ] && [ "$(opt --memory)" = 4g ] && [ "$(opt --user)" = "$(id -u):$(id -g)" ] && [ "$(logged ".[1] == \"run\" and .[2] == \"-d\" and .[-3:] == [\"sha256:fakeimage\", \"sleep\", \"infinity\"] and any(. == \"--init\") and (any(. == \"--userns=keep-id\") | not)")" = 1 ]'
t "box: claude runs in the box, in the main repository, with the home of the run and the work command first on the PATH" '[ "$(logged ".[1] == \"exec\" and .[4] == \"$base/world/settlement-worker\"")" = 1 ] && [ "$(jq -r .HOME "$bin/boxenv.1")" = "$base/home" ] && has "$(jq -r .PATH "$bin/boxenv.1")" "$base/world/bin:/usr/local/sbin" && [ "$(jq -r .LANG "$bin/boxenv.1")" = C.UTF-8 ]'
t "box: the token is in the environment of the exec" '[ "$(jq -r .CLAUDE_CODE_OAUTH_TOKEN "$bin/boxenv.1")" = "$token" ]'
t "box: and on no command line of the engine, and in no file of the run" '[ "$(logged "any(contains(\"$token\"))")" = 0 ] && [ "$(logged ".[1] == \"exec\" and any(. == \"CLAUDE_CODE_OAUTH_TOKEN\")")" = 1 ] && [ -z "$(grep -rl "$token" "$out" "$sb" "$lng/box" 2>/dev/null)" ]'
t "box: the record says which box, image, version and limits" '[ "$(rj ".box | [.kind, .image, .version, .cpus, .memory] | join(\",\")")" = "podman,sha256:fakeimage,9.9.9 (fake),2,4g" ] && [ "$(meta box.image)" = sha256:fakeimage ] && [ "$(rj ".isolation")" = null ]'
t "box: the container of the call is killed and removed after it" 'closed'
t "box: the temp volumes go once the run is over, and only those" '[ "$(volume_rms)" = "volume rm -f $n-tmp $n-vartmp" ]'
t "box: every container and volume named is of this run" '[ "$(blog "[.[][] | scan(\"vs-long-[0-9a-f][0-9a-f-]{35}\")] | unique | join(\" \")")" = "$n" ]'
run VS_BOX=podman -- --report
t "box: the report does not call it not isolated" 'not has "$o" "not isolated"'

new_case box-sides
trial_two() { run VS_UNBOXED= VS_SIDES="plain kit" VS_BOX=podman -- --trial --total 100; }
trial_two
t "box: a plan of several runs needs no VS_UNBOXED" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj .status trial-kit)" = done ] && [ "$(rj .isolation trial-kit)" = null ]'
t "box: each run has a container and temp volumes of its own" '[ "$(meta uuid)" != "$(meta uuid trial-kit)" ] && has "$(volume_rms)" "vs-long-$(meta uuid)-tmp" && has "$(volume_rms)" "vs-long-$(meta uuid trial-kit)-tmp" && [ "$(logged ".[1] == \"run\" and any(. == \"vs-long-$(meta uuid trial-kit)-tmp:/tmp\")")" = 1 ]'

new_case box-docker
trial VS_BOX=docker VS_BOX_CPUS=1.5 VS_BOX_MEMORY=512m VS_BOX_IMAGE=my-box
t "box: docker too, with the image and limits asked for" '[ "$(rj .status)" = done ] && [ "$(logged ".[0] != \"docker\"")" = 0 ] && [ "$(opt --cpus)" = 1.5 ] && [ "$(opt --memory)" = 512m ] && [ "$(logged ".[1] == \"image\" and .[-1] == \"my-box\"")" = 1 ] && [ "$(rj .box.kind)" = docker ]'

new_case box-rootless
echo true > "$bin/box-rootless"
trial VS_BOX=podman
t "box: rootless podman keeps the user of this shell" '[ "$(rj .status)" = done ] && [ "$(logged ".[1] == \"run\" and any(. == \"--userns=keep-id\")")" = 1 ]'

refused() { [ "$rc" = 2 ] && has "$o" "$1" && [ "$(ncalls)" = 0 ] && [ ! -e "$out/rec/trial-plain" ] && [ ! -e "$c/machine.lock" ] && [ ! -e "$out/.lock" ]; }
new_case box-version
echo "1.0.0 (old)" > "$bin/box-version"
trial VS_BOX=podman
t "box: a box with another version of Claude Code is refused, both named" 'refused "1.0.0 (old)" && has "$o" "9.9.9 (fake)" && [ "$(logged ".[1] == \"run\" and .[2] == \"-d\"")" = 0 ]'
t "box: the version is asked without a network" '[ "$(logged ".[1:4] == [\"run\", \"--rm\", \"--network=none\"]")" = 1 ]'
new_case box-no-image
: > "$bin/box-no-image"
trial VS_BOX=podman
t "box: without the image nothing starts" 'refused "there is no image vs-long-box"'
new_case box-bad
trial VS_BOX=lxc
t "box: VS_BOX is podman or docker" 'refused "VS_BOX is podman or docker"'
trial VS_BOX=podman VS_BOX_MEMORY=lots
t "box: a memory limit that is no size is refused" 'refused VS_BOX_MEMORY'

new_case box-fail
: > "$bin/box-run-fail"
trial VS_BOX=podman
t "box: a box that cannot start stops the run before any call, to be resumed" '[ "$rc" = 3 ] && has "$o" "box of the run could not be started" && [ "$(ncalls)" = 0 ] && [ "$(rj .status)" = stopped ] && [ ! -e "$out/rec/trial-plain/c1/began" ] && [ ! -e "$out/rec/trial-plain/c1/ended" ]'

new_case box-resume
plan '{"calls": [{"take": 2, "end": "limit", "reset": 999999}, {"take": 9}]}'
trial VS_BOX=podman
n="vs-long-$(meta uuid)"
t "box: a stopped run keeps its temp volumes and no container" '[ "$rc" = 3 ] && [ "$(volume_rms)" = "" ] && closed'
trial
t "box: it does not go on without the box" '[ "$rc" = 2 ] && has "$o" "another box" && [ "$(ncalls)" = 1 ]'
echo sha256:rebuilt > "$bin/box-image"
run VS_BOX=podman -- --resume-run trial-plain --total 100
t "box: nor with another image" '[ "$rc" = 2 ] && has "$o" "another box" && [ "$(ncalls)" = 1 ]'
rm "$bin/box-image"
run VS_BOX=podman -- --resume-run trial-plain --total 100
t "box: a resume mounts the same temp volumes again" '[ "$(rj .status)" = done ] && [ "$(logged ".[1] == \"run\" and any(. == \"$n-tmp:/tmp\") and any(. == \"$n-vartmp:/var/tmp\")")" = 2 ] && closed && [ "$(volume_rms)" = "volume rm -f $n-tmp $n-vartmp" ]'

new_case box-probe
conf kill_after 2
plan '{"calls": [{"take": 2, "sleep": 30}, {"take": 9}]}'
trial VS_BOX=podman
t "box: the probe kills the container too, so nothing of the call lives on" '[ "$(rj ".calls[0].killed_by")" = probe ] && [ "$(rj .status)" = done ] && closed && [ "$(logged ".[1] == \"kill\"")" = 2 ]'

new_case box-signal
plan '{"calls": [{"take": 2, "sleep": 30}, {"take": 9}]}'
start_bg first.log VS_BOX=podman -- --trial --total 100
await '[ -e "$bin/boxenv.1" ]'; sleep 1
end_bg TERM
n="vs-long-$(meta uuid)"
t "box: after a signal the container of the run is gone and its volumes stay" '[ "$(rj .status)" = stopped ] && closed && [ "$(volume_rms)" = "" ] && [ "$(logged ".[1] == \"kill\" and .[2] != \"$n\"")" = 0 ]'

new_case box-hard
plan '{"calls": [{"take": 2, "sleep": 60}, {"take": 9}]}'
start_bg first.log VS_BOX=podman -- --trial --total 100
await 'jq -e .pid "$out/rec/trial-plain/state.json" >/dev/null 2>&1 && [ -e "$bin/boxenv.1" ]'; sleep 1
end_bg KILL
kill -KILL -- "-$(jq -r .pid "$out/rec/trial-plain/state.json")" 2>/dev/null
rm -rf "$out/.lock" "${c:?}/machine.lock"; : > "$bin/box.log"
n="vs-long-$(meta uuid)"
run VS_BOX=podman -- --resume-run trial-plain --total 100
t "box: a resume first ends the container that a killed runner left" '[ "$(rj .status)" = done ] && [ "$(blog "[.[] | .[1:3] | join(\" \")] | (map(startswith(\"kill \")) | index(true)) < index(\"run -d\")")" = true ] && [ -z "$(ls "$bin/box.containers")" ]'

# ---- without a box ----
new_case plain-many
run VS_UNBOXED= -- --trial --total 100
t "unboxed: a trial of several sides is refused, with the ways out" '[ "$rc" = 2 ] && has "$o" "more than one run" && has "$o" VS_BOX && has "$o" VS_UNBOXED && [ "$(ncalls)" = 0 ] && [ ! -e "$out" ]'
run VS_UNBOXED= VS_SIDES=plain VS_RUNS=1 -- --total 100
t "unboxed: so is a counted set, also of one run" '[ "$rc" = 2 ] && has "$o" "more than one run" && [ "$(ncalls)" = 0 ]'
run VS_UNBOXED= -- --trial --list
t "unboxed: --list is not" '[ "$rc" = 0 ] && has "$o" "would run: trial-kit"'
run VS_SIDES="plain kit" -- --trial --total 100
t "unboxed: VS_UNBOXED=1 runs them, and each record says it was not isolated" '[ "$rc" = 0 ] && [ "$(rj .isolation)" = "not isolated: shared temp folders" ] && [ "$(rj .isolation trial-kit)" = "not isolated: shared temp folders" ] && [ "$(rj .box)" = null ]'
run -- --report
t "unboxed: and so does the report, for each" '[ "$(printf "%s\n" "$o" | grep -c "not isolated: shared temp folders")" = 2 ]'
t "unboxed: no container engine is called" '[ ! -e "$bin/box.log" ]'
new_case plain-one
trial VS_UNBOXED=
t "unboxed: one run needs no VS_UNBOXED and is marked all the same" '[ "$rc" = 0 ] && [ "$(rj .isolation)" = "not isolated: shared temp folders" ]'
run VS_UNBOXED= -- --screen --total 100
t "unboxed: nor does a screen" '[ "$rc" = 0 ] && [ "$(rj .isolation screen-1)" = "not isolated: shared temp folders" ]'

# ---- the image ----
t "image: the version of Claude Code is a build argument, and no key is one" 'grep -q "^ARG CLAUDE_VERSION$" "$lng/box/Containerfile" && [ "$(grep -c "^ARG " "$lng/box/Containerfile")" = 1 ] && grep -qF "@anthropic-ai/claude-code@\${CLAUDE_VERSION}" "$lng/box/Containerfile" && not grep -qiE "^(ARG|ENV|LABEL) .*(token|key|secret)" "$lng/box/Containerfile"'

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

# a call that was stopped before its session started marks no end, else what another program did before it would be hidden
real_git="$(command -v git)"
slow_git() { # a git that hangs in the look at the world while $c/slow is there, and says so
  printf '#!/bin/sh\ncase "$*" in *for-each-ref*) [ -e "%s/slow" ] && { echo $$ > "%s/hung"; exec sleep 60; };; esac\nexec "%s" "$@"\n' "$c" "$c" "$real_git" > "$bin/git"
  chmod +x "$bin/git"
}
worldly world-interrupted
echo other > "$w/added-by-another"
slow_git; : > "$c/slow"
start_bg second.log -- --resume-run trial-plain --total 100
await '[ -s "$c/hung" ]'
rm "$c/slow"
# the signal waits for the look to end; ending it is what an interrupt from the terminal does to both
kill -TERM "$first"; pkill -TERM -P "$first" -f "long_account.py before"
wait "$first" 2>/dev/null; unguard; kill "$(cat "$c/hung")" 2>/dev/null
t "world: a call stopped while the world was looked at marks no end" '[ "$(rj .status)" = stopped ] && [ -e "$out/rec/trial-plain/c2/call.json" ] && [ ! -e "$out/rec/trial-plain/c2/ended" ] && [ "$(ncalls)" = 1 ]'
run -- --resume-run trial-plain --total 100
t "world: so the change is still seen by the call after it" '[ "$(rj .status)" = invalid ] && has "$(why)" "changed between two calls"'

new_case world-box
plan '{"calls": [{"take": 2, "end": "limit", "reset": 999999}, {"take": 9}]}'
trial VS_BOX=podman
w="$(meta base)/world/settlement-worker"
echo 30 > "$bin/box-run-sleep"
: > "$bin/box.log"
start_bg second.log VS_BOX=podman -- --resume-run trial-plain --total 100
await '[ "$(logged ".[1] == \"run\" and .[2] == \"-d\"")" = 1 ]'
echo other > "$w/added-while-the-box-started"
pkill -TERM -P "$first"; end_bg TERM
rm "$bin/box-run-sleep"
run VS_BOX=podman -- --resume-run trial-plain --total 100
t "world: nor does a call stopped while its box was started" '[ "$(rj .status)" = invalid ] && has "$(why)" "changed between two calls"'

# the other side of it: a session that did start and whose end nobody saw cannot be blamed for its own commit
new_case world-cut
plan '{"calls": [{"take": 2, "end": "limit", "reset": 999999}, {"commit_env": "TERM", "sleep": 60}, {"take": 9}]}'
trial
start_bg second.log -- --resume-run trial-plain --total 100
w="$(meta base)/world/settlement-worker"
await '[ -f "$w/kept.txt" ] && [ -z "$(git -C "$w" status --porcelain 2>/dev/null)" ]'; sleep 1
end_bg KILL
kill -KILL -- "-$(jq -r .pid "$out/rec/trial-plain/state.json")" 2>/dev/null
rm -rf "$out/.lock" "${c:?}/machine.lock"
run -- --resume-run trial-plain --total 100
t "world: the commit of a session whose runner was killed is not a change by another" '[ "$(rj .status)" = done ]'

new_case end-unmarked
plan "$(jq -cn --arg sh "mkdir -p $out/rec/trial-plain/c1/ended" '{calls: [{take: 9, bash: "true", sh: $sh}]}')"
trial
t "world: a call whose end cannot be marked makes the run invalid" '[ "$(rj .status)" = invalid ] && has "$(why)" "could not be marked"'

# a record of a run that was started without the committer of its own says so
new_case notes
trial
jq 'del(.meta.committer)' "$out/rec/trial-plain/state.json" > "$c/state" && cp "$c/state" "$out/rec/trial-plain/state.json"
python3 -B "$lng/long_account.py" record "$out/rec/trial-plain" "done" ""
t "commit: the record of a run without the setting says the check was off" 'has "$(rj .notes.checks)" "commits of others"'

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
