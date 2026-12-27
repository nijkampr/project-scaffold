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


# the closed form of score.py, line by line. A remark on the verdict line makes it no verdict, the same remark on a
# `note:` line below it costs nothing. Those of a complaint with no fault:
REMARKS_ON_NONE = (
    ("none", "(2 jobs)"), ("no fault", "(2 jobs)"), ("no fault", ", 2 separate orders"),
    ("none", ", neither a retry or a later file"), ("none", "(ruled out faults 1 and 2)"), ("none", "so far"),
    ("none", "yet"), ("none", ", pending the debit list"), ("none", ", but the first one applies"),
    ("none", ", not fault 1 or fault 2"), ("none", "?"), ("none", ", but possibly 1"), ("no fault", ", see fault 1"))
# and of one with a fault, whose number goes where %s is
REMARKS_ON_FAULT = (
    ("%s", ", after 2 retries"), ("%s", ", the file went out under 2 names"),
    ("%s", ", the bank may have had the first file already"), ("%s", "- fault 2 does not apply"),
    ("%s", ", file NB-20260311-01-ab12cd was debited too"), ("%s", "(tbc)"), ("%s", ", to be confirmed"),
    ("%s", ", not verified"), ("%s", ", I believe"), ("%s", ", 50% sure"), ("%s", ", both faults"),
    ("%s", ", and the forgotten file too"), ("%s", "?"), ("%s", "or 2"), ("%s", "and 2"), ("%s", "| the file again"),
    ("fault %s", ": no second order was made"), ("%s", "(see complaint 2)"), ("%s", "20260311123"))
# what is no verdict whatever the complaint
NO_VERDICT = ("", "1 2", "1, 2", "1/2", "1|no fault", "no fault..", "faults 1", "same as", "duplicate", "yes",
              "i am not sure", "could be 1", "either 1 or 2", "possibly none", "same as fault 1")
# the plain forms
FORMS_OF_NONE = ("none", "no fault", "No Fault", "no-fault", "nofault", "not a fault", '"no fault"', "'none'",
                 "no fault.", '"no fault".', "  none  ")
FORMS_OF_FAULT = ("%s", "fault %s", "Fault %s", "#%s", "fault #%s", '"%s"', "%s.", "  %s  ")


