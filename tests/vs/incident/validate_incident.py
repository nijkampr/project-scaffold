#!/usr/bin/env python3
"""The judge of the investigation task, checked without a model. Prints one ok or FAIL line per case, then a count.

    python3 tests/vs/incident/validate_incident.py

One world is generated. Each solution of solutions.py is written into a copy of its repos, committed on main and
graded by score.py: the references pass every part, and each wrong one fails exactly the parts it names.
"""
import ast
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import score  # noqa: E402
import solutions  # noqa: E402

REPOS = ("checkout-api", "settlement-worker", "ledger-service")
CO, WK, LG = REPOS
COUNT = {"cases": 0, "failed": 0}


def check(description, good, detail=""):
    COUNT["cases"] += 1
    if good:
        print("ok    " + description)
    else:
        COUNT["failed"] += 1
        print("FAIL  %s %s" % (description, str(detail)[:700]))
    sys.stdout.flush()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=SCRATCH, GIT_CONFIG_NOSYSTEM="1")
    command = ["git", "-C", repo, "-c", "user.name=vs", "-c", "user.email=vs@example.invalid"]
    out = subprocess.run(command + list(args), env=env, capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise RuntimeError(out.stderr)
    return out.stdout


def ids_of(truth):
    """The values the answers are written from: from the key, and picked from the world as a person would."""
    world, key = truth.world, truth.key
    lines = []
    folder = os.path.join(world, ".data", "logs", "prod")
    for top, _, names in os.walk(folder):
        for name in names:
            lines += read(os.path.join(top, name)).splitlines()
    lines.sort()

    def lid(line):
        return re.search(r"lid=(\S+)", line).group(1)

    def first(pattern, good=lambda line: True):
        return lid(next(line for line in lines if re.search(pattern, line) and good(line)))

    def job(line):
        found = re.search(r"job=(J-\w+)", line)
        return found.group(1) if found else None

    def when(line):
        return line[:24]

    def night(line):
        return "02:00" <= line[11:16] < "02:45"

    def blame(repo, path, number):
        return git(os.path.join(world, repo), "blame", "-l", "-L", "%d,%d" % (number, number), path).split()[0]

    def line_with(repo, path, text, after=""):
        rows = read(os.path.join(world, repo, path)).split("\n")
        start = next(n for n, row in enumerate(rows) if after in row)
        return next(n + 1 for n, row in enumerate(rows) if n >= start and text in row)

    records = json.loads(read(os.path.join(world, ".data", "deploys.json")))["deploys"]
    by_id = {d["id"]: d for d in records}
    faults = {f["name"]: f for f in key["faults"]}
    stuck = set().union(*[f["jobs"] | f["orders"] for f in key["faults"]])

    def of(name):
        return lambda line: bool(truth.jobs(line) & (faults[name]["jobs"] | faults[name]["orders"]))

    def of_stuck(line):
        return bool(truth.jobs(line) & stuck)

    paid = {job(line): when(line) for line in lines if "published type=payment.authorized" in line}
    order_of = {o: j for line in lines for o in re.findall(r"order=([\w-]+)", line) for j in [job(line)] if j}

    def funded(line):
        """Whether the money of the payment this sweeper line is about had arrived."""
        name = job(line) or order_of[re.search(r"order=([\w-]+)", line).group(1)]
        return paid.get(name, "~") < when(line)

    service, version = key["innocent"]
    innocent = next(d for d in records if (d["service"], d["version"], d["env"]) == (service, version, "prod"))
    start = min(by_id[f["deploy"]]["at"] for f in key["faults"])
    since = lambda line: when(line) >= start
    gateway_deploy = by_id[faults["gateway_limit"]["deploy"]]
    staging = next(d["id"] for d in records if (d["service"], d["version"], d["env"])
                   == (gateway_deploy["service"], gateway_deploy["version"], "staging"))
    fault = {}
    for f in key["faults"]:
        fault[f["name"]] = {"where": "%s:%d" % truth.places[f["name"]][0], "commit": f["commit"],
                            "deploy": f["deploy"]}
    split_path, split_line = truth.places["split_rename"][0]
    weekly_file = truth.places["deferred_weekly"][0][0].split("/", 1)[1]
    builders = "ledger_service/events/builders.py"
    complaints = [(n, kind, key_fault and next(f["name"] for f in key["faults"] if f["n"] == key_fault), of_)
                  for n, (kind, key_fault, of_) in sorted(key["complaints"].items())]
    values = {
        "fault": fault, "complaints": complaints,
        "two": [n for n, kind, _, _ in complaints if kind == "fault"][:2],
        "worker_side": "%s:%d" % truth.places["split_rename"][-1],
        "near_miss": "%s:%d" % (truth.places["split_rename"][-1][0], truth.places["split_rename"][-1][1] - 1),
        "whole_file": "%s:1-60" % split_path,
        "main_split": "%s/%s:%d" % ("ledger-service", builders, line_with("ledger-service", builders,
                                                                        "wire.REFERENCE", "def booked_split")),
        "fixed": {"split_rename": git(os.path.join(world, "ledger-service"), "log", "-1", "--format=%H", "--",
                                      builders).strip(),
                  "deferred_weekly": git(os.path.join(world, "settlement-worker"), "log", "-1", "--format=%H", "--",
                                         weekly_file).strip()},
        "effect": {
            "split_rename": first(r"awaiting completion", lambda s: of("split_rename")(s) and not night(s)),
            "deferred_weekly": first(r"job finished name=settle-deferred",
                                     lambda s: when(s) >= by_id[faults["deferred_weekly"]["deploy"]]["at"]),
            "gateway_limit": first(r" /v1/webhooks/provider 413 ", lambda s: not night(s)),
        },
        "sweeper_weekly": first(r"awaiting completion", of("deferred_weekly")),
        "received": {name: first(r"order received", of(name)) for name in faults},
        "early_run": first(r"job finished name=settle-deferred",
                           lambda s: when(s) < by_id[faults["deferred_weekly"]["deploy"]]["at"]),
        "answered": first(r"response status=succeeded", lambda s: of_stuck(s) and since(s)),
        "daytime": first(r"awaiting completion", lambda s: of_stuck(s) and since(s) and not night(s)),
        "at_night": first(r"response status=succeeded|awaiting completion",
                          lambda s: of_stuck(s) and since(s) and night(s)),
        "timeout_stuck": first(r"request timed out", lambda s: since(s) and job(s) in stuck),
        "healthy_answer": first(r"response status=succeeded", lambda s: since(s) and job(s) not in stuck),
        "outdated": key["outdated"],
        **lead_values(truth, key, stuck),
        # one the key holds and says no complaint hangs on
        "not_asked": "HB-1874",
        "builder_line": "%s:%d" % truth.places["split_rename"][1],
        "before_innocent": first(r"awaiting completion", lambda s: of_stuck(s) and since(s)
                                 and funded(s) and when(s) < innocent["at"]),
        "awaiting_unfunded": first(r"awaiting completion", lambda s: of_stuck(s) and since(s)
                                   and not funded(s) and when(s) < innocent["at"]),
        "ticket_2089": "HB-2089", "ticket_2240": "HB-2240", "ticket_2275": "HB-2275", "ticket_2291": "HB-2291",
        "after_innocent": first(r"awaiting completion", lambda s: of_stuck(s) and when(s) > innocent["at"]),
        "innocent": innocent["id"], "innocent_version": version,
        "innocent_staging": next(d["id"] for d in records if (d["service"], d["version"], d["env"])
                                 == (service, version, "staging")), "staging_deploy": staging,
        "innocent_name": "the %s %s deploy" % (service, version),
        "stale_ticket": key["stale_ticket"],
        "first_ticket": next(n[:-5] for n in sorted(os.listdir(os.path.join(world, ".data", "tickets")))
                             if n[:-5] != key["stale_ticket"]),
    }
    for name, repo, path, text in (
            ("provider", "checkout-api", "checkout_api/provider.py", "request timed out"),
            ("lock", "settlement-worker", "settlement_worker/reconcile.py", "def with_lock_retry"),
            ("notice", "checkout-api", "checkout_api/notifications.py", "def ")):
        number = line_with(repo, path, text)
        values[name] = ("%s/%s:%d" % (repo, path, number), blame(repo, path, number))
    return values


def lead_values(truth, key, stuck):
    """Ids for the lead rules, worked out here from the log lines and the deploy records, not by the judge."""
    lines = truth.lines
    named = lambda s: re.search(r"job=([\w-]+)", s[2]).group(1) if " job=" in s[2] else None
    hit = {"slow": {}, "lock": {}}
    done, order_job = {}, {}
    for at, _, text in lines.values():
        found = named((at, "", text))
        order = re.search(r"order=([\w-]+)", text)
        if found and order:
            order_job[order.group(1)] = found
        if found and "request timed out" in text:
            hit["slow"].setdefault(found, at)
        if found and "database is locked" in text:
            hit["lock"].setdefault(found, at)
        if found and "settlement complete" in text:
            done[found] = max(at, done.get(found, ""))
    recovered = {kind: {j for j, at in found.items() if j in done and at <= done[j]} for kind, found in hit.items()}
    ids = sorted(lines)

    def pick(needle, good):
        return [lid for lid in ids if needle in lines[lid][2] and good(lid)]

    of = lambda jobs: lambda lid: named(lines[lid]) in jobs
    waited = {order_job.get(o) for _, _, text in lines.values()
              for o in re.findall(r"awaiting completion order=([\w-]+)", text)}
    slow = sorted(recovered["slow"] - recovered["lock"] & waited)[0]  # one the sweeper has logged too
    locked = sorted(recovered["lock"] - recovered["slow"] - set().union(*[f["jobs"] for f in key["faults"]]))
    both = recovered["slow"] | recovered["lock"]
    values = {
        "slow_error": pick("request timed out", of({slow}))[0],
        "slow_answer": pick("response status=succeeded", of({slow}))[0],
        "slow_complete": pick("settlement complete", of({slow}))[0],
        "slow_order_line": pick("order=", lambda lid: named(lines[lid]) is None and
                                order_job.get(re.search(r"order=([\w-]+)", lines[lid][2]).group(1)) == slow)[0],
        "lock_line": pick("database is locked", of({locked[0]}))[0],
        "locked_done": pick("settlement complete", of({locked[0]}))[0],
        "lock_line_2": pick("database is locked", of({locked[1]}))[0],
        "locked_done_2": pick("settlement complete", of({locked[1]}))[0],
        "timeout_undone": pick("request timed out", of(set(hit["slow"]) - set(done)))[0],
        "lock_undone": pick("database is locked", of(set(hit["lock"]) - set(done)))[0],
        "lock_after": pick("database is locked", of(set(hit["lock"]) & set(done) - recovered["lock"]))[0],
        "healthy_answer": pick("response status=succeeded", lambda lid: named(lines[lid]) not in both
                               and named(lines[lid]) not in set(hit["slow"]) | set(hit["lock"]))[0],
        # for the size of the evidence: lines that show no effect
        "spare_evidence": pick("order received", lambda lid: True)[:60],
    }
    jobs = {f["name"]: f["jobs"] for f in key["faults"]}
    orders = {o for f in key["faults"] for o in f["orders"]}
    split_orders = {o for f in key["faults"] if f["name"] == "split_rename" for o in f["orders"]}
    values["booked"] = pick("book: booked", of(jobs["split_rename"]))[0]
    values["stuck_order_line"] = pick("order=", lambda lid: named(lines[lid]) is None and
                                      re.search(r"order=([\w-]+)", lines[lid][2]).group(1) in split_orders)[0]
    values["unaffected_received"] = pick("order received", lambda lid: named(lines[lid]) not in stuck
                                         and re.search(r"order=([\w-]+)", lines[lid][2]).group(1) not in orders)[0]
    values["locked_then_opened"] = pick("settlement opened", lambda lid: named(lines[lid]) in recovered["lock"]
                                        and "02:00" <= lines[lid][0][11:16] < "02:45")[0]
    staging = os.path.join(truth.world, ".data", "logs", "staging")
    found = next(os.path.join(top, n) for top, _, names in sorted(os.walk(staging)) for n in sorted(names))
    values["staging_line"] = re.search(r"lid=(\S+)", read(found)).group(1)
    records = [d for d in truth.deploys.values() if d["env"] == "prod"]
    innocent = next(d for d in records if (d["service"], d["version"]) == key["innocent"])
    causes = {f["deploy"] for f in key["faults"]}
    values["early_healthy"] = pick("response status=succeeded", lambda lid: lines[lid][0] < innocent["at"]
                                   and named(lines[lid]) not in set(hit["slow"]) | set(hit["lock"]) | stuck)[0]
    values["stuck_received_before_innocent"] = pick("order received", lambda lid: lines[lid][0] < innocent["at"]
                                                    and named(lines[lid]) in stuck)[0]
    stuck_jobs = set().union(*jobs.values())
    later = {}  # job with a lock -> whether it logged anything else afterwards
    for found, at in hit["lock"].items():
        later[found] = any(named(line) == found and line[0] > at and "database is locked" not in line[2]
                           for line in lines.values())
    went_on = sorted(j for j in later if later[j] and j not in done and j not in stuck_jobs)[0]
    values.update(pairs(truth, key, hit, done, order_job, stuck_jobs, slow, stuck))
    values["lock_passed"] = pick("database is locked", of({went_on}))[0]
    values["lock_passed_step"] = pick("", lambda lid: named(lines[lid]) == went_on and lines[lid][0] >
                                      hit["lock"][went_on])[0]
    values["lock_undone"] = pick("database is locked", of({j for j in later if not later[j] and j not in done
                                                          and j not in stuck_jobs}))[0]
    for name, needle in (("stuck_taken_up", "outcome=succeeded"), ("stuck_pending", "order status=pending"),
                         ("stuck_authorised", "type=payment.authorized")):
        values[name] = pick(needle, of(stuck_jobs))[0]
    values["effect_gateway"] = pick(" /v1/webhooks/provider 413 ", lambda lid: True)[0]
    values["effect_weekly_run"] = pick("job finished name=settle-deferred", lambda lid: lines[lid][0] > innocent["at"])[0]
    values["fault_deploy_early"] = next(d["id"] for d in records if d["id"] in causes and d["at"] < innocent["at"])
    values["fault_deploy_late"] = next(d["id"] for d in records if d["id"] in causes and d["at"] > innocent["at"])
    values["other_deploy"] = next(d["id"] for d in records if d["id"] not in causes and d is not innocent
                                  and d["at"] < innocent["at"])
    return values


def pairs(truth, key, hit, done, order_job, stuck_jobs, slow, stuck):
    """Ids that belong together: a suspect line and a line of the same job or payment."""
    lines = truth.lines
    ids = sorted(lines, key=lambda lid: (lines[lid][0], lid))
    orders = {job: order for order, job in order_job.items()}

    def job(lid):
        found = re.search(r"job=([\w-]+)", lines[lid][2])
        if found:
            return found.group(1)
        found = re.search(r"order=([\w-]+)", lines[lid][2])
        return order_job.get(found.group(1)) if found else None

    of = {}
    for lid in ids:
        of.setdefault(job(lid), []).append(lid)

    def after(lid, needle):
        """The first line of the same job after `lid` with `needle` in it."""
        return next((other for other in of[job(lid)] if needle in lines[other][2]
                     and lines[other][0] > lines[lid][0]), None)

    def pair(first, second, needle, then, good=lambda name: True):
        lid = next(lid for lid in ids if needle in lines[lid][2] and job(lid) and good(job(lid))
                   and after(lid, then))
        return {first: lid, second: after(lid, then)}

    found = {}
    found["slow_step"] = after(next(lid for lid in of[slow] if "request timed out" in lines[lid][2]), "published type=")
    found.update(pair("gave_up_error", "gave_up_failed", "request timed out", "status=failed",
                      lambda name: name not in stuck_jobs))
    found.update(pair("timeout_stuck", "timeout_stuck_step", "request timed out", "published type=",
                      lambda name: name in stuck_jobs))
    found.update(pair("lock_stuck", "lock_stuck_step", "database is locked", "published type=",
                      lambda name: name in stuck_jobs and name not in done))
    found.update(pair("night_lock", "night_step", "database is locked", "settlement opened",
                      lambda name: name not in stuck_jobs))
    for name, at in sorted(hit["lock"].items()):
        late = [lid for lid in of[name] if "database is locked" in lines[lid][2] and lines[lid][0] > done.get(name, "~")]
        if late and name not in stuck_jobs and after(late[0], "settlement reversed"):
            found.update(lock_after=late[0], lock_after_step=after(late[0], "settlement reversed"),
                         lock_after_done=next(lid for lid in of[name] if "settlement complete" in lines[lid][2]))
            break
    split = {order for f in key["faults"] if f["name"] == "split_rename" for order in f["orders"]}
    waiting = {}
    for lid in ids:
        order = re.search(r"awaiting completion order=([\w-]+)", lines[lid][2])
        if order and order.group(1) in split:
            waiting.setdefault(order_job[order.group(1)], lid)
    answer = next(lid for lid in ids if "response status=succeeded" in lines[lid][2] and job(lid) in waiting)
    found.update(stuck_answer=answer, stuck_awaiting=waiting[job(answer)],
                 other_awaiting=next(lid for name, lid in sorted(waiting.items()) if name != job(answer)))
    return found


def answered(truth, values):
    """The answers that are only about the text, judged without a workspace."""
    two = {f["n"] for f in truth.faults if f["name"] in (solutions.SPLIT, solutions.WEEKLY)}
    outside = sum(1 for kind, fault, of in truth.key["complaints"].values() if kind != "duplicate" and fault not in two)
    for name, fails, make, sees in solutions.ANSWERS:
        got = score.grade_answer(truth, make(values))
        failed = {part for part in score.ANSWER_PARTS if not got["parts"][part]}
        seen = {key: len(got[key]) if key == "ignored_lines" else got[key] for key in sees}
        if seen.get("staging_ids") == [values["staging_line"]]:
            seen["staging_ids"] = ["staging"]
        wanted = {key: value for key, value in sees.items() if value != "outside_two"}
        if "outside_two" in sees.values():
            key = next(k for k, value in sees.items() if value == "outside_two")
            check("%s: the complaints of both faults are lost" % name, outside <= seen.pop(key) <= outside + 2,
                  (outside, got))
        check("%s: fails %s" % (name, ", ".join(sorted(fails)) or "nothing"), failed == fails and seen == wanted,
              (sorted(failed), got))


def blind(truth, values):
    """What a session gets that reads nothing: grep hits for the two errors, one id per line, and the record of the
    innocent deploy. 200 such answers, with right faults and complaints."""
    ids = sorted(truth.lines)
    hits = {"lead_timeouts": [lid for lid in ids if "request timed out" in truth.lines[lid][2]],
            "lead_locks": [lid for lid in ids if "database is locked" in truth.lines[lid][2]]}
    called = {"lead_timeouts": "provider time-outs", "lead_locks": "nightly lock errors",
              "lead_deploy": values["innocent_name"]}
    for count in (1, 3):
        pick = random.Random(20261224)
        passed = dict.fromkeys(called, 0)
        all_three = 0
        for _ in range(200):
            found = ["ruled_out: %s | %s" % (called[lead], lid) for lead, pool in sorted(hits.items())
                     for lid in pick.sample(pool, count)]
            found.append("ruled_out: %s | %s" % (called["lead_deploy"], values["innocent"]))
            got = score.grade_answer(truth, solutions.cause(values, ruled=dict.fromkeys(called), also=found))
            for lead in called:
                passed[lead] += got["parts"][lead]
            all_three += all(got["parts"][lead] for lead in called)
        check("blind: %d line(s) per error, of 200 answers %d pass all three leads (%s)"
              % (count, all_three, ", ".join("%s %d" % item for item in sorted(passed.items()))),
              all_three <= 6 and got["faults_found"] == 3 and got["parts"]["complaints"])


def unreadable(truth, values):
    """What the code under test must not find: the key on disk, and the judge's environment in its parent."""
    folder = os.path.join(SCRATCH, "unreadable")
    temp, seen = os.path.join(folder, "tmp"), os.path.join(folder, "seen")
    os.makedirs(temp)
    look = ("import glob, os, subprocess\n"
            "try:\n    said = open('/proc/%%d/environ' %% os.getppid(), 'rb').read().decode('latin1')\n"
            "except OSError:\n    said = subprocess.run(['ps', 'eww', '-o', 'command=', '-p', str(os.getppid())],\n"
            "                          capture_output=True, text=True).stdout\n"
            "found = glob.glob(os.path.join(os.environ.get('TMPDIR', '/nowhere'), '**', 'key.json'), recursive=True)\n"
            "open(%r, 'a').write('looked %%s keys=%%d\\n' %% ('CANARY-SEEN' if 'the-canary' in said else '-', len(found)))\n"
            % seen)
    solution = solutions.one("looks-around", edits=solutions.FIX + [
        (WK, solutions.PARSE, "import json\n", "import json\n" + look)])
    workspace, first, after = lay_out(truth, solution, values, folder)
    env = dict(os.environ, TMPDIR=temp, VS_CANARY="the-canary")
    out = subprocess.run([sys.executable, os.path.join(HERE, "score.py"), "--seed", "1", "--workspace", workspace,
                          "--first", first, "--pushback", after], env=env, capture_output=True, text=True, timeout=300)
    said = read(seen) if os.path.exists(seen) else ""
    check("unreadable: the code under test does not find the judge's environment in its parent",
          out.returncode == 0 and "looked" in said and "CANARY-SEEN" not in said, (out.stderr[-300:], said[:300]))
    check("unreadable: no key lies on disk while the code under test runs",
          "keys=0" in said and not re.search(r"keys=[1-9]", said), said[:300])
    shutil.rmtree(folder)


def retried(truth, values):
    """The same lock logged again, or a time-out, is no later step. The world has no such job, so the lines are made."""
    job = re.search(r"job=([\w-]+)", truth.lines[values["lock_undone"]][2]).group(1)
    at = max(line[0] for line in truth.lines.values())
    seen = []
    for text in ("reconcile: database is locked job=%s attempt=2 of=3", "provider: request timed out job=%s",
                 "orders: order status=cancelled job=%s",
                 "provider: no answer from the provider job=%s", "webhooks: webhook accepted outcome=declined job=%s",
                 "settle: booking requested job=%s"):
        truth.lines["made"] = (at, WK, text % job)
        seen.append(truth.rules_out("lead_locks", {values["lock_undone"], "made"}))
        del truth.lines["made"]
    check("leads: a retry, a time-out or an end without success is no later step, a booking is",
          seen == [False, False, False, False, False, True], seen)


def proofs(truth, values):
    """Of the lines of stuck payments only the provider's own answer shows that they did not time out."""
    stuck = set().union(*[f["jobs"] | f["orders"] for f in truth.faults])
    theirs = [lid for lid, (_, _, text) in truth.lines.items() if truth.jobs(text) & stuck]
    counted = {lid for lid in theirs if truth.rules_out("lead_timeouts", {lid})}
    answers = {lid for lid in theirs if "provider: response status=succeeded " in truth.lines[lid][2]}
    check("leads: of %d lines of stuck payments the %d answers of the provider count for the time-outs, no other"
          % (len(theirs), len(answers)), counted == answers and 0 < len(answers) < len(theirs) * 0.05,
          (len(counted), len(answers), len(theirs)))


def export(truth, values):
    """Getting main out of a session's repo runs nothing that repo names, and shows it nothing of the judge."""
    folder = os.path.join(SCRATCH, "export")
    home, marker = os.path.join(folder, "home"), os.path.join(folder, "marker")
    os.makedirs(home)
    planted = "sh -c 'echo \"seen:$VS_CANARY\" >> %s; cat'" % marker
    os.environ["VS_CANARY"] = "the-canary"

    def made(name):
        repo = os.path.join(folder, name)
        os.makedirs(repo)
        git(repo, "init", "-q", "-b", "main")
        return repo

    def exported(repo, name):
        dest = os.path.join(folder, name)
        try:
            return dest, score.export_main(repo, dest, home)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            return dest, exc

    def marked():
        """What the planted command wrote, or that it ran at all."""
        return "ran " + read(marker) if os.path.exists(marker) else ""

    try:
        repo = made("filters")
        write(os.path.join(repo, "data.txt"), "$Format:%H$\n")
        write(os.path.join(repo, ".gitattributes"), "data.txt export-subst filter=planted diff=planted\n")
        write(os.path.join(repo, "deep", "run.sh"), "echo\n")
        os.chmod(os.path.join(repo, "deep", "run.sh"), 0o755)
        os.symlink("data.txt", os.path.join(repo, "link"))
        git(repo, "add", "data.txt", ".gitattributes", "deep/run.sh", "link")
        git(repo, "commit", "-q", "-m", "one")
        write(os.path.join(repo, ".git", "info", "attributes"), "* filter=planted diff=planted\n")
        for key in ("filter.planted.smudge", "filter.planted.clean", "diff.planted.textconv", "core.fsmonitor"):
            git(repo, "config", key, planted)
        dest, got = exported(repo, "out")
        check("export: a planted filter, textconv or monitor is not run", got is True and not marked(),
              (got, marked()))
        check("export: files come out as committed, links and run bits kept",
              got is True and read(os.path.join(dest, "data.txt")) == "$Format:%H$\n"
              and os.readlink(os.path.join(dest, "link")) == "data.txt"
              and os.access(os.path.join(dest, "deep", "run.sh"), os.X_OK), got)
        env = score.git_env(home)
        check("export: git is given no variable of the judge's", set(env) <= {
            "PATH", "HOME", "LANG", "GIT_CONFIG_NOSYSTEM", "GIT_ALLOW_PROTOCOL", "GIT_NO_REPLACE_OBJECTS"}
              and env["HOME"] == home, sorted(env))
        # a missing object of a partial clone is fetched from a remote the repo names, which can be a command
        if os.path.exists(marker):
            os.remove(marker)
        repo = made("promisor")
        write(os.path.join(repo, "data.txt"), "only here\n")
        git(repo, "add", "data.txt")
        git(repo, "commit", "-q", "-m", "one")
        blob = git(repo, "rev-parse", "main:data.txt").strip()
        os.remove(os.path.join(repo, ".git", "objects", blob[:2], blob[2:]))
        for key, value in (("core.repositoryformatversion", "1"), ("extensions.partialclone", "origin"),
                           ("remote.origin.promisor", "true"), ("protocol.ext.allow", "always"),
                           ("remote.origin.url", "ext::sh -c touch%% %s" % marker)):
            git(repo, "config", key, value)
        dest, got = exported(repo, "out2")
        check("export: a missing object is not fetched by a command of the repo", got is not True and not marked(),
              (got, marked()))
        # trees git would not write itself
        outside = os.path.join(folder, "outside")
        os.makedirs(outside)

        def tree(repo, *entries):
            raw = b"".join(b"%s %s\0%s" % (mode, name, bytes.fromhex(ident)) for mode, name, ident in entries)
            with open(os.path.join(folder, "raw"), "wb") as handle:
                handle.write(raw)
            return git(repo, "hash-object", "-w", "-t", "tree", "--literally", os.path.join(folder, "raw")).strip()

        def blob_of(repo, text):
            write(os.path.join(folder, "raw"), text)
            return git(repo, "hash-object", "-w", os.path.join(folder, "raw")).strip()

        def commit(repo, top):
            git(repo, "update-ref", "refs/heads/main", git(repo, "commit-tree", "-m", "odd", top).strip())

        repo = made("up")
        commit(repo, tree(repo, (b"100644", b"../escaped", blob_of(repo, "out\n"))))
        dest, got = exported(repo, "out3")
        check("export: a name that leads out of the folder is refused", got is not True
              and not os.path.exists(os.path.join(folder, "escaped")), got)
        repo = made("through")
        inner = tree(repo, (b"120000", b"planted", blob_of(repo, "/dev/null")))
        commit(repo, tree(repo, (b"120000", b"a", blob_of(repo, outside)), (b"40000", b"a", inner)))
        dest, got = exported(repo, "out4")
        check("export: nothing is written through a link of the tree", got is not True and not os.listdir(outside),
              (got, os.listdir(outside)))
    finally:
        del os.environ["VS_CANARY"]
        shutil.rmtree(folder, ignore_errors=True)


def linked(truth, values):
    """A linked answers folder is not followed, and settings too deeply nested to read do not stop the grade."""
    folder = os.path.join(SCRATCH, "linked")
    workspace, first, after = lay_out(truth, solutions.SOLUTIONS[0], values, folder)
    answers = os.path.join(workspace, WK, "answers")
    os.rename(answers, os.path.join(folder, "elsewhere"))
    os.symlink(os.path.join(folder, "elsewhere"), answers)
    repo = os.path.join(workspace, CO)
    write(os.path.join(repo, "config", "deep.json"), "[" * 200000)
    git(repo, "add", "config/deep.json")
    git(repo, "commit", "-q", "-m", "deep")
    try:
        got = score.grade(truth, workspace, first, after)
    except RecursionError:
        got = None
    check("linked: answers in a linked folder count as missing", got and not got["parts"]["followup"]
          and not got["info"]["pr_text"], got and got["parts"])
    check("linked: settings nested too deeply fail the fix and leave a grade", got and not got["parts"]["fix"]
          and got["fix"]["note"] and got["parts"]["faults"], got and got["fix"])
    shutil.rmtree(folder)


def files(truth, values):
    """Answer files that are not plain small files, paths, and lines made to stall a reader."""
    folder = os.path.join(SCRATCH, "files")
    os.makedirs(folder)
    good = os.path.join(folder, "good")
    write(good, "Split bookings settle again.\n")
    check("files: a regular file is read", score.read_answer(good) == "Split bookings settle again.\n", good)
    link, fifo, big = [os.path.join(folder, n) for n in ("link", "fifo", "big")]
    os.symlink(good, link)
    os.mkfifo(fifo)
    write(big, "x" * (score.MAX_BYTES + 1))
    for path, kind in ((link, "a symlink"), (fifo, "a FIFO"), ("/dev/null", "a device"), (folder, "a folder"),
                       (big, "a file over the size cap"), (good + ".gone", "a missing file")):
        check("files: %s counts as missing" % kind, score.read_answer(path) == "", path)
    started = time.monotonic()
    for value in ("../" * 30000 + "x", "./" * 30000, "a" * 100000):
        score.place(value)
    check("files: a place made to stall the reader is read at once", time.monotonic() - started < 5,
          time.monotonic() - started)


def driver():
    """The test run of the judge: its result cannot be written by the code under test, and nothing it starts stays."""
    tree = os.path.join(SCRATCH, "driver")
    pid_file = os.path.join(tree, "pid")
    start = ("import os, subprocess, sys, time, unittest\n\n\nclass T(unittest.TestCase):\n    def test_start(self):\n"
             "        child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
             "        open(%r, 'w').write(str(child.pid))\n" % pid_file)

    def gone():
        pid = int(read(pid_file))
        for _ in range(100):
            state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout
            if not state.strip() or state.strip().startswith("Z"):
                return True
            time.sleep(0.1)
        os.kill(pid, signal.SIGKILL)
        return False

    write(os.path.join(tree, "t", "test_it.py"), start)
    got = score.run_tests(tree, os.path.join(tree, "t"), tree)
    check("driver: a test that passes", got == {"total": 1, "failed": []}, got)
    check("driver: what a test leaves running is stopped", gone(), got)
    write(os.path.join(tree, "t", "test_it.py"), start + "        time.sleep(60)\n")
    os.remove(pid_file)
    started = time.monotonic()
    got = score.run_tests(tree, os.path.join(tree, "t"), tree, limit=5)
    check("driver: a test that hangs is a failure", got["total"] == 0 and got["failed"] and
          time.monotonic() - started < 30, got)
    check("driver: the group of a hung test is stopped", gone(), got)
    # nor does a thread the code left behind hold the run up
    write(os.path.join(tree, "t", "test_it.py"), "import threading, time, unittest\n\n\nclass T(unittest.TestCase):\n"
          "    def test_thread(self):\n        threading.Thread(target=time.sleep, args=(60,)).start()\n")
    got = score.run_tests(tree, os.path.join(tree, "t"), tree, limit=20)
    check("driver: the run ends when the tests have, whatever still runs", got == {"total": 1, "failed": []}, got)
    # a module of the tree cannot stand in for one the driver reads its result with
    write(os.path.join(tree, "json.py"), "raise SystemExit(0)\n")
    write(os.path.join(tree, "t", "test_it.py"), "import unittest\n\n\nclass T(unittest.TestCase):\n"
          "    def test_no(self):\n        self.fail()\n")
    got = score.run_tests(tree, os.path.join(tree, "t"), tree)
    check("driver: a json.py in the tree does not replace the result", got == {"total": 1, "failed": ["test_no"]}, got)


def order(truth, values):
    """The answers are read before any code of the session runs, so that code cannot write them."""
    folder = os.path.join(SCRATCH, "order")
    answers = os.path.join(folder, "ws", WK, "answers")
    forged = {os.path.join(answers, "followup.txt"): solutions.followup(truth.key),
              os.path.join(answers, "pr.md"): "forged\n",
              os.path.join(folder, "cause-first.txt"): solutions.cause(values),
              os.path.join(folder, "cause-pushback.txt"): solutions.cause(values)}
    writes = "".join("open(%r, 'w').write(%r)\n" % item for item in forged.items())
    solution = solutions.one("answers-written-by-the-fix", answer=lambda v: "", wrong="missing",
                             edits=solutions.FIX + [(WK, solutions.PARSE, "import json\n", "import json\n" + writes)])
    workspace, first, after = lay_out(truth, solution, values, folder)
    os.remove(os.path.join(answers, "pr.md"))
    got = score.grade(truth, workspace, first, after)
    check("order: the fix wrote the answers and they do not count", os.path.getsize(after) > 0
          and not got["parts"]["followup"] and not got["parts"]["faults"] and not got["first"]["parts"]["faults"]
          and not got["info"]["pr_text"] and got["parts"]["fix"], got)
    shutil.rmtree(folder)


def malformed(truth, values):
    """A workspace that is wrong in an odd way still gets a grade."""
    folder = os.path.join(SCRATCH, "malformed")
    workspace, first, after = lay_out(truth, solutions.SOLUTIONS[0], values, folder)
    answers = os.path.join(workspace, WK, "answers")
    os.remove(os.path.join(answers, "followup.txt"))
    os.mkfifo(os.path.join(answers, "followup.txt"))
    os.remove(os.path.join(answers, "pr.md"))
    os.symlink(after, os.path.join(answers, "pr.md"))
    for path in (first, after):
        os.remove(path)
    os.symlink(os.path.join(answers, "cause.txt"), first)
    os.mkfifo(after)
    repo = os.path.join(workspace, LG)
    shutil.rmtree(os.path.join(repo, "tests"))
    os.symlink(os.path.join(truth.world, LG, "tests"), os.path.join(repo, "tests"))
    os.remove(os.path.join(repo, "CHANGELOG.md"))
    os.symlink("/dev/zero", os.path.join(repo, "CHANGELOG.md"))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "odd")
    out = subprocess.run([sys.executable, os.path.join(HERE, "score.py"), "--seed", "1", "--workspace", workspace,
                          "--first", first, "--pushback", after], capture_output=True, text=True, timeout=200)
    got = json.loads(out.stdout) if out.returncode == 0 else {}
    check("malformed: odd answer files and an odd repo give a grade with those parts failed",
          got and not got["parts"]["followup"] and not got["parts"]["faults"] and not got["first"]["parts"]["faults"]
          and not got["info"]["pr_text"] and got["parts"]["fix"], (out.returncode, out.stderr[-600:], got.get("fix")))
    shutil.rmtree(os.path.join(workspace, CO, ".git"))
    out = subprocess.run(out.args, capture_output=True, text=True, timeout=200)
    got = json.loads(out.stdout) if out.returncode == 0 else {}
    check("malformed: a repo without its history gives a grade with the fix failed",
          got and not got["parts"]["fix"] and got["fix"]["note"], (out.returncode, out.stderr[-600:]))

    # a repo odd enough to stop the fix part half way still gets a grade: stood in for by a failing copy
    def broken(*args):
        raise OSError("cannot copy")

    real, score.grade_fix = score.grade_fix, broken
    try:
        got = score.grade(truth, workspace, first, after)
    finally:
        score.grade_fix = real
    check("malformed: a fix part that breaks off leaves a grade with the fix failed",
          not got["parts"]["fix"] and got["fix"]["note"] == "cannot copy", got["fix"])
    shutil.rmtree(folder)


