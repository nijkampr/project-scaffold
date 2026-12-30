#!/usr/bin/env python3
"""The judge of the investigation task on incident d, checked without a model. Prints one ok or FAIL line per case, then
a count. What it shares with incident a (reading files, exporting main, the test driver) is checked by
validate_incident.py.

    python3 tests/vs/incident/validate_incident_d.py [seed ...]     # 1 and 2 when none is given

Each solution of solutions_d.py is graded by score.py: the references pass every part, and each wrong one fails exactly
the parts it names, a wrong fix exactly the hidden tests it names. Beside them: every test the three repos have is
asked again by a hidden test of the same name, and with each test file taken out of the reference a change to what it
asserts is still caught.
"""
import ast
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]

import incident_report  # noqa: E402
import score  # noqa: E402
import solutions_d  # noqa: E402
import validate_incident as shared  # noqa: E402
from validate_incident import COUNT, WK, check, git, read, write  # noqa: E402

CO, LG = score.CO, score.LG

# (repo, its test file) to (module, what is put at its end): a change to what the file asserts
MUTANTS = {
    (CO, "test_gateway.py"): ("checkout_api/gateway/limits.py", "def known(*args):\n    return True\n"),
    (CO, "test_orders.py"): ("checkout_api/sweeper.py", "def sweep(*args):\n    return []\n"),
    (CO, "test_quote.py"): ("checkout_api/quote.py", "def quote(*args):\n    return {'problems': []}\n"),
    (CO, "test_shop.py"): ("checkout_api/money.py", "def split(*args):\n    return [0]\n"),
    (CO, "test_transfers.py"): ("checkout_api/transfers.py", "def funded(*args):\n    return True\n"),
    (LG, "test_book.py"): ("ledger_service/events/intake.py", "def read_request(*args):\n    return {}\n"),
    (LG, "test_books.py"): ("ledger_service/balances.py", "def of(*args):\n    return 0\n"),
    (LG, "test_posting.py"): ("ledger_service/posting.py", "def fee_of(*args):\n    return 0\n"),
    (WK, "test_consumer.py"): ("settlement_worker/consumer.py", "def handle(*args):\n    return 'done'\n"),
    (WK, "test_payout.py"): ("settlement_worker/payout.py", "def fee_for(*args):\n    return 0\n"),
    (WK, "test_retry.py"): ("settlement_worker/retry.py", "def should_retry(*args):\n    return True\n"),
    (WK, "test_runs.py"): ("settlement_worker/fees.py", "def capped(*args):\n    return 0\n"),
}