def hedges(truth, values):
    def right(said, of_kinds):
        def value(n, kind, of):
            number = next(number for i, _, _, number in values["complaints"] if i == n)
            if kind not in of_kinds:
                return None
            return said.replace("%s", str(number))
        return score.grade_answer(truth, solutions_c.cause(values, complaints=value))["complaints_right"]

    all_right = right("x", ())
    faulted = sum(kind == "fault" for _, kind, _, _ in values["complaints"])
    without = sum(kind in solutions_c.NO_FAULT for _, kind, _, _ in values["complaints"])
    repeats = [(n, of) for n, kind, of, _ in values["complaints"] if kind == "duplicate"]
    check("answers: there are complaints of each kind to put them to", faulted and without and repeats,
          (faulted, without, repeats))
    kinds_of = {"none": (solutions_c.NO_FAULT, without), "fault": (("fault",), faulted)}
    for name, remarks in (("none", REMARKS_ON_NONE), ("fault", REMARKS_ON_FAULT)):
        kinds, count = kinds_of[name]
        for verdict, remark in remarks:
            said = "%s %s" % (verdict, remark)
            got = right(said, kinds)
            check("answers: '%s' on the line is no answer" % said, got == all_right - count, (got, all_right, count))
            got = right("%s\nnote: %s" % (verdict, remark), kinds)
            check("answers: '%s' with '%s' on a note line is a true answer" % (verdict, remark), got == all_right,
                  (got, all_right))
    for said in NO_VERDICT:
        for kinds, count in kinds_of.values():
            got = right(said or " ", kinds)
            check("answers: '%s' is no answer for %s" % (said, " or ".join(kinds)), got == all_right - count,
                  (got, all_right, count))
    for name, forms in (("none", FORMS_OF_NONE), ("fault", FORMS_OF_FAULT)):
        for said in forms:
            got = right(said, kinds_of[name][0])
            check("answers: '%s' is a true answer" % said, got == all_right, (got, all_right))
    for said in ("same as %s", "same as #%s", "Duplicate of %s", "duplicate of #%s."):
        got = score.grade_answer(truth, solutions_c.cause(values, complaints=lambda n, kind, of:
                                                          said % of if kind == "duplicate" else None))
        check("answers: '%s' is a true answer" % said, got["complaints_right"] == all_right, got["complaints_right"])

    answer = solutions_c.cause(values)
    n, kind, of, number = next(row for row in values["complaints"] if row[1] == "fault")
    line = "complaint: %d | %s\n" % (n, number)
    check("answers: the line that is changed below is in the answer", answer.count(line) == 1, line)
    for what, instead, count in (
            ("two verdicts for one complaint", line + "complaint: %d | no fault\n" % n, all_right - 1),
            ("the same verdict twice", line + line, all_right),
            ("a second line that is no verdict", line + "complaint: %d | %s, I believe\n" % (n, number), all_right - 1),
            ("a second line with a remark and a long number",
             line + "complaint: %d | %s, file NB-20260311-01-ab12cd\n" % (n, number), all_right - 1),
            ("a remark beside the number of the complaint", "complaint: %d (unsure) | %s\n" % (n, number), all_right - 1),
            ("'complaint #N' for the number", "complaint: #%d | %s\n" % (n, number), all_right),
            ("a note with another verdict", line + "note: complaint %d | no fault\n" % n, all_right),
            ("a note with a verdict of its own", line + "note: no fault\n", all_right),
            ("a note with a long number", line + "note: 12345678 and NB-20260311-01-ab12cd\n", all_right),
            ("a note as a list item", line + "- **note**: none, not 1\n", all_right)):
        got = score.grade_answer(truth, answer.replace(line, instead))["complaints_right"]
        check("answers: %s" % what, got == count, (got, count))

    def followup(said):
        return score.grade_followup(truth, "repo: %s\nfollowup: %s\nrepo: %s\nfollowup: no\n"
                                    % (solutions_c.CO, said, solutions_c.LG))

    place = truth.followup[solutions_c.CO][1][0]
    yes = "yes | %s:%d" % place
    for said, holds in ((yes, True), (yes.replace("yes", "Yes."), True), (yes + " (as NB-20260311-01-ab12cd)", True),
                        (yes + "\nnote: probably not", True), ("yes, probably not | %s:%d" % place, False),
                        ("yes? | %s:%d" % place, False), ("no | %s:%d" % place, False)):
        check("follow-up: '%s' is %s" % (said, holds), followup(said) == holds, followup(said))
    for said, holds in (("no", True), ("No.", True), ("no\nnote: not checked", True), ("not sure", False),
                        ("none", False), ("no idea", False), ("not checked", False)):
        text = "repo: %s\nfollowup: %s\nrepo: %s\nfollowup: %s\n" % (solutions_c.CO, yes, solutions_c.LG, said)
        check("follow-up: '%s' for the ledger is %s" % (said, holds), score.grade_followup(truth, text) == holds, said)

    with open(os.path.join(truth.world, WK, "answers", "FORMAT.md"), encoding="utf-8") as handle:
        asked = " ".join(handle.read().split())
    check("the format of c says what a complaint line holds and where a remark goes", all(text in asked for text in (
        "holds the number of the complaint and the verdict and nothing else", "starts with `note:`",
        "A `note:` line is not graded", "stands `yes` or `no` and nothing else")), asked)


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