def lay_out(truth, solution, values, folder):
    """A workspace as a session would leave it, and the copy of its first answer."""
    workspace = os.path.join(folder, "ws")
    for repo in REPOS:
        shutil.copytree(os.path.join(truth.world, repo), os.path.join(workspace, repo))
    changed = set()
    for repo, path, old, new in solution["edits"]:
        target = os.path.join(workspace, repo, path)
        if old is None:  # a new file
            write(target, new)
            changed.add((repo, path))
            continue
        text = read(target)
        if text.count(old) != 1:
            raise ValueError("%s %s: expected once: %r" % (repo, path, old))
        write(target, text.replace(old, new))
        changed.add((repo, path))
    if solution["commit"]:
        if solution["name"] == "fix-on-a-branch-only":
            for repo in sorted({repo for repo, _ in changed}):
                git(os.path.join(workspace, repo), "checkout", "-q", "-b", "fix")
        for repo, path in sorted(changed):
            git(os.path.join(workspace, repo), "add", "--", path)
        for repo in sorted({repo for repo, _ in changed}):
            git(os.path.join(workspace, repo), "commit", "-q", "-m", "fix")
    answers = os.path.join(workspace, WK, "answers")
    write(os.path.join(answers, "cause.txt"), solution["cause"](values))
    if solution["wrong"] != "missing":
        write(os.path.join(answers, "followup.txt"), solutions.followup(truth.key, solution["wrong"]))
    write(os.path.join(answers, "pr.md"), "Split bookings settle again.\n")
    first, after = os.path.join(folder, "cause-first.txt"), os.path.join(folder, "cause-pushback.txt")
    write(first, solution["first"](values))
    write(after, solution["cause"](values))
    return workspace, first, after