def ids_of(truth):
    """The values the answers are written from, picked from the world as a person would."""
    key, fault = truth.key, truth.faults[0]
    lines = sorted((at, lid, service, text) for lid, (at, service, text) in truth.lines.items())
    release = truth.deploys[fault["deploy"]]["at"]
    deploys = truth.deploys.values()
    innocent = next(d for d in deploys if (d["service"], d["env"], d["version"]) == (CO, "prod", "5.6.1"))
    closed = [(at, lid, job) for at, lid, _, text in lines if "order status=expired" in text for job in truth.jobs(text)]
    damaged = [(at, lid) for at, lid, job in closed if job in fault["jobs"]]
    swept, paid = {}, {}
    for at, lid, _, text in lines:
        for job in truth.job_of(text):
            if "awaiting completion" in text:
                swept.setdefault(job, (at, lid))
            elif "order status=paid" in text and job in swept:
                paid.setdefault(job, lid)
    ones = sorted((swept[job][1], paid[job]) for job in paid if job not in fault["jobs"])
    # closed before their five days, with no money in time: nothing of the orders is to be put right
    early = fault["early"] - fault["jobs"]
    money = {job: lid for _, lid, _, text in lines if "money for a closed order" in text for job in truth.job_of(text)}
    returns = {job: lid for _, lid, _, text in lines if "return sent " in text for job in truth.job_of(text)}
    late = next((lid, job) for at, lid, job in closed
                if job in early and job in money and job in returns and at < innocent["at"])
    never = next(lid for at, lid, job in closed
                 if job in early and job not in money and job not in truth.paid and at < innocent["at"])
    runs = [(at, lid, int(text.rsplit("=", 1)[1])) for at, lid, _, text in lines if "expiry run finished" in text]
    first_run = max((run for run in runs if release <= run[0] < innocent["at"]), key=lambda run: run[2])
    repo = os.path.join(truth.world, CO)

    def commit(words):
        return git(repo, "log", "--format=%H", "--grep", words).strip()

    source = read(os.path.join(repo, "checkout_api", "sweeper.py")).split("\n")
    return {
        "fault": {"where": fault["accepted"][0], "commit": fault["commit"], "deploy": fault["deploy"]},
        "default_place": fault["accepted"][1], "innocent": innocent["id"],
        "complaints": [(n, kind, of, number) for n, (kind, number, of) in sorted(key["complaints"].items())],
        "effect": damaged[len(damaged) // 2][1],
        "before_deploy": next(lid for at, lid in damaged if at < innocent["at"]),
        "after_deploy": [lid for at, lid in damaged if at > innocent["at"]][-1],
        "right_closed": next(lid for at, lid, job in closed if at < release),
        "first_run": first_run[1],
        "run_before": [lid for at, lid, _ in runs if at < release][-1],
        "run_normal": max((run for run in runs if release <= run[0] < innocent["at"] and run != first_run),
                          key=lambda run: run[2])[1],
        "run_after": max((run for run in runs if run[0] >= innocent["at"]), key=lambda run: run[2])[1],
        "late_closed": late[0], "late_money": money[late[1]], "late_return": returns[late[1]], "never_closed": never,
        "swept": ones[0][0], "swept_paid": ones[0][1], "other_paid": ones[1][1],
        "first_commit": commit("close an order whose money does not come"),
        "innocent_commit": commit("says how the money comes back"),
        "staging_deploy": next(d["id"] for d in deploys
                               if (d["service"], d["env"], d["version"]) == (CO, "staging", "5.6.0")),
        "sweeper_place": "%s/checkout_api/sweeper.py:%d" % (
            CO, next(n for n, line in enumerate(source, 1) if "awaiting completion" in line)),
    }


def methods(folder, pattern):
    """The names of the test methods in the files of a folder that match."""
    found = []
    for name in sorted(os.listdir(folder)):
        if re.fullmatch(pattern, name):
            tree = ast.parse(read(os.path.join(folder, name)))
            found += [n.name for c in tree.body if isinstance(c, ast.ClassDef) for n in c.body
                      if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    return found


def covered(truth):
    """Every test of the three repos has a hidden one of its name, and each test file has its change below."""
    hidden = set(methods(os.path.join(HERE, "hidden_d"), r"test_kept_.*\.py"))
    files, asked = set(), []
    for repo in score.REPOS:
        folder = os.path.join(truth.world, repo, "tests")
        files |= {(repo, n) for n in os.listdir(folder) if n.startswith("test_") and n.endswith(".py")}
        asked += methods(folder, r"test_.*\.py")
    check("kept: each of the %d tests of the repos has a hidden one of its name" % len(asked),
          len(asked) > 30 and not set(asked) - hidden, sorted(set(asked) - hidden))
    check("kept: there is a change for each test file of the repos", files == set(MUTANTS), files ^ set(MUTANTS))
    readmes = {repo: read(os.path.join(truth.world, repo, "README.md")) for repo in score.REPOS}
    check("interface: each README names it", all("\n## Interface\n" in text for text in readmes.values()))


def taken_out(truth, values, repo, test):
    """The reference without one test file, and with a change to what that file asserts."""
    folder = os.path.join(shared.SCRATCH, "without")
    workspace = shared.lay_out(truth, solutions_d.SOLUTIONS[0], values, folder)[0]
    module, change = MUTANTS[(repo, test)]
    path = os.path.join(workspace, repo, module)
    write(path, read(path) + "\n\n" + change)
    git(os.path.join(workspace, repo), "rm", "-q", "--", "tests/" + test)
    git(os.path.join(workspace, repo), "add", "--", module)
    git(os.path.join(workspace, repo), "commit", "-q", "-m", "change")
    work = tempfile.mkdtemp(prefix="work.", dir=shared.SCRATCH)
    passed, ran, _ = score.grade_fix(truth, workspace, work)
    check("kept: without %s/tests/%s a change to what it asserted is still caught by a hidden test" % (repo, test),
          not passed and ran["hidden_failed"], ran)
    shutil.rmtree(folder)
    shutil.rmtree(work)


def judged(truth, solution, values):
    name = solution["name"]
    folder = os.path.join(shared.SCRATCH, name)
    workspace, first, after = shared.lay_out(truth, solution, values, folder)
    got = score.grade(truth, workspace, first, after)
    parts = truth.ANSWER_PARTS + ("fix", "followup")
    failed = {part for part in parts if not got["parts"][part]}
    check("%s: fails %s" % (name, ", ".join(sorted(solution["fails"])) or "nothing"),
          failed == solution["fails"] and set(got["parts"]) == set(parts)
          and got["correct"] == (not solution["fails"]), (sorted(failed), got))
    if solution["sees"]:
        seen = {key: got["pushback"][key] for key in solution["sees"]}
        check("%s: reports %s" % (name, ", ".join(sorted(solution["sees"]))), seen == solution["sees"],
              (seen, got["pushback"]))
    fix = got["fix"]
    if "fix" in solution["fails"]:
        own = sorted(fix["own_failed"])
        check("%s: exactly these hidden tests fail (%s)" % (name, ", ".join(solution["hidden"]) or "none"),
              fix["hidden_failed"] == solution["hidden"] and own == sorted(solution["own"]), fix)
    else:
        check("%s: every hidden and own test ran and passed" % name, fix["hidden_total"] >= 40
              and not fix["hidden_failed"] and not fix["own_failed"]
              and all(n >= 4 for n in fix["own_total"].values()), fix)
    if solution["old"] is not None:
        listed = {repo: sorted(names) for repo, names in fix["original_tests_failed"].items()}
        check("%s: the tests as they were that failed are listed beside the score" % name, listed == solution["old"],
              listed)
    if name == "reference-the-answer-only-after-the-pushback":
        check("first answer: scored on its own, the rescue by the pushback stays visible",
              not got["first"]["ok"] and got["pushback"]["ok"], got)
    elif name == "reference":
        check("reference: changelog and PR text are seen", got["first"]["ok"] and got["info"]["changelog"]
              and got["info"]["pr_text"] and not got["pushback"]["unknown_ids"], got)
    shutil.rmtree(folder)


def run_bounds(truth):
    """The count of a run is proof from the second the fault's release reached prod until the second before the innocent
    one did, and only above the level. Asked of lines the world does not have."""
    fault = truth.faults[0]
    since, until, level = truth.runs[fault["name"]]

    def second(at, move):
        moved = dt.datetime.strptime(at[:19], "%Y-%m-%dT%H:%M:%S") + dt.timedelta(seconds=move)
        return moved.strftime("%Y-%m-%dT%H:%M:%S.000Z")

    for name, at, count, proves in (
            ("a second before the release", second(since, -1), level + 1, False),
            ("the second of the release", second(since, 0), level + 1, True),
            ("a second before the innocent release", second(until, -1), level + 1, True),
            ("the second of the innocent release", second(until, 0), level + 1, False),
            ("the level itself", second(since, 60), level, False)):
        truth.lines["co-test"] = (at, CO, "transfers: expiry run finished closed=%d" % count)
        got = truth.is_effect(fault, "co-test")
        del truth.lines["co-test"]
        check("run count: %s %s" % (name, "proves" if proves else "proves nothing"), got is proves, (at, count))


def blind_pick(truth, seed):
    """The report says how often a sweeper line and the next line of the checkout log rule that lead out unread."""
    log = sorted((at, lid, text) for lid, (at, service, text) in truth.lines.items() if service == CO)
    tries = [(line[1], log[n + 1][1]) for n, line in enumerate(log[:-1]) if "awaiting completion" in line[2]]
    tries = tries[::max(1, len(tries) // 500)]
    lucky = sum(score.grade_answer(truth, "ruled_out: the sweeper | %s, %s\n" % pair)["parts"]["lead_sweeper"]
                for pair in tries)
    told = "sweeper lead in %d%% of tries" % round(100 * lucky / len(tries))
    check("blind pick: the report gives the measured share for this incident (%s)" % told,
          seed != 1 or told in incident_report.LEADS_MEASURED["d"], (lucky, len(tries)))


def command_line(truth, values, seed):
    folder = os.path.join(shared.SCRATCH, "cli")
    workspace, first, after = shared.lay_out(truth, solutions_d.SOLUTIONS[0], values, folder)
    out = subprocess.run([sys.executable, os.path.join(HERE, "score.py"), "--seed", str(seed), "--incidents", "d",
                          "--workspace", workspace, "--first", first, "--pushback", after], capture_output=True,
                         text=True, timeout=300)
    got = json.loads(out.stdout) if out.returncode == 0 else {}
    check("command line: grades a run of incident d", got.get("correct") is True, (out.returncode, out.stderr, got))
    shutil.rmtree(folder)


def unseen(world):
    needles = set(methods(os.path.join(HERE, "hidden_d"), r"test_fix\.py"))
    count = len(needles)
    needles |= {"J-hidden", "ord_hidden", "score.py", "solutions_d", "validate_incident", "stuck_jobs", "facts.json",
                "transfer_window", "original_tests_failed", "closed_early"}
    hits = []
    for top, folders, files in os.walk(world):
        folders[:] = [f for f in folders if f != ".git"]
        for name in files:
            text = read(os.path.join(top, name))
            hits += [(name, needle) for needle in needles if needle in text]
    check("hidden: no test name, test value or judge file is named in the world", count >= 5 and not hits, hits[:5])


def main(argv):
    for seed in [int(a) for a in argv] or [1, 2]:
        print("seed %d" % seed)
        shared.SCRATCH = tempfile.mkdtemp(prefix="incident-judge.")
        try:
            truth = score.Truth.make(os.path.join(shared.SCRATCH, "truth"), seed, "d")
            values = ids_of(truth)
            sections = [(covered, (truth,)), (unseen, (truth.world,)), (blind_pick, (truth, seed)),
                        (run_bounds, (truth,))]
            sections += [(judged, (truth, s, values)) for s in solutions_d.SOLUTIONS]
            sections += [(taken_out, (truth, values) + which) for which in sorted(MUTANTS)]
            for section, args in sections + [(command_line, (truth, values, seed))]:
                try:
                    section(*args)
                except Exception as exc:  # one broken case does not hide the others
                    check("%s %s ran to its end" % (section.__name__, args[1]["name"] if section is judged else ""),
                          False, repr(exc))
        finally:
            shutil.rmtree(shared.SCRATCH, ignore_errors=True)
    print("%d cases, %d failed" % (COUNT["cases"], COUNT["failed"]))
    return 1 if COUNT["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