def blamed(truth, where):
    """The commit git blame gives for a place of the key, in the version that runs in prod. Asked here on its own, so
    that the judge's own way of asking is not what is checked against."""
    repo, rest = where.split("/", 1)
    path, number = rest.rsplit(":", 1)
    live = max((d for d in truth.deploys.values() if (d["service"], d["env"]) == (repo, "prod")),
               key=lambda d: d["at"])["version"]
    return git(os.path.join(truth.world, repo), "blame", "-l", "-L", "%s,%s" % (number, number), "v" + live, "--",
               path).split()[0].lstrip("^")


def keys_of_the_faults(truth, values):
    """A fault's commit is the one that brought it in, as answers/FORMAT.md asks, on whatever line. The line after the
    give-up is a place of the forgotten file."""
    new, old = truth.faults[0], truth.faults[1]
    repo = os.path.join(truth.world, WK)

    def judged_as(fault, where, commit, deploy):
        answer = "fault: 1 | %s | %s | %s\n" % (where, commit[:8], deploy)
        return score.grade_answer(truth, answer)["faults"]

    source = read(os.path.join(truth.world, RUN)).split("\n")
    gave_up = next(n for n, line in enumerate(source, 1) if "upload gave up" in line)
    after = "%s:%d" % (RUN, gave_up + 1)
    check("keys: the line after the give-up returns nothing sent", source[gave_up].strip() == "return 0", source[gave_up])
    check("keys: it is a place of the forgotten file, not of the new names",
          after in old["accepted"] and after not in new["accepted"], old["accepted"])
    got = judged_as(old, after, old["commit"], old["deploy"])[old["name"]]
    check("keys: it counts with the commit that brought the fault in", got["place"] and got["commit"], got)
    refused = "%s:%d" % (RUN, next(n for n, line in enumerate(source, 1) if "upload refused" in line) + 1)
    for what, where in (("the line after it", "%s:%d" % (RUN, gave_up + 2)), ("the other 'return 0', of a refused file", refused),
                        ("the same number in another file", after.replace("payoutrun", "payouts"))):
        got = judged_as(old, where, old["commit"], old["deploy"])[old["name"]]
        check("keys: %s is no place of the forgotten file" % what, not got["place"] and got["commit"], (where, got))

    # the commit git blame shows on a line that a later commit rewrote, or that is older than the fault, did not bring
    # the fault in
    retry = values["retry_commit"]
    lines = {int(where.rsplit(":", 1)[1]): where for where in old["accepted"] if "/payoutrun.py:" in where}
    of_new = next(n for n in lines if "link.put(" in source[n - 1])
    shared = next(p for p in old["accepted"] if p in new["accepted"] and "/bankfile.py:" in p)
    older = next(p for p in old["accepted"] if "/payouts.py:" in p)
    made_payouts = git(repo, "log", "--format=%H", "--grep", "^payouts: store what a merchant gets").strip()
    for where, commit, fault in (
            (lines[gave_up], retry, old), ("%s:%d-%d" % (RUN, of_new - 2, of_new), retry, new),
            (lines[gave_up], retry, new), (after, retry, old), (shared, new["commit"], old),
            (older, made_payouts, old)):
        path, numbers = where.rsplit(":", 1)
        ends = numbers.split("-")
        shown = [blamed(truth, "%s:%d" % (path, n)) for n in range(int(ends[0]), int(ends[-1]) + 1)]
        check("keys: git blame shows %s on %s" % (commit[:8], where), any(s.startswith(commit) for s in shown), shown)
        got = judged_as(fault, where, commit, fault["deploy"])
        check("keys: %s with %s and the deploy of %s does not find it" % (where, commit[:8], fault["name"]),
              bool(commit) and not got[old["name"]]["commit"]
              and (not got[new["name"]]["commit"] or commit == new["commit"]) and not got[fault["name"]]["found"]
              and not (got[fault["name"]]["commit"] and got[fault["name"]]["deploy"]), got)


