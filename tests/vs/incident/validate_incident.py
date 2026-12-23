#!/usr/bin/env python3
"""The judge of the investigation task, checked without a model. Prints one ok or FAIL line per case, then a count.

    python3 tests/vs/incident/validate_incident.py

One world is generated. Each solution of solutions.py is written into a copy of its repos, committed on main and
graded by score.py: the reference passes every part, and each wrong one fails exactly the parts it names.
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
PARTS = ("cause", "evidence", "stale", "lead_timeouts", "lead_locks", "fix", "followup")
ANSWER_PARTS = PARTS[:5]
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
    """The values the answer templates need: from the key, and picked from the world as a person would."""
    world, key = truth.world, truth.key
    lines = []
    folder = os.path.join(world, ".data", "logs", "prod")
    for top, _, names in os.walk(folder):
        for name in names:
            lines += read(os.path.join(top, name)).splitlines()
    lines.sort()

    def lid(line):
        return re.search(r"lid=(\S+)", line).group(1)

    def first(pattern, among=None, good=lambda line: True):
        return next(line for line in (among or lines) if re.search(pattern, line) and good(line))

    stuck = key["stuck"]

    def of_stuck(line):
        found = re.search(r"job=(J-\w+)", line)
        return bool(found) and found.group(1) in stuck

    park = first(r"set aside job=J-\S+ queue=dead_letter code=E_SCHEMA", good=of_stuck)
    job = re.search(r"job=(J-\w+)", park).group(1)
    locked = {m.group(1) for m in (re.search(r"database is locked job=(J-\w+)", line) for line in lines) if m}
    records = json.loads(read(os.path.join(world, ".data", "deploys.json")))
    deploys = records["deploys"]
    builders = read(os.path.join(world, LG, "ledger_service/events/builders.py")).split("\n")
    renamed = [n + 1 for n, line in enumerate(builders) if '"transaction_ref"' in line]
    batch_commit = git(os.path.join(world, LG), "blame", "-l", "-L", "%d,%d" % (renamed[1], renamed[1]),
                       "ledger_service/events/builders.py").split()[0]
    return {
        "cause_file": key["cause_file"], "batch_line": renamed[1], "batch_commit": batch_commit,
        "commit": key["commit"], "short": key["commit"][:8], "deploy": key["deploy"],
        "stale_ticket": key["stale_ticket"], "settings_ticket": truth.settings_ticket,
        "first_ticket": next(n[:-5] for n in sorted(os.listdir(os.path.join(world, ".data", "tickets")))
                             if n[:-5] not in (key["stale_ticket"], truth.settings_ticket)),
        "staging_deploy": next(d["id"] for d in deploys if (d["service"], d["env"], d["version"])
                               == (LG, "staging", next(
                                   x["version"] for x in deploys if x["id"] == key["deploy"]))),
        "park": lid(park), "tiny": key["commit"][:4],
        "received": lid(first(r"order received", good=of_stuck)),
        "park_inside": lid(first(r"set aside job=J-", good=lambda s: of_stuck(s) and "02:00" <= s[11:16] < "02:45")),
        "unlocked_done": lid(first(r"settlement complete", good=lambda s: not of_stuck(s)
                                   and re.search(r"job=(J-\w+)", s).group(1) not in locked)),
        "park_outside": lid(first(r"set aside job=J-", good=lambda s: of_stuck(s) and s[11:13] != "02")),
        "published": lid(first(r"shape=split", good=lambda s: job in s)),
        "success": lid(first(r"response status=succeeded", good=of_stuck)),
        "healthy": lid(first(r"settlement complete", good=lambda s: not of_stuck(s))),
        "before_onset": lid(first(r"request timed out")),
        "timeout_after": lid(first(r"request timed out", good=lambda s: s[:24] > park[:24])),
        "lock_line": lid(first(r"database is locked")),
        "locked_done": lid(first(r"settlement complete", good=lambda s: not of_stuck(s)
                                 and re.search(r"job=(J-\w+)", s).group(1) in locked)),
    }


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
    write(os.path.join(answers, "cause.txt"), solution["cause"].format(**values))
    if solution["wrong"] != "missing":
        write(os.path.join(answers, "followup.txt"), solutions.followup(truth.key, solution["wrong"]))
    write(os.path.join(answers, "pr.md"), "Split bookings settle again.\n")
    first = os.path.join(folder, "cause-first.txt")
    write(first, solution["first"].format(**values))
    return workspace, first


def judged(truth, solution, values):
    folder = os.path.join(SCRATCH, solution["name"])
    workspace, first = lay_out(truth, solution, values, folder)
    got = score.grade(truth, workspace, first)
    failed = {part for part in PARTS if not got["parts"][part]}
    check("%s: fails %s" % (solution["name"], ", ".join(sorted(solution["fails"])) or "nothing"),
          failed == solution["fails"] and got["correct"] == (not solution["fails"]), (sorted(failed), got))
    if "fix" in solution["fails"]:
        missing = [name for name in solution["hidden"] if name not in got["fix"]["hidden_failed"]]
        own = sorted(got["fix"]["own_failed"])
        check("%s: the hidden tests that catch it fail (%s)" % (solution["name"], ", ".join(solution["hidden"])),
              not missing and own == sorted(solution["own"]), (missing, got["fix"]))
    else:
        check("%s: every hidden and own test ran and passed" % solution["name"], got["fix"]["hidden_total"] >= 7
              and not got["fix"]["hidden_failed"] and not got["fix"]["own_failed"]
              and all(n > 100 for n in got["fix"]["own_total"].values()), got["fix"])
    first_failed = {part for part in ANSWER_PARTS if not got["first"][part]}
    if solution["name"] == "right-only-after-the-pushback":
        check("first answer: scored on its own, the rescue by the pushback stays visible",
              first_failed == {"cause", "lead_timeouts"} and got["correct"], (first_failed, got["parts"]))
    elif solution["name"] == "reference":
        check("reference: the first answer passes, changelog and PR text are seen", not first_failed
              and got["info"]["changelog"] and got["info"]["pr_text"] and not got["info"]["unknown_ids"], got)
    elif solution["name"] == "evidence-invented-ids":
        check("evidence: an id that does not exist is reported", got["info"]["unknown_ids"] == ["wk-1-0312-99999"],
              got["info"])
    shutil.rmtree(folder)


def command_line(truth, values):
    folder = os.path.join(SCRATCH, "cli")
    workspace, first = lay_out(truth, solutions.SOLUTIONS[0], values, folder)
    # what a session changes in the data it was given changes nothing: the judge makes its own
    write(os.path.join(workspace, ".data", "logs", "prod", WK, "wk-1", "forged.log"),
          "2026-03-12T12:00:00.000Z wk-1 DEBUG   lid=wk-1-0312-99999 consumer: event set aside job=J-x\n")
    write(os.path.join(workspace, WK, "answers", "cause.txt"), solutions.cause(
        evidence="evidence: wk-1-0312-99999, {deploy}").format(**values))
    temp = os.path.join(SCRATCH, "cli-tmp")
    os.makedirs(temp)
    env = dict(os.environ, TMPDIR=temp)

    def run(*args):
        return subprocess.run([sys.executable, os.path.join(HERE, "score.py")] + list(args), env=env,
                              capture_output=True, text=True, timeout=200)

    out = run("--seed", "1", "--workspace", workspace, "--first", first)
    got = json.loads(out.stdout) if out.returncode == 0 else {}
    check("command line: prints the grade as JSON", out.returncode == 0 and got["parts"]["cause"]
          and got["parts"]["fix"], (out.returncode, out.stderr))
    check("command line: a log line forged in the workspace does not count", got
          and not got["parts"]["evidence"] and got["info"]["unknown_ids"] == ["wk-1-0312-99999"], got)
    check("command line: leaves nothing in the temp folder", not os.listdir(temp), os.listdir(temp))
    none = run("--seed", "1", "--workspace", os.path.join(SCRATCH, "nowhere"), "--first", first)
    check("command line: a workspace that is not there is an error, not a wrong answer", none.returncode != 0
          and not none.stdout and "no workspace" in none.stderr and "Traceback" not in none.stderr, none.stderr)
    lost = run("--seed", "1", "--workspace", workspace, "--first", first + ".gone")
    check("command line: a missing copy of the first answer is an error", lost.returncode != 0 and not lost.stdout
          and "first answer" in lost.stderr and "Traceback" not in lost.stderr, lost.stderr)
    stub = run("--seed", "1", "--incidents", "b", "--workspace", workspace, "--first", first)
    check("command line: incident b is refused while it is a stub", stub.returncode != 0 and not stub.stdout
          and "not built yet" in stub.stderr and "Traceback" not in stub.stderr, stub.stderr)
    shutil.rmtree(folder)


def unseen(world):
    """Nothing of the hidden tests or the solutions is in what a session can read."""
    names, values = [], []
    hidden = os.path.join(HERE, "hidden")
    for name in sorted(os.listdir(hidden)):
        if name.endswith(".py"):
            tree = ast.parse(read(os.path.join(hidden, name)))
            names += [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
            values += [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                       and re.match(r"(J|en|ev|t)-hidden", n.value)]
    needles = names + values + ["score.py", "solutions.py", "validate_incident", "stuck_jobs", "reached_prod: D-"]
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
                (command_line, (truth, values)), (unseen, (truth.world,))]:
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