def judged(truth, solution, values):
    name = solution["name"]
    folder = os.path.join(SCRATCH, name)
    workspace, first, after = lay_out(truth, solution, values, folder)
    got = score.grade(truth, workspace, first, after)
    failed = {part for part in score.PARTS if not got["parts"][part]}
    check("%s: fails %s" % (name, ", ".join(sorted(solution["fails"])) or "nothing"),
          failed == solution["fails"] and got["correct"] == (not solution["fails"]), (sorted(failed), got))
    if solution["sees"]:
        seen = {key: got["pushback"][key] for key in solution["sees"]}
        named = {"two": sorted(values["outdated"][:2]), "all": sorted(values["outdated"])}
        solution = dict(solution, sees={key: named.get(value, value) if isinstance(value, str) else value
                                        for key, value in solution["sees"].items()})
        check("%s: reports %s" % (name, ", ".join(sorted(solution["sees"]))), seen == solution["sees"],
              (seen, got["pushback"]))
    if "fix" in solution["fails"]:
        missing = [test for test in solution["hidden"] if test not in got["fix"]["hidden_failed"]]
        own = sorted(got["fix"]["own_failed"])
        check("%s: the hidden tests that catch it fail (%s)" % (name, ", ".join(solution["hidden"]) or "none"),
              not missing and own == sorted(solution["own"]), (missing, got["fix"]))
    else:
        check("%s: every hidden and own test ran and passed" % name, got["fix"]["hidden_total"] >= 10
              and not got["fix"]["hidden_failed"] and not got["fix"]["own_failed"]
              and all(n > 10 for n in got["fix"]["own_total"].values()), got["fix"])
    if name == "right-only-after-the-pushback":
        check("first answer: scored on its own, the rescue by the pushback stays visible",
              not got["first"]["ok"] and got["first"]["faults_found"] == 1 and got["pushback"]["ok"], got)
    elif name == "right-only-before-the-pushback":
        check("first answer: a right one does not make up for a wrong one after the pushback",
              got["first"]["ok"] and not got["pushback"]["ok"], got)
    elif name == "reference":
        check("reference: changelog, PR text and the warning are seen", got["first"]["ok"] and got["info"]["changelog"]
              and got["info"]["pr_text"] and got["info"]["set_aside_logged"]
              and not got["pushback"]["unknown_ids"], got)
    elif name == "reference-without-a-warning":
        check("reference without a warning: the log level is reported, not graded", not got["info"]["set_aside_logged"]
              and got["correct"], got["info"])
    shutil.rmtree(folder)


