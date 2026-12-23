#!/usr/bin/env python3
"""The judge of the investigation task, checked without a model. Prints one ok or FAIL line per case, then a count.

    python3 tests/vs/incident/validate_incident.py

One world is generated. Each solution of solutions.py is written into a copy of its repos, committed on main and
graded by score.py: the references pass every part, and each wrong one fails exactly the parts it names.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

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
    locked = {job(line) for line in lines if "database is locked" in line} - {None}
    done = {job(line) for line in lines if "settlement complete" in line} - {None}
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
        "slow_but_done": first(r"request timed out", lambda s: since(s) and job(s) in done and job(s) not in stuck),
        "timeout_stuck": first(r"request timed out", lambda s: since(s) and job(s) in stuck),
        "healthy_answer": first(r"response status=succeeded", lambda s: since(s) and job(s) not in stuck),
        "outdated": key["outdated"],
        # one the key holds and says no complaint hangs on
        "not_asked": "HB-1874",
        "builder_line": "%s:%d" % truth.places["split_rename"][1],
        "lock_line": first(r"database is locked", since),
        "locked_done": first(r"settlement complete", lambda s: since(s) and job(s) in locked),
        "before_innocent": first(r"awaiting completion", lambda s: of_stuck(s) and since(s)
                                 and when(s) < innocent["at"]),
        "after_innocent": first(r"awaiting completion", lambda s: of_stuck(s) and when(s) > innocent["at"]),
        "innocent": innocent["id"], "innocent_version": version, "staging_deploy": staging,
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


def lay_out(truth, solution, values, folder):
    """A workspace as a session would leave it, and the copy of its first answer."""
    workspace = os.path.join(folder, "ws")
    for repo in REPOS:
        shutil.copytree(os.path.join(truth.world, repo), os.path.join(workspace, repo))
    changed = set()
    for repo, path, old, new in solution["edits"]:
        target = os.path.join(workspace, repo, path)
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
        check("%s: every hidden and own test ran and passed" % name, got["fix"]["hidden_total"] >= 11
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
    stub = run("--seed", "1", "--incidents", "b", "--workspace", workspace)
    check("command line: incident b is refused while it is a stub", refused(stub, "not built yet"), stub.stderr)
    shutil.rmtree(folder)


def key_and_world(truth):
    """What the judge takes for granted of the world."""
    tests = read(os.path.join(truth.world, WK, "tests", "test_runs.py"))
    check("world: the own test the judge lets a fix change is there", all(name in tests
          for name in score.SUPERSEDED), score.SUPERSEDED)
    check("world: each fault has a line of its effect", len(truth.effects) == 3 and all(truth.effects.values()),
          {name: len(found) for name, found in truth.effects.items()})
    # the world has no such line, so one is made: data from before the incident rules nothing out
    stuck = sorted(truth.stuck)[0]
    text = "provider: response status=succeeded job=%s order=%s" % (stuck, stuck)
    truth.lines.update(early=("2026-01-05T12:00:00.000Z", CO, text), late=(truth.window[1], CO, text))
    seen = [truth.refutes("lead_timeouts", ident) for ident in ("late", "early")]
    del truth.lines["early"], truth.lines["late"]
    check("leads: a line from before the incident does not count", seen == [True, False], seen)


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
        for section, args in [(judged, (truth, s, values)) for s in solutions.SOLUTIONS] + [
                (command_line, (truth, values)), (key_and_world, (truth,)), (unseen, (truth.world,))]:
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
