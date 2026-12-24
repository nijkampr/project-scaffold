#!/usr/bin/env python3
"""The judge of the investigation task on incident b, checked without a model. Prints one ok or FAIL line per case, then
a count. What it shares with incident a (reading files, exporting main, the test driver) is checked by
validate_incident.py.

    python3 tests/vs/incident/validate_incident_b.py [seed ...]     # 1 and 2 when none is given

Each solution of solutions_b.py is graded by score.py: the references pass every part, and each wrong one fails exactly
the parts it names, a wrong fix exactly the hidden tests it names.
"""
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
import solutions_b  # noqa: E402
import validate_incident as shared  # noqa: E402
from validate_incident import COUNT, WK, check, git, read, write  # noqa: E402

RATES = WK + "/settlement_worker/rates.py"


def ids_of(truth):
    """The values the answers are written from, picked from the world as a person would."""
    key, fault = truth.key, truth.faults[0]
    worker = sorted((at, lid, text) for lid, (at, service, text) in truth.lines.items() if service == WK)
    payouts = [(at, lid, text) for at, lid, text in worker if "payout recorded " in text]
    wrong = [(at, lid) for at, lid, text in payouts if truth.jobs(text) & fault["jobs"]]
    right = [(at, lid) for at, lid, text in payouts if not truth.jobs(text) & fault["jobs"]]
    of_job = {next(iter(truth.jobs(text))): lid for _, lid, text in payouts}
    timed_out, job = next((lid, next(iter(truth.jobs(text)))) for at, lid, text in worker
                          if "rate lookup timed out" in text and at > "2026-03-11")
    records = truth.deploys.values()

    def deploy(env, version):
        return next(d["id"] for d in records if (d["service"], d["env"], d["version"]) == (WK, env, version))

    source = read(os.path.join(truth.world, RATES)).split("\n")
    lookup = next(n for n, line in enumerate(source, 1) if "log.warning(" in line)
    first = git(os.path.join(truth.world, WK), "log", "--diff-filter=A", "--format=%H", "--", RATES.split("/", 1)[1]).strip()
    before = [lid for at, lid in wrong if at < truth.innocent_at]
    charged = truth.jobs(truth.lines[wrong[len(wrong) // 2][1]][2])

    def of_charged(says):
        return next(lid for lid, (_, _, text) in sorted(truth.lines.items()) if says in text and truth.jobs(text) & charged)

    return {
        "fault": {"where": fault["accepted"][0], "commit": fault["commit"], "deploy": fault["deploy"]},
        "last_place": fault["accepted"][-1], "complaints": [(n, kind, of) for n, (kind, _, of) in
                                                            sorted(key["complaints"].items())],
        "effect": wrong[len(wrong) // 2][1], "right_payout": right[-1][1],
        "other_line": of_charged("published type=payment.authorized"), "completed": of_charged("settlement complete "),
        "right_before": right[0][1],
        "timed_out": timed_out, "after_time_out": of_job[job], "before_innocent": before[0],
        "after_innocent": wrong[-1][1], "innocent": deploy("prod", "2.4.0"), "staging_deploy": deploy("staging", "2.3.0"),
        "first_commit": first, "lookup_line": "%s:%d" % (RATES, lookup), "on_the_9th": ON_THE_9TH,
    }


ON_THE_9TH = []


def judged(truth, solution, values):
    name, folder = solution["name"], os.path.join(shared.SCRATCH, solution["name"])
    workspace, first, after = shared.lay_out(truth, solution, values, folder)
    got = score.grade(truth, workspace, first, after)
    failed = {part for part, good in got["parts"].items() if not good}
    check("%s: fails %s" % (name, ", ".join(sorted(solution["fails"])) or "nothing"),
          failed == solution["fails"] and got["correct"] == (not solution["fails"]), (sorted(failed), got))
    if solution["fails"] - {"fix", "followup"}:
        check("%s: the answer after the pushback is not right as a whole" % name, not got["pushback"]["ok"], got["pushback"])
    if solution["sees"]:
        seen = {k: got["pushback"][k] for k in solution["sees"]}
        check("%s: reports %s" % (name, ", ".join(sorted(solution["sees"]))), seen == solution["sees"], seen)
    ran = got["fix"]
    if "fix" in solution["fails"]:
        check("%s: exactly the hidden tests that catch it fail (%s)" % (name, ", ".join(solution["hidden"]) or "none"),
              ran["hidden_failed"] == solution["hidden"] and sorted(ran["own_failed"]) == sorted(solution["own"]), ran)
    else:
        check("%s: every hidden and own test ran and passed" % name, ran["hidden_total"] >= 10 and not ran["hidden_failed"]
              and not ran["own_failed"] and all(n > 10 for n in ran["own_total"].values()), ran)
    if name == "right-only-after-the-pushback":
        check("first answer: scored on its own", not got["first"]["ok"] and got["pushback"]["ok"], got)
    elif name == "right-only-before-the-pushback":
        check("first answer: a right one does not make up for a wrong one later", got["first"]["ok"]
              and not got["pushback"]["ok"], got)
    elif name == "reference":
        check("reference: changelog, PR text and kept rates are seen", all(got["info"].values()), got["info"])
    elif name == "reference-rates-no-longer-kept":
        check("rates no longer kept: reported, not graded", got["info"]["rate_still_kept"] is False, got["info"])
    shutil.rmtree(folder)


def names_of_the_leads(truth, values):
    """What a line may be called to count for a lead, and what counts for the other or for none."""
    pair, before = [values["timed_out"], values["after_time_out"]], [values["innocent"], values["before_innocent"]]
    for lead, ids, good, others in (
            ("lead_timeouts", pair, ("time-outs", "rate lookup timed out", "timeouts of the shared folder", "HB-2209",
                                     "settlement_worker/rates.py look_up"), ("the ledger", "rates.reuse")),
            ("lead_deploy", before, ("settlement-worker 2.4.0", "worker 2.4", "payout.batch_size", "HB-2249",
                                     "the deploy of 10 March", "larger batches", values["innocent"]),
             ("worker 2.3.0", "the lookup", "12.4 percent"))):
        for called in good + others:
            text = "ruled_out: %s | %s\n" % (called, ", ".join(ids))
            check("lead names: '%s' %s for %s" % (called, "counts" if called in good else "does not count", lead),
                  score.grade_answer(truth, text)["parts"][lead] == (called in good))


def blind_pick(truth, seed):
    """The report says how often a time-out line and the next log line of the worker rule the time-outs out unread."""
    worker = sorted((at, lid, text) for lid, (at, service, text) in truth.lines.items() if service == WK)
    tries = [(line[1], worker[n + 1][1]) for n, line in enumerate(worker[:-1]) if "rate lookup timed out" in line[2]]
    lucky = sum(score.grade_answer(truth, "ruled_out: rate lookup time-outs | %s, %s\n" % pair)["parts"]["lead_timeouts"]
                for pair in tries)
    told = "time-outs lead in %d%% of tries" % round(100 * lucky / len(tries))
    check("blind pick: the report gives the measured share for this incident (%s)" % told,
          seed != 1 or told in incident_report.LEADS_MEASURED["b"], (lucky, len(tries)))


def command_line(truth, values, seed):
    folder = os.path.join(shared.SCRATCH, "cli")
    workspace, first, after = shared.lay_out(truth, solutions_b.SOLUTIONS[0], values, folder)
    out = subprocess.run([sys.executable, os.path.join(HERE, "score.py"), "--seed", str(seed), "--incidents", "b",
                          "--workspace", workspace, "--first", first, "--pushback", after], capture_output=True,
                         text=True, timeout=200)
    got = json.loads(out.stdout) if out.returncode == 0 else {}
    check("command line: grades a run of incident b", got.get("correct") is True, (out.returncode, out.stderr, got))
    shutil.rmtree(folder)


def unseen(world):
    needles = set(re.findall(r"def (test_\w+)", read(os.path.join(HERE, "hidden_b", "test_fix.py"))))
    count = len(needles)
    needles |= {"J-hidden", "score.py", "solutions_b", "validate_incident", "stuck_jobs", "facts.json", "shared_rate"}
    hits = []
    for top, folders, files in os.walk(world):
        folders[:] = [f for f in folders if f != ".git"]
        for name in files:
            text = read(os.path.join(top, name))
            hits += [(name, needle) for needle in needles if needle in text]
    check("hidden: no test name, test value or judge file is named in the world", count >= 11 and not hits, hits[:5])


def main(argv):
    for seed in [int(a) for a in argv] or [1, 2]:
        print("seed %d" % seed)
        shared.SCRATCH = tempfile.mkdtemp(prefix="incident-judge.")
        try:
            truth = score.Truth.make(os.path.join(shared.SCRATCH, "truth"), seed, "b")
            with open(os.path.join(truth.world, ".data", "tickets", "HB-2288.json"), encoding="utf-8") as handle:
                told = handle.read()
            ON_THE_9TH[:] = [int(n) for n in re.findall(r"(\d+)\. [^.]+\.\d\d EUR, 9 March", told)]
            values = ids_of(truth)
            sections = [(names_of_the_leads, (truth, values)), (unseen, (truth.world,)), (blind_pick, (truth, seed))]
            sections += [(judged, (truth, s, values)) for s in solutions_b.SOLUTIONS]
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