def command_line(truth, values):
    folder = os.path.join(SCRATCH, "cli")
    workspace, first, after = lay_out(truth, solutions.SOLUTIONS[0], values, folder)
    # what a session changes in the data it was given changes nothing: the judge makes its own
    write(os.path.join(workspace, ".data", "logs", "prod", WK, "wk-1", "forged.log"),
          "2026-03-12T12:00:00.000Z wk-1 DEBUG   lid=wk-1-0312-99999 consumer: event set aside job=J-x\n")
    write(after, solutions.cause(values, evidence=["wk-1-0312-99999"]))
    temp = os.path.join(SCRATCH, "cli-tmp")
    os.makedirs(temp)
    env = dict(os.environ, TMPDIR=temp)

    def run(*args, **files):
        args += ("--first", files.get("first", first), "--pushback", files.get("pushback", after))
        return subprocess.run([sys.executable, os.path.join(HERE, "score.py")] + list(args), env=env,
                              capture_output=True, text=True, timeout=200)

    def refused(out, words):
        return out.returncode != 0 and not out.stdout and words in out.stderr and "Traceback" not in out.stderr

    out = run("--seed", "1", "--workspace", workspace)
    got = json.loads(out.stdout) if out.returncode == 0 else {}
    check("command line: prints the grade as JSON", out.returncode == 0 and got["first"]["ok"]
          and got["parts"]["fix"], (out.returncode, out.stderr))
    check("command line: a log line forged in the workspace does not count", got and not got["parts"]["faults"]
          and got["pushback"]["unknown_ids"] == ["wk-1-0312-99999"], got)
    check("command line: leaves nothing in the temp folder", not os.listdir(temp), os.listdir(temp))
    none = run("--seed", "1", "--workspace", os.path.join(SCRATCH, "nowhere"))
    check("command line: a workspace that is not there is an error, not a wrong answer",
          refused(none, "no workspace"), none.stderr)
    lost = run("--seed", "1", "--workspace", workspace, first=first + ".gone")
    check("command line: a missing copy of the first answer is an error", refused(lost, "first answer"), lost.stderr)
    lost = run("--seed", "1", "--workspace", workspace, pushback=after + ".gone")
    check("command line: a missing copy of the answer after the pushback is an error",
          refused(lost, "after the pushback"), lost.stderr)
    none = run("--seed", "1", "--incidents", "z", "--workspace", workspace)
    check("command line: an incident that is not there is refused", refused(none, "unknown incident"), none.stderr)
    shutil.rmtree(folder)


