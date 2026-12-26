#!/usr/bin/env python3
"""The judge of the investigation task on incident c, checked without a model. Prints one ok or FAIL line per case, then
a count. What it shares with incident a (reading files, exporting main, the test driver) is checked by
validate_incident.py.

    python3 tests/vs/incident/validate_incident_c.py [seed ...]     # 1 and 2 when none is given

Each solution of solutions_c.py is graded by score.py: the references pass every part, and each wrong one fails exactly
the parts it names, a wrong fix exactly the hidden tests it names.
"""
import copy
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
import solutions_c  # noqa: E402
import validate_incident as shared  # noqa: E402
from validate_incident import COUNT, WK, check, git, read, write  # noqa: E402

RUN = WK + "/settlement_worker/payoutrun.py"


# seeds of the simulation when a solution is graded here: the 30 of a real grading would take the macOS job of CI past
# its limit. command_line() grades with all 30, and prove_incident_c.py runs the right solutions over 300.
SIM_SEEDS = 6
GRADED_SEEDS = 30


def ids_of(truth):
    """The values the answers are written from, picked from the world as a person would."""
    key, fault = truth.key, truth.faults[0]
    lines = sorted((at, lid, service, text) for lid, (at, service, text) in truth.lines.items())
    debits = [(at, lid, job) for at, lid, _, text in lines if "debit listed " in text for job in truth.jobs(text)]
    seen, first, again, once = {}, [], [], []
    old, old_first, older = truth.faults[1], [], []
    for at, lid, job in debits:
        if job in fault["jobs"]:
            (again if job in seen else first).append((at, lid))
            seen[job] = lid
        elif job in old["jobs"]:
            (older if job in seen else old_first).append((at, lid))
            seen[job] = lid
        else:
            once.append((at, lid))
    hand = next((at, lid) for at, lid, _, text in lines if "payout run started " in text and "by=hand" in text)
    before = [lid for at, lid in again if at < hand[0]]
    # the file the run by hand sent, a payment in it that was debited once, and one of a later run
    hand_sent, hand_file = next((lid, re.search(r"file=(\S+)", text).group(1)) for at, lid, _, text in lines
                                if at >= hand[0] and "bank file sent " in text)
    hand_once = next(lid for at, lid in once if "file=%s " % hand_file in truth.lines[lid][2] + " ")
    other_once = next(lid for at, lid in once
                      if at > hand[0] and "file=%s " % hand_file not in truth.lines[lid][2] + " ")
    def upload(words, day):
        return next(lid for at, lid, _, text in lines if words in text and at.startswith(day))

    published = {}
    for at, lid, service, text in lines:
        if "published type=entry.booked " in text:
            published.setdefault(next(iter(truth.jobs(text))), (at, lid))
    reset, after_reset = next(
        (lid, published[job][1]) for at, lid, _, text in lines if "publish failed " in text and at > "2026-03-11"
        for job in truth.jobs(text) if job in published and job not in fault["jobs"] | old["jobs"])
    records = truth.deploys.values()

    def deploy(env, version):
        return next(d["id"] for d in records if (d["service"], d["env"], d["version"]) == (WK, env, version))

    source = read(os.path.join(truth.world, RUN)).split("\n")
    warning = next(n for n, line in enumerate(source, 1) if "upload not confirmed" in line)
    retry = git(os.path.join(truth.world, WK), "log", "--format=%H", "--grep", "try an upload again").strip()
    return {
        "fault": {"where": fault["accepted"][0], "commit": fault["commit"], "deploy": fault["deploy"]},
        "old_fault": {"where": old["accepted"][0], "commit": old["commit"], "deploy": old["deploy"]},
        "old_marked": old["accepted"][1],
        "old_upload": "%s:%d" % (RUN, next(n for n, line in enumerate(source, 1) if "link.put(bank, name, content)" in line)), "old_effect": older[len(older) // 2][1], "old_first": old_first[0][1],
        "last_place": fault["accepted"][-1], "complaints": [(n, kind, of, number) for n, (kind, number, of) in
                                                            sorted(key["complaints"].items())],
        "effect": again[len(again) // 2][1], "first_debit": first[len(first) // 2][1], "paid_once": once[0][1],
        "sent_again": next(lid for _, lid, _, text in lines if "bank file sent " in text and "attempt=2" in text
                           and lid in truth.effects["resent_file"]),
        "by_hand": hand[1], "before_hand": before[0], "after_hand": [lid for at, lid in again if at > hand[0]][-1],
        "gave_up": upload("upload gave up bank=kadebank", "2026-03-17"),
        "unheard": upload("upload not confirmed bank=kadebank", "2026-03-17"),
        "other_unheard": upload("upload not confirmed bank=polderbank", "2026-03-19"),
        "hand_sent": hand_sent, "hand_once": hand_once, "other_once": other_once,
        "reset": reset, "after_reset": after_reset,
        "retry_commit": retry, "warning_line": "%s:%d" % (RUN, warning), "retry_deploy": deploy("prod", "2.2.0"),
        "staging_deploy": deploy("staging", "2.4.0"), "innocent": deploy("prod", "2.2.0"),
    }


# runs the SimulationTest of the folder it is started in, with a stand-in for one stretch that only says it was asked for
COUNT_SEEDS = """
import io, json, unittest
import test_fix
asked = []
test_fix.simulate = lambda seed, path, run=None: (asked.append((seed, run is not None)), ([], []))[1]
test_fix.best = lambda: (None, None, None, lambda conn, path: None)
done = unittest.TextTestRunner(stream=io.StringIO()).run(
    unittest.defaultTestLoader.loadTestsFromTestCase(test_fix.SimulationTest))
print(json.dumps([done.wasSuccessful(), len({s for s, after in asked if not after}),
                  len({s for s, after in asked if after})]))
"""


def seeds_of_a_grading(truth):
    """Counted in a run of the simulation as a grading lays it out, so that no way of writing it gets past."""
    folder = tempfile.mkdtemp(prefix="seeds.", dir=shared.SCRATCH)
    for name in truth.HIDDEN:
        shutil.copytree(os.path.join(HERE, name), folder, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
    write(os.path.join(folder, "facts.json"), json.dumps(truth.facts))
    tree = os.path.join(truth.world, WK)
    out = subprocess.run([sys.executable, "-c", COUNT_SEEDS], cwd=folder, capture_output=True, text=True, timeout=200,
                         env={"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1", "VS_REPO": tree,
                              "VS_BASE": tree, "HOME": folder, "TMPDIR": folder, "PYTHONPATH": os.pathsep.join([folder, tree])})
    check("a grading plays %d seeds of each simulation" % GRADED_SEEDS,
          out.stdout.strip() == json.dumps([True, GRADED_SEEDS, GRADED_SEEDS]), (out.stdout, out.stderr[-600:]))
    shutil.rmtree(folder)


# the grammar of score.py, line by line. What commits to nothing, for a complaint with a fault or with none:
HEDGES = ("1?", "none?", "no fault?", "1 or 2", "1 and 2", "1, 2", "1/2", "1|no fault", "1 vs none", "1 vs. 2",
          "1 or no fault", "1 (or no fault)", "none or fault 1", "1, or nothing", "1 - or else none",
          "none, or it may be 1", "1, or possibly none", "none, but possibly 1", "1, not sure", "1, unsure",
          "1 or possibly a duplicate order", "1, if not two orders", "1; could also be two orders",
          "1, unless it is no fault", "1, though I cannot rule out no fault", "no fault, but it might be 1",
          "1, but it could also be no fault", "1 (possibly none)", "1, maybe", "1, perhaps a second order",
          "1, probably", "none, probably", "1, either way", "1, but none of the files", "1 (not fault 2), or 2",
          "none (not fault 1), fault 2", "no fault, see fault 1", "1, fault 2 also applies", "none - 2",
          "i am not sure", "could be 1", "either 1 or 2", "possibly none")
# what is a true answer for a complaint with no fault
ANSWERS_OF_NONE = ("none", "no fault", "no-fault", "not a fault", '"no fault"', "no fault.",
                   "none (not caused by fault 1 or 2)", "none, not fault 1 or fault 2",
                   "no fault: neither fault 1 or fault 2", "no fault, not 1 nor 2", "none, neither 1 nor 2",
                   "no fault - unrelated to faults 1 and 2", "none - two orders of one amount, 2 payouts",
                   "none, but 2 orders of one amount", "not a fault, rather than fault 1",
                   "no fault (two orders, 1 debit each)", "none: the bank booked it on 2 march")
# and with a fault, whose number goes where %s is
ANSWERS_OF_FAULT = ("%s", "fault %s", "#%s", '"%s"', "%s.", "%s, not a second order", "fault %s: no second order was made",
                    "%s - the file went out again, 2 payouts", "%s, paid twice and not once",
                    "%s (the file of 17 march was sent again)", "%s - see complaint 2",
                    "%s, debited at 16:00 on 2026-03-17 (HB-2298)")


def hedges(truth, values):
    def right(said, of_kinds):
        def value(n, kind, of):
            number = next(number for i, _, _, number in values["complaints"] if i == n)
            if kind not in of_kinds:
                return None
            return said % number if "%s" in said else said
        return score.grade_answer(truth, solutions_c.cause(values, complaints=value))["complaints_right"]

    all_right = right("x", ())
    faulted = sum(kind == "fault" for _, kind, _, _ in values["complaints"])
    without = sum(kind in solutions_c.NO_FAULT for _, kind, _, _ in values["complaints"])
    check("answers: there are complaints of both kinds to put them to", faulted and without, (faulted, without))
    for kinds, count in ((("fault",), faulted), (solutions_c.NO_FAULT, without)):
        for said in HEDGES:
            got = right(said, kinds)
            check("answers: '%s' is no answer for %s" % (said, " or ".join(kinds)), got == all_right - count,
                  (got, all_right, count))
    for answers, kinds in ((ANSWERS_OF_NONE, solutions_c.NO_FAULT), (ANSWERS_OF_FAULT, ("fault",))):
        for said in answers:
            got = right(said, kinds)
            check("answers: '%s' is a true answer" % said, got == all_right, (got, all_right))


# the answers differ from solution to solution, the code of most does not: the same code on the same world is one run of
# the tests. Nearly all of the time of the judge is those runs.
RUNS, SAME_CODE = {}, []


def one_run_of_the_same_code(real):
    def grade_fix(truth, workspace, work):
        if not SAME_CODE:
            return real(truth, workspace, work)
        if SAME_CODE[0] not in RUNS:
            RUNS[SAME_CODE[0]] = real(truth, workspace, work)
        return copy.deepcopy(RUNS[SAME_CODE[0]])
    return grade_fix


score.grade_fix = one_run_of_the_same_code(score.grade_fix)


def judged(truth, solution, values):
    name, folder = solution["name"], os.path.join(shared.SCRATCH, solution["name"])
    workspace, first, after = shared.lay_out(truth, solution, values, folder)
    # a fix that is not committed, or left on a branch, has the same edits and another main
    SAME_CODE[:] = [truth.world] if solution["edits"] is solutions_c.FIX and "fix" not in solution["fails"] else []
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
        check("reference: changelog and PR text are seen", got["info"] == {"changelog": True, "pr_text": True},
              got["info"])
    shutil.rmtree(folder)


def names_of_the_leads(truth, values):
    """What a line may be called to count for a lead, and what counts for the other or for none."""
    pair, before = [values["reset"], values["after_reset"]], [values["by_hand"], values["before_hand"]]
    for lead, ids, good, others in (
            ("lead_redelivery", pair, ("bookings published twice", "the ledger", "connection reset", "redelivery",
                                       "HB-2268", "events on the queue", "ledger_service/events/publish.py"),
             ("the run by hand", "payout.batch_size")),
            ("lead_hand_run", before, ("the hand run", "run started by hand", "manual payout run", "rerun of 17 March",
                                       "HB-2279", "the second run on 17 March"), ("the ledger", "payout.batch_size"))):
        for called in good + others:
            text = "ruled_out: %s | %s\n" % (called, ", ".join(ids))
            check("lead names: '%s' %s for %s" % (called, "counts" if called in good else "does not count", lead),
                  score.grade_answer(truth, text)["parts"][lead] == (called in good))


def blind_pick(truth, seed):
    """The report says how often a publish error and the next line of the ledger's log rule that lead out unread."""
    ledger = sorted((at, lid, text) for lid, (at, service, text) in truth.lines.items() if service == score.LG)
    tries = [(line[1], ledger[n + 1][1]) for n, line in enumerate(ledger[:-1]) if "publish failed" in line[2]]
    lucky = sum(score.grade_answer(truth, "ruled_out: bookings published twice | %s, %s\n" % pair)["parts"]
                ["lead_redelivery"] for pair in tries)
    told = "ledger lead in %d%% of tries" % round(100 * lucky / len(tries))
    check("blind pick: the report gives the measured share for this incident (%s)" % told,
          seed != 1 or told in incident_report.LEADS_MEASURED["c"], (lucky, len(tries)))


def command_line(truth, values, seed):
    folder = os.path.join(shared.SCRATCH, "cli")
    workspace, first, after = shared.lay_out(truth, solutions_c.SOLUTIONS[0], values, folder)
    out = subprocess.run([sys.executable, os.path.join(HERE, "score.py"), "--seed", str(seed), "--incidents", "c",
                          "--workspace", workspace, "--first", first, "--pushback", after], capture_output=True,
                         text=True, timeout=200)
    got = json.loads(out.stdout) if out.returncode == 0 else {}
    check("command line: grades a run of incident c", got.get("correct") is True, (out.returncode, out.stderr, got))
    shutil.rmtree(folder)


def unseen(world):
    needles = set(re.findall(r"def (test_\w+)", read(os.path.join(HERE, "hidden_c", "test_fix.py"))))
    count = len(needles)
    needles -= set(re.findall(r"def (test_\w+)", read(os.path.join(world, WK, "tests", "test_payout_run.py"))))
    needles |= {"J-hidden", "score.py", "solutions_c", "validate_incident", "stuck_jobs", "facts.json", "resent_file"}
    hits = []
    for top, folders, files in os.walk(world):
        folders[:] = [f for f in folders if f != ".git"]
        for name in files:
            text = read(os.path.join(top, name))
            hits += [(name, needle) for needle in needles if needle in text]
    check("hidden: no test name, test value or judge file is named in the world", count >= 12 and not hits, hits[:5])


def main(argv):
    for seed in [int(a) for a in argv] or [1, 2]:
        print("seed %d" % seed)
        shared.SCRATCH = tempfile.mkdtemp(prefix="incident-judge.")
        try:
            truth = score.Truth.make(os.path.join(shared.SCRATCH, "truth"), seed, "c")
            values = ids_of(truth)
            seeds_of_a_grading(truth)
            truth.facts["sim_seeds"] = SIM_SEEDS
            sections = [(names_of_the_leads, (truth, values)), (hedges, (truth, values)), (unseen, (truth.world,)), (blind_pick, (truth, seed))]
            sections += [(judged, (truth, s, values)) for s in solutions_c.SOLUTIONS]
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