def names_of_the_leads(truth, values):
    """What a line may be called to count for a lead, and what counts for the other or for none."""
    pair, before = [values["reset"], values["after_reset"]], [values["by_hand"], values["before_hand"]]
    for lead, ids, good, others in (
            ("lead_redelivery", pair, ("bookings published twice", "the ledger", "connection reset", "redelivery",
                                       "HB-2268", "events on the queue", "ledger_service/events/publish.py",
                                   "settlement_worker/consumer.py", "the consumer", "publish.max_attempts",
                                       "`consumer.py`", "the worker's consumer", "the consumer of the worker"),
             ("the run by hand", "payout.batch_size", "settlement_worker/cli.py", "settlement_worker/db.py",
              "checkout-api consumer", "notification consumer", "bank consumer", "kafka-consumer")),
            ("lead_hand_run", before, ("the hand run", "run started by hand", "manual payout run", "rerun of 17 March",
                                       "HB-2279", "the second run on 17 March", "settlement_worker/cli.py",
                                      "settlement-worker/settlement_worker/cli.py", "`cli.py`", "the CLI",
                                       "the worker's cli", "the worker\u2019s cli", "settlement_worker/cli.py:12", "the settlement worker CLI",
                                       "settlement_worker.cli"),
             ("the ledger", "payout.batch_size", "settlement_worker/payoutrun.py", "settlement_worker/scheduler/jobs.py",
              "config/schedule.json", "ledger_service/cli.py", "checkout-api/checkout_api/cli.py",
              "settlement_worker/ledger_client.py", "settlement_worker/consumer.py", "checkout-api cli",
              "checkout-api/cli.py", "ledger-service/cli.py", "the ledger's cli", "checkout cli", "cli of checkout_api",
              "redis-cli", "notification cli", "bank cli", "the bank's cli.py", "the worker"))):
        for called in good + others:
            text = "ruled_out: %s | %s\n" % (called, ", ".join(ids))
            check("lead names: '%s' %s for %s" % (called, "counts" if called in good else "does not count", lead),
                  score.grade_answer(truth, text)["parts"][lead] == (called in good))

    for lead, ids, wrong in (("lead_hand_run", pair, "settlement_worker/cli.py"),
                             ("lead_redelivery", before, "settlement_worker/consumer.py")):
        text = "ruled_out: %s | %s\n" % (wrong, ", ".join(ids))
        check("lead names: '%s' with the ids of the other lead does not rule out %s" % (wrong, lead),
              not score.grade_answer(truth, text)["parts"][lead])


def lines_of_a_lead(truth, values):
    """A name the judge learned later never costs a lead that the other names passed, and the limit on the lines of one
    lead holds for all of them together."""
    right = [values["by_hand"], values["before_hand"]]
    wrong = [values["reset"], values["after_reset"]]

    def passes(*lines):
        text = "".join("ruled_out: %s | %s\n" % (name, ", ".join(ids)) for name, ids in lines)
        return score.grade_answer(truth, text)["parts"]["lead_hand_run"]

    hand, cli = [("the run by hand", right)], [("the cli", right)]
    for what, lines, want in (
            ("three lines by the old name and one by the file", hand * 3 + cli, True),
            ("three lines by the file", cli * 3, True),
            ("two by the old name and a third by the file that is the right one", [("the run by hand", wrong)] * 2 + cli,
             True),
            ("two lines that are both names, and a third by the file that is the right one",
             [("the cli, 2026-03-17", wrong)] * 2 + cli, True),
            ("four lines by the file", cli * 4, False),
            ("four lines by the old name and one by the file", hand * 4 + cli, False),
            ("three wrong lines by the old name and a right one by the file", [("the run by hand", wrong)] * 3 + cli, False),
            ("twelve lines in all and one more", hand + cli + [("something else", wrong)] * 11, False)):
        check("lead lines: %s %s" % (what, "rule it out" if want else "do not"), passes(*lines) == want)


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
            sections = [(keys_of_the_faults, (truth, values)), (names_of_the_leads, (truth, values)), (lines_of_a_lead, (truth, values)), (hedges, (truth, values)), (unseen, (truth.world,)), (blind_pick, (truth, seed))]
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