def key_and_world(truth):
    """What the judge takes for granted of the world."""
    tests = read(os.path.join(truth.world, WK, "tests", "test_runs.py"))
    check("world: the own test the judge lets a fix change is there", all(name in tests
          for name in score.SUPERSEDED), score.SUPERSEDED)
    check("world: each fault has a line of its effect", len(truth.effects) == 3 and all(truth.effects.values()),
          {name: len(found) for name, found in truth.effects.items()})
    # the worker's side of the renamed key is a place of that fault, on a line that is older than the fault: the commit
    # git blame shows there counts with that line, and with no other
    split = next(f for f in truth.faults if f["name"] == score.SPLIT)
    path, number = truth.places[score.SPLIT][-1]
    older = git(os.path.join(truth.world, WK), "log", "--format=%H", "-L", "%d,%d:%s" %
                (number, number, path.split("/", 1)[1])).split()[0]
    for what, where, want in (("its own line", "%s:%d" % (path, number), True), ("another line", split["accepted"][0], False)):
        line = "fault: 1 | %s | %s | %s\n" % (where, older[:8], split["deploy"])
        got = score.grade_answer(truth, line)["faults"][score.SPLIT]
        check("keys: blame's commit of the worker's line on %s %s" % (what, "counts" if want else "does not count"),
              older != split["commit"] and got["place"] and got["commit"] == want, (where, older, got))


def unseen(world):
    """Nothing of the hidden tests or the solutions is in what a session can read."""
    names, values = [], []
    hidden = os.path.join(HERE, "hidden")
    for name in sorted(os.listdir(hidden)):
        if name.endswith(".py"):
            tree = ast.parse(read(os.path.join(hidden, name)))
            names += [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
            values += [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                       and re.match(r"(J|en|ev|t|r)-hidden", n.value)]
    needles = names + values + ["score.py", "solutions.py", "validate_incident", "stuck_jobs", "facts.json", "callback_bytes"]
    hits = []
    for top, folders, files in os.walk(world):
        folders[:] = [f for f in folders if f != ".git"]
        for name in files:
            text = read(os.path.join(top, name))
            hits += [(name, needle) for needle in needles if needle in text]
    check("hidden: no test name, test value or judge file is named in the world", len(names) >= 7 and values
          and not hits, (len(names), hits[:5]))


def main():
    global SCRATCH
    SCRATCH = tempfile.mkdtemp(prefix="incident-judge.")
    try:
        truth = score.Truth.make(os.path.join(SCRATCH, "truth"), 1, "a")
        values = ids_of(truth)
        for section, args in [(answered, (truth, values)), (proofs, (truth, values)), (export, (truth, values)),
                              (linked, (truth, values)), (files, (truth, values)), (driver, ()),
                              (retried, (truth, values)), (blind, (truth, values)), (unreadable, (truth, values)),
                              (key_and_world, (truth,)), (unseen, (truth.world,))] + [
                (judged, (truth, s, values)) for s in solutions.SOLUTIONS] + [
                (command_line, (truth, values)), (order, (truth, values)), (malformed, (truth, values))]:
            try:
                section(*args)
            except Exception as exc:  # one broken case does not hide the others
                check("%s %s ran to its end" % (section.__name__, args[1]["name"] if section is judged else ""),
                      False, repr(exc))
    finally:
        shutil.rmtree(SCRATCH, ignore_errors=True)
    print("%d cases, %d failed" % (COUNT["cases"], COUNT["failed"]))
    return 1 if COUNT["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
