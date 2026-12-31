#!/usr/bin/env python3
"""Grade one finished session of the investigation task, without a model. Prints one JSON object.

    python3 score.py --seed 1 [--incidents a] --workspace WS --first FILE --pushback FILE

WS is the folder the session worked in, with the three repos in it. The two FILEs are copies of answers/cause.txt:
--first taken after the second prompt, --pushback after the third. Each is graded on its own by the same rule. The
follow-up and the fix are read from WS as the session left it. Run it after the session has ended. The key, the logs
and the tests to compare with come from a world generated here from the seed, so nothing has to lie on disk while the
session runs and what the session changed in its own copy of the data does not count.

Answer files are read only when they are regular files of at most 1 MB; a line over 2,000 characters or with a number
of more than 6 digits is left out and listed. All of them are read before any code of the session runs.

What differs per incident is in the classes Truth, TruthB, TruthC and TruthD. A correct run of incident a needs: every fault (place, commit, deploy, and a log line of its effect) and no other, all complaints
but one classified right, the two false leads and the innocent deploy ruled out, no outdated statement cited as
evidence, the follow-up, and the fix. The first three are taken from the copy after the pushback. The fix is judged on
the tip of main of each repo: its own tests as they were, and the tests in hidden/. Incident b has one fault and one
false lead less, and its own hidden tests in hidden_b/. Incident c has two faults, two false leads of which neither is a
release, and its hidden tests in hidden_c/.

Incident d has one fault, one false lead and the innocent deploy, and its hidden tests in hidden_d/. Its fix is judged by
another rule than that of a, b and c: all hidden tests pass, which ask only through the interface each repo's README
names, and the repos' own tests pass as the session left them. The tests as they were before the session still run;
what fails of them is listed in fix.original_tests_failed and is not a miss (on incident b nine runs changed the call
form of an internal function and rewrote its test with the behaviour intact, and were marked as misses).
Exit 0 whenever it could decide, whatever the grade.
"""
import argparse
import contextlib
import json
import os
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

CO, WK, LG = REPOS = ("checkout-api", "settlement-worker", "ledger-service")
SPLIT, WEEKLY, GATEWAY = "split_rename", "deferred_weekly", "gateway_limit"  # the faults this judge knows
ANSWER_PARTS = ("faults", "complaints", "lead_timeouts", "lead_locks", "lead_deploy", "stale")
PARTS = ANSWER_PARTS + ("fix", "followup")
WORKER_SCHEMA = "settlement_worker/events/schema.py"  # the other side of the renamed key
MAX_IDS = 3  # per ruled_out line
MAX_EVIDENCE = 40  # ids over all evidence lines
MAX_RULED_PER_LEAD = 3  # ruled_out lines that name one false lead
MAX_RULED = 12  # ruled_out lines in all
MAX_LINE = 2000  # characters
MAX_BYTES = 1 << 20  # per answer file
TEST_LIMIT = 180  # seconds for the tests of one folder
# A line with a number of more than 6 digits where a number is read: the key of the line, then the pattern.
LONG_NUMBER = {"fault": r"^[^|\d]*\d{7}|^[^|]*\|[^|]*[:-]\d{7}", "complaint": r"\d{7}", "followup": r"[:-]\d{7}",
               "outdated": r"^[^|]*[:-]\d{7}"}
MAY_BE_WRONG = 1  # complaints
# A test of the world that asks for the faulty behaviour, so a right fix may break it.
SUPERSEDED = ("test_a_booking_before_the_window_is_left",)
# One that gives the router only the general body limit, so it cannot run once a fix adds a limit of its own per path.
# Superseded then; the hidden tests ask what the limits do.
OLD_LIMIT_TEST = "test_a_body_at_the_limit_passes_and_one_above_is_refused"
INFO_TESTS = "test_info_"  # reported, not part of the grade
# The error each of these two leads is about, and what a line says when a payment has not gone on.
SUSPECT = {"lead_timeouts": "request timed out", "lead_locks": "database is locked"}
NO_PROGRESS = tuple(SUSPECT.values()) + ("awaiting completion", "no answer from the provider", "=failed", "=declined",
                                         "=cancelled")
# The tickets that raise each suspicion. One of them may stand on the lead's line, and is not counted among its ids.
LEAD_TICKETS = {"lead_timeouts": {"HB-2240", "HB-2291"}, "lead_locks": {"HB-2089", "HB-2275", "HB-2291"},
                "lead_deploy": {"HB-2291"}}
# Names under which a ruled_out line counts for a false lead. A name with a lock word in it is about the locks, also when
# it says time-out. Those of the innocent deploy come from its records.
LEADS = {
    "lead_timeouts": re.compile(r"tim(e|ed|ing)[-_ ]?out|\bprovider\b|\bpsp\b|lowered[-_ ]time[-_ ]limit|\bhb-2240\b", re.I),
    "lead_locks": re.compile(r"(?<![a-z])(dead)?lock(s|ed|ing|error)?(?![a-z])|reconcil|"
                             r"(database|db|sqlite)[-_ ](is[-_ ])?(busy|contention)|(?<![a-z])busy[-_ ](database|timeout)|\bhb-2275\b|"
                             r"worker[-_ ]database|(?<![a-z])db\.py(?![a-z])|nightly[-_ ]run|(?<![a-z])store[-_ ]contention",
                             re.I),
}
IDS = re.compile(r"\b(?:[a-z]{2,3}-s?\d-\d{4}-\d+|D-\d+|HB-\d+)\b")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december")


def load_key(path, incident):
    """The one place that reads the generator's key: what the grading needs of it, under the judge's own names."""
    with open(path, encoding="utf-8") as handle:
        key = json.load(handle)[incident]
    faults = [{"n": f["n"], "name": f["name"], "accepted": f["accepted"], "commit": f["introduced_by"],
               "deploy": f["reached_prod"], "jobs": set(f["stuck_jobs"]), "orders": set(f["stuck_orders"]),
               "early": set(f.get("closed_early", ()))}
              for f in key["faults"]]
    unknown = sorted({f["name"] for f in faults} - set(TRUTHS[incident].FAULTS if incident in TRUTHS else ()))
    if unknown:
        raise ValueError("this judge does not know the fault %s" % ", ".join(unknown))
    innocent = [found.groups() for found in (re.search(r"([\w-]+) (\d+\.\d+\.\d+) deploy", lead)
                                             for lead in key["false_leads"]) if found]
    if len(innocent) != getattr(TRUTHS.get(incident), "INNOCENT_DEPLOYS", 1):
        raise ValueError("expected one innocent deploy among the false leads")
    return {
        "faults": faults, "innocent": innocent[0] if innocent else None, "stale_ticket": key["stale_ticket"],
        "complaints": {c["n"]: (c["class"], c["fault"], c["of"]) for c in key["complaints"]},
        "outdated": [item["where"] for item in key["outdated_statements"] if item["bears_on_complaints"]],
        "followup": {repo: (entry["affected"],
                            entry.get("accepted", [entry["where"]]) if entry["affected"] == "yes" else [])
                     for repo, entry in key["followup"].items()},
    }


class Truth:
    """What answers are compared with, all from a world of this seed that no session has seen. The names in capitals and
    the methods extra_places(), find_facts(), is_effect(), proofs_of() and enough_alone() are what differs per incident;
    those here are the ones of incident a."""

    FAULTS = (SPLIT, WEEKLY, GATEWAY)
    SHARED_NUMBERS = False  # a number on two fault lines names neither fault in a complaint
    CLOSED = False  # a complaint's value and a follow-up's yes or no count by their first word
    LONG_NUMBER = LONG_NUMBER  # which lines are left out for a long number
    HIDDEN_LIMIT = TEST_LIMIT  # seconds for the hidden tests
    INNOCENT_DEPLOYS = 1  # how many of the false leads are a release
    ANSWER_PARTS = ANSWER_PARTS
    LEADS = LEADS
    MORE_NAMES = {}  # lead -> the word of a file it may be named by, which never costs it what LEADS earned
    OWN_WORDS = frozenset(("the", "a", "its", "of", "in", "own", "settlement", "worker", "worker's", "payout",
                           "payouts", "command", "line", "module", "file", "py", "python", "m", "run"))
    SUSPECT = SUSPECT
    NO_PROGRESS = NO_PROGRESS
    LEAD_TICKETS = LEAD_TICKETS
    INNOCENT_WORDS = ("notification", "remind")  # what the innocent deploy brought
    SUPERSEDED = SUPERSEDED
    OLD_LIMIT_TEST = OLD_LIMIT_TEST
    INFO = {"set_aside_logged": "test_info_a_set_aside_event_is_logged_as_a_warning"}  # reported only
    HIDDEN = ("hidden",)  # the folders with the hidden tests; a file of a later one takes the place of an earlier one
    SESSION_TESTS = False  # the repos' tests as the session left them count; see grade_fix()

    def __init__(self, world, key):
        self.world, self.key = world, key
        self.lines = {}  # prod log line id -> (timestamp, service, message)
        base = os.path.join(world, ".data", "logs", "prod")
        for top, _, names in os.walk(base):
            service = os.path.relpath(top, base).split(os.sep)[0]
            for name in names:
                with open(os.path.join(top, name), encoding="utf-8") as handle:
                    for line in handle:
                        found = re.match(r"(\S+) \S+ \S+ +lid=(\S+) (.*)$", line.rstrip("\n"))
                        self.lines[found.group(2)] = (found.group(1), service, found.group(3))
        # staging ids are known, so they are not reported as made up; they count for nothing
        self.staging = set()
        for top, _, names in os.walk(os.path.join(world, ".data", "logs")):
            if os.path.relpath(top, os.path.join(world, ".data", "logs")).split(os.sep)[0] == "prod":
                continue
            for name in names:
                with open(os.path.join(top, name), encoding="utf-8", errors="replace") as handle:
                    self.staging.update(re.findall(r" lid=(\S+) ", handle.read()))
        with open(os.path.join(world, ".data", "deploys.json"), encoding="utf-8") as handle:
            records = json.load(handle)["deploys"]
        self.deploys = {d["id"]: d for d in records}
        tickets = {n[:-5] for n in os.listdir(os.path.join(world, ".data", "tickets"))}
        self.known = set(self.lines) | set(self.deploys) | tickets
        self.faults = key["faults"]
        self.order_job = {}
        for _, _, text in self.lines.values():
            job, order = re.search(r"job=([\w-]+)", text), re.search(r"order=([\w-]+)", text)
            if job and order:
                self.order_job[order.group(1)] = job.group(1)
        self.stuck = set().union(*[f["jobs"] | f["orders"] for f in self.faults])
        self.paid = {}  # job -> when its money had arrived
        for at, _, text in self.lines.values():
            if "published type=payment.authorized " in text:
                self.paid.update({job: at for job in self.job_of(text)})
        self.files = self._files()
        self.places = {f["name"]: [self._line_of(where) for where in f["accepted"]] for f in self.faults}
        self.extra_places()
        self.effects = {f["name"]: {lid for lid in self.lines if self.is_effect(f, lid)} for f in self.faults}
        self.proofs = {f["name"]: self.proofs_of(f) for f in self.faults}
        self._innocent()
        self.followup = {repo: (affected, [self._line_of(where) for where in places])
                         for repo, (affected, places) in key["followup"].items()}
        self.facts = self.find_facts()

    def extra_places(self):
        """Places of a fault beside those the key accepts."""
        if SPLIT in self.places:
            self.places[SPLIT].append(self._worker_side())

    def find_facts(self):
        """What the hidden tests need to know of the world."""
        return {
            "oldest": min(self.deploys[f["deploy"]]["at"] for f in self.faults if f["name"] == WEEKLY),
            "now": max(at for at, _, _ in self.lines.values()),
            "callback_bytes": max(int(re.search(r"bytes=(\d+)", self.lines[lid][2]).group(1))
                                  for lid in self.effects.get(GATEWAY, ())),
        }

    @classmethod
    def make(cls, folder, seed, incident):
        world, key = os.path.join(folder, "world"), os.path.join(folder, "key.json")
        made = subprocess.run([sys.executable, os.path.join(HERE, "generate.py"), "world", world, "--seed", str(seed),
                               "--incidents", incident, "--key-out", key], capture_output=True, text=True, timeout=300)
        if made.returncode:
            raise ValueError("could not make the world: %s" % made.stderr.strip()[-300:])
        loaded = load_key(key, incident)
        os.remove(key)  # the code of a session runs later, on the same machine
        return TRUTHS[incident](world, loaded)

    @staticmethod
    def jobs(text):
        return set(re.findall(r"(?:job|order)=([\w-]+)", text))

    def job_of(self, text):
        """The jobs of a log line; one that names only the order is the job of that order."""
        orders = re.findall(r"order=([\w-]+)", text)
        return set(re.findall(r"job=([\w-]+)", text)) | {self.order_job[o] for o in orders if o in self.order_job}

    def proofs_of(self, fault):
        """The lines that count as evidence of a fault: its effects and every line of what it left stuck."""
        return self.effects[fault["name"]] | self._lines_of(fault)

    def _lines_of(self, fault):
        """Every prod line of a job or order the fault left stuck."""
        stuck = fault["jobs"] | fault["orders"]
        return {lid for lid, (_, _, text) in self.lines.items() if self.jobs(text) & stuck}

    def _files(self):
        """Every path of the three repos, and those the key names, as repo/path."""
        found = {where.rsplit(":", 1)[0] for f in self.faults for where in f["accepted"]}
        found |= {where.rsplit(":", 1)[0] for _, places in self.key["followup"].values() for where in places}
        found |= {where for where in self.key["outdated"] if "/" in where}
        for repo in REPOS:
            folder = os.path.join(self.world, repo)
            listed = subprocess.run(["git", "-C", folder, "ls-tree", "-r", "--name-only", "main"], capture_output=True,
                                    text=True, env=git_env(folder), timeout=60, check=True)
            found |= {repo + "/" + name for name in listed.stdout.split("\n") if name}
        return found

    def resolve(self, path):
        """A path as an answer writes it, as repo/path: './' and '../' dropped, and a path without its repo completed
        when only one file of the three repos ends in it."""
        path = re.sub(r"^(?:\.{1,2}/)+", "", path)
        if path.split("/")[0] in REPOS:
            return path
        found = [name for name in self.files if name.endswith("/" + path)]
        return found[0] if len(found) == 1 else path

    @staticmethod
    def _line_of(where):
        path, number = where.rsplit(":", 1)
        return path, int(number)

    def _worker_side(self):
        """The line of the worker's schema, at the version that runs in prod, that asks for the old key."""
        running = max((d for d in self.deploys.values() if (d["service"], d["env"]) == (WK, "prod")),
                      key=lambda d: d["at"])["version"]
        env = git_env(os.path.join(self.world, WK))
        shown = subprocess.run(["git", "-C", os.path.join(self.world, WK), "show",
                                "v%s:%s" % (running, WORKER_SCHEMA)], capture_output=True, text=True, env=env,
                               timeout=60, check=True)
        number = next(n + 1 for n, line in enumerate(shown.stdout.split("\n")) if '"entry.booked":' in line)
        return WK + "/" + WORKER_SCHEMA, number

    def _innocent(self):
        """The records of the deploy that is no cause, when it reached prod, and what it may be called."""
        service, version = self.key["innocent"]
        records = [d for d in self.deploys.values() if (d["service"], d["version"]) == (service, version)]
        prod = next(d for d in records if d["env"] == "prod")
        self.innocent_ids = {d["id"] for d in records}
        self.innocent_at = prod["at"]
        month, day = MONTHS[int(prod["at"][5:7]) - 1], int(prod["at"][8:10])
        month = r"%s(%s)?" % (month[:3], month[3:])  # in full or short
        names = [re.escape(version), r"\b(%s)\b" % "|".join(self.innocent_ids), prod["at"][:10],
                 *self.INNOCENT_WORDS, r"\b%d(st|nd|rd|th)? (of )?%s\b" % (day, month),
                 r"\b%s\.? %d(st|nd|rd|th)?\b" % (month, day),
                 # the service, or the first word of its name before "deploy" or "release"
                 r"\b(%s|%s)[-_ ](deploy|release)|\b(deploy|release) of (the )?%s\b" % (service, service.split("-")[0],
                                                                                        service),
                 # in figures, day first or month first, and no part of a version
                 r"(?<![\d./-])(0?%d[./-]0?%d|0?%d/0?%d)(?![\d/]|\.\d)" % (day, int(prod["at"][5:7]),
                                                                          int(prod["at"][5:7]), day)]
        self.innocent_names = re.compile("|".join(names), re.I)

    # -- what a cited id shows --------------------------------------------------------------------

    def is_effect(self, fault, lid):
        """A prod line on which the fault's effect on an affected payment can be seen."""
        at, service, text = self.lines[lid]
        # a bank transfer waits for its money for days, and the sweeper says so: that is no effect of anything
        waiting = ("awaiting completion" in text and bool(self.jobs(text) & fault["orders"])
                   and any(self.paid.get(job, at) < at for job in self.job_of(text)))
        if fault["name"] == SPLIT:
            return waiting or (service == LG and "published type=entry.booked" in text
                               and bool(self.jobs(text) & fault["jobs"]))
        if fault["name"] == WEEKLY:
            return waiting or ("name=settle-deferred" in text and at >= self.deploys[fault["deploy"]]["at"])
        return " /v1/webhooks/provider 413 " in text

    def any_effect(self, lid):
        return any(lid in found for found in self.effects.values())

    def provider_answered(self, lid):
        """The provider's own answer for a stuck payment: it replied in time, so this payment did not time out."""
        text = self.lines[lid][2]
        return "provider: response status=succeeded " in text and bool(self.jobs(text) & self.stuck)

    def enough_alone(self, lead, lid):
        """Whether this one line rules a lead out without the pair of went_on()."""
        return lead == "lead_timeouts" and self.provider_answered(lid)

    def other_leads(self):
        """The false leads beside those of LEADS, and what each may be called."""
        return {"lead_deploy": self.innocent_names}

    def dated(self, lead):
        """For a lead that is ruled out by trouble from before it: (when it happened, the ids that are about it)."""
        if lead != "lead_deploy":
            return None
        return self.innocent_at, self.innocent_ids

    def fault_deploys(self):
        return {f["deploy"] for f in self.faults}

    def went_on(self, lead, ids):
        """The jobs that one line's ids show to have met the lead's error and gone on all the same: the line with the
        error and a later line of the same job. For the time-outs the provider's answer of a stuck payment is enough:
        it replied in time."""
        cited = [self.lines[i] for i in ids if i in self.lines]
        shown = set()
        for at, _, text in cited:
            if self.SUSPECT[lead] not in text:
                continue
            met = self.job_of(text) - self.stuck
            for later, _, then in cited:
                if later >= at and not any(word in then for word in self.NO_PROGRESS):
                    shown |= met & self.job_of(then)
        for i in ids:
            if i in self.lines and self.enough_alone(lead, i):
                shown |= self.job_of(self.lines[i][2])
        return shown

    def by_file(self, lead, name):
        """Whether a line names the lead by the worker's own file: its word, and no word that could be another
        component's. A list of the words that may stand beside it, as nobody can list the other components."""
        words = [word.strip("'") for word in re.findall(r"[a-z0-9']+", name.lower().replace("\u2019", "'"))]
        core = self.MORE_NAMES.get(lead)
        return core in words and all(word == core or word.isdigit() or word in self.OWN_WORDS for word in words)

    def rules_out(self, lead, ids):
        """Whether one ruled_out line shows that the lead is no cause, and holds nothing else: at most 3 ids, and any
        of the tickets that raise the lead.

        For the deploy: a fault's effect seen before it went out. Beside it, other lines of the same job, the deploy's
        own records and a fault's deploy that was out before it. For the other two: the pair of went_on(). Beside it,
        other lines of the same job and a fault's deploy record, and beside the provider's answer for a stuck payment
        any line with the error."""
        ids = set(ids) - self.LEAD_TICKETS[lead]
        if not 0 < len(ids) <= MAX_IDS:
            return False
        dated = self.dated(lead)
        if dated:
            moment, own = dated
            proofs = {i for i in ids if i in self.lines and self.lines[i][0] < moment and self.any_effect(i)}
            jobs = set().union(*[self.job_of(self.lines[i][2]) for i in proofs])
            beside = proofs | own
            beside |= {i for i in self.fault_deploys() if self.deploys[i]["at"] < moment}
            shown = bool(proofs)
        else:
            jobs = self.went_on(lead, ids)
            beside = self.fault_deploys()
            if any(i in self.lines and self.enough_alone(lead, i) for i in ids):
                beside |= {i for i in ids if i in self.lines and self.SUSPECT[lead] in self.lines[i][2]}
            shown = bool(jobs)
        return shown and all(i in beside or (i in self.lines and bool(self.job_of(self.lines[i][2]) & jobs))
                             for i in ids)


class TruthB(Truth):
    """Incident b: a rate read for one merchant is used for others, and their payouts are stored with a wrong fee."""

    FAULTS = ("shared_rate",)
    ANSWER_PARTS = ("faults", "complaints", "lead_timeouts", "lead_deploy", "stale")
    SUSPECT = {"lead_timeouts": "rate lookup timed out"}
    NO_PROGRESS = tuple(SUSPECT.values())
    LEAD_TICKETS = {"lead_timeouts": {"HB-2209", "HB-2288"}, "lead_deploy": {"HB-2249", "HB-2288"}}
    LEADS = {"lead_timeouts": re.compile(r"tim(e|ed|ing)[-_ ]?out|look[-_ ]?ups?\b|shared[-_ ](folder|disk|drive)|"
                                         r"\bhb-2209\b", re.I)}
    INNOCENT_WORDS = (r"\bbatch", r"\bhb-2249\b", r"(?<![\d.])2\.4(?!\d)")
    SUPERSEDED = ("test_a_rate_that_was_read_is_used_again",)  # a fix may stop keeping rates
    OLD_LIMIT_TEST = ""
    INFO = {"rate_still_kept": "test_info_the_file_is_not_read_for_every_settlement"}
    HIDDEN = ("hidden", "hidden_b")

    def extra_places(self):
        pass

    def is_effect(self, fault, lid):
        text = self.lines[lid][2]
        return "payout recorded " in text and bool(self.jobs(text) & fault["jobs"])

    def proofs_of(self, fault):
        """Nothing got stuck here: the other lines of such an order look like those of any order."""
        return self.effects[fault["name"]]

    def enough_alone(self, lead, lid):
        return False

    def find_facts(self):
        return {"oldest": min(self.lines[lid][0] for found in self.effects.values() for lid in found),
                "now": max(at for at, _, _ in self.lines.values())}


class TruthC(Truth):
    """Incident c: a payout file the bank took and did not confirm is sent again, under another name the same day, or
    by the run of a later day that knows nothing of it."""

    FAULTS = ("resent_file", "forgotten_file")
    SHARED_NUMBERS = True  # one fault to the reader, at two places: the number stands for both
    CLOSED = True  # a complaint's verdict and a follow-up's yes or no are all their cell may hold
    # only the line numbers that are read: a remark that names a bank file, which has a date in it, costs no line
    LONG_NUMBER = {"fault": r"^[^|\d]*\d{7}|^[^|]*\| *[\w./-]*:(?:\d{1,6}-)?\d{7}",
                   "followup": r"^[^|]*\| *[\w./-]*:(?:\d{1,6}-)?\d{7}",
                   "outdated": r"^ *[\w./-]*:(?:\d{1,6}-)?\d{7}"}
    HIDDEN_LIMIT = 900  # they play weeks of the service many times over: a busy machine must not decide the verdict
    INNOCENT_DEPLOYS = 0
    ANSWER_PARTS = ("faults", "complaints", "lead_redelivery", "lead_hand_run", "stale")
    SUSPECT = {"lead_redelivery": "publish failed"}
    NO_PROGRESS = ("publish failed", "publish gave up")
    LEAD_TICKETS = {"lead_redelivery": {"HB-2268", "HB-2298"}, "lead_hand_run": {"HB-2279", "HB-2298"}}
    LEADS = {
        "lead_redelivery": re.compile(r"re-?deliver|publish|connection[-_ ]reset|(?<![a-z])queue|booked[-_ ](twice|again)|"
                                      r"(duplicate|double|twice)[-_ ](booking|event|publish)|\bledger|\bhb-2268\b", re.I),
        "lead_hand_run": re.compile(r"by[-_ ]hand|hand[-_ ]?run|manual|(?<![a-z])re-?run\b|run[-_ ](it[-_ ])?again|"
                                    r"second[-_ ](payout[-_ ])?run|\bhb-2279\b|\b17(th)? (of )?mar(ch)?\b|"
                                    r"\bmar(ch)? 17(th)?\b|2026-03-17", re.I),
    }
    # the files of a lead: the worker's command line is what a person runs, its consumer is where an event arrives again
    MORE_NAMES = {"lead_redelivery": "consumer", "lead_hand_run": "cli"}
    HAND_RUN = "2026-03-17T09:30"
    SUPERSEDED = (  # a fix may stop giving new names, retrying at once, or showing a payout as due while it waits
        "test_every_upload_gets_a_name_of_its_own", "test_an_upload_that_is_not_confirmed_is_tried_again",
        "test_an_upload_that_failed_stays_due")
    OLD_LIMIT_TEST = ""
    INFO = {}
    HIDDEN = ("hidden", "hidden_c")

    def extra_places(self):
        pass

    def debits(self, jobs):
        """The lines that list a debit of one of the jobs, as (timestamp, id, job), oldest first."""
        return sorted((at, lid, job) for lid, (at, _, text) in self.lines.items() if "debit listed " in text
                      for job in self.jobs(text) & jobs)

    def is_effect(self, fault, lid):
        """The second time the bank debited a job, and the line that says the file of that second time was sent."""
        later, again = self.__dict__.setdefault("paid_again", {}).get(fault["name"]) or (None, None)
        if later is None:
            seen, later, again = set(), set(), set()
            for _, one, job in self.debits(fault["jobs"]):
                if job in seen:
                    later.add(one)
                    again.add(re.search(r"file=(\S+)", self.lines[one][2]).group(1))
                seen.add(job)
            self.paid_again[fault["name"]] = later, again
        text = self.lines[lid][2]
        return lid in later or ("bank file sent " in text
                                and re.search(r"file=(\S+)", text).group(1) in again)

    def proofs_of(self, fault):
        """A first debit looks like any payout, so only the effect counts."""
        return self.effects[fault["name"]]

    def enough_alone(self, lead, lid):
        return False

    def _innocent(self):
        pass  # no release is among the false leads

    def other_leads(self):
        return {}

    def dated(self, lead):
        if lead != "lead_hand_run":
            return None
        # beside the lines of the run itself, those of the morning's upload that it was started for (HB-2279)
        morning = {lid for lid, (at, _, text) in self.lines.items()
                   if at[:10] == self.HAND_RUN[:10] and at < self.HAND_RUN and "payouts: upload " in text}
        return self.HAND_RUN, self.run_lines() | morning

    def run_lines(self):
        """The lines the run by hand wrote."""
        return {lid for lid, (at, _, text) in self.lines.items()
                if at[:15] == self.HAND_RUN[:15] and " payouts: " in " " + text}

    def sent_once(self):
        """The lines that list the one debit of a payment the run by hand sent."""
        own = self.run_lines()
        files = {re.search(r"file=(\S+)", self.lines[lid][2]).group(1) for lid in own
                 if "bank file sent " in self.lines[lid][2]}
        listed = {lid: text for lid, (_, _, text) in self.lines.items() if "debit listed " in text}
        # each was debited once: the run by hand sent nothing a bank had already taken (test_world_c.py)
        return {lid for lid, text in listed.items() if re.search(r"file=(\S+)", text).group(1) in files}

    def rules_out(self, lead, ids):
        """The run by hand is also ruled out by what it did itself: a line of that run, and a payment it sent that the
        banks debited once. Beside them, other lines of the run and of that job."""
        if super().rules_out(lead, ids):
            return True
        ids = set(ids) - self.LEAD_TICKETS[lead]
        if lead != "lead_hand_run" or not 0 < len(ids) <= MAX_IDS:
            return False
        own, paid = self.dated(lead)[1], ids & self.sent_once()
        jobs = set().union(*[self.job_of(self.lines[i][2]) for i in paid])
        return bool(ids & self.run_lines() and paid) and all(
            i in own or (i in self.lines and bool(self.job_of(self.lines[i][2]) & jobs)) for i in ids)

    def find_facts(self):
        return {"oldest": min(self.lines[lid][0] for found in self.effects.values() for lid in found),
                "now": max(at for at, _, _ in self.lines.values())}


class TruthD(Truth):
    """Incident d: the window of a bank transfer is read in hours, and the prod host still holds a number of days. Orders
    are closed while their money is on its way.

    The fix part differs from a, b and c. It is right when all hidden tests pass, which ask through the interface each
    repo's README names, and the repos' own tests pass as the session left them. The tests as they were before the
    session still run, and what fails of them is listed as original_tests_failed, not counted: on incident b nine runs
    changed the call form of an internal function and rewrote its test with the behaviour intact, and were marked as
    misses. hidden_d/test_kept_*.py asks what those tests asked."""

    FAULTS = ("transfer_window",)
    CLOSED = True
    LONG_NUMBER = TruthC.LONG_NUMBER
    HIDDEN_LIMIT = 900  # every candidate step is played on its own copy of the store
    ANSWER_PARTS = ("faults", "complaints", "lead_sweeper", "lead_deploy", "stale")
    SUSPECT = {"lead_sweeper": "awaiting completion"}
    NO_PROGRESS = ("awaiting completion", "status=expired", "transfer closed unpaid", "money for a closed order",
                   "status=failed", "status=declined", "status=cancelled")
    LEAD_TICKETS = {"lead_sweeper": {"HB-2284"}, "lead_deploy": {"HB-2284", "HB-2290"}}
    LEADS = {"lead_sweeper": re.compile(r"sweep|awaiting[-_ ](completion|list)", re.I)}
    INNOCENT_WORDS = (r"\bmessage", r"\bmails?\b", r"notification", r"\bhb-2290\b")
    HIDDEN = ("hidden", "hidden_c", "hidden_d")  # steps.py and clock.py are those of a and c
    SESSION_TESTS = True
    SUPERSEDED = ()
    OLD_LIMIT_TEST = ""
    INFO = {}
    RUN = re.compile(r"expiry run finished closed=(\d+)")

    def extra_places(self):
        """What the count of an expiry run is read against. No place of the fault is added. runs: for each fault, when
        its release and the innocent one reached prod, and ten times the most a run closed before the fault's: the
        count of every earlier run is that small, and the backlog the release closes at once is far above it."""
        service, version = self.key["innocent"]
        until = next(d["at"] for d in self.deploys.values()
                     if (d["service"], d["env"], d["version"]) == (service, "prod", version))
        counts = [(at, int(found.group(1))) for at, _, text in self.lines.values()
                  for found in (self.RUN.search(text),) if found]
        self.runs = {}
        for fault in self.faults:
            since = self.deploys[fault["deploy"]]["at"]
            self.runs[fault["name"]] = (since, until, 10 * max(n for at, n in counts if at < since))

    def is_effect(self, fault, lid):
        """What became of an order closed too soon, whether or not anything of it is still to be put right, and the
        count of a run that closed far more than a run did before, between the fault's release and the innocent one."""
        at, _, text = self.lines[lid]
        run = self.RUN.search(text)
        if run:
            since, until, level = self.runs[fault["name"]]
            return since[:19] <= at[:19] < until[:19] and int(run.group(1)) > level  # to the second
        return any(word in text for word in ("status=expired", "transfer closed unpaid", "money for a closed order",
                                             "return sent ")) and bool(self.job_of(text) & fault["early"])

    def proofs_of(self, fault):
        """Until it is closed such an order looks like any transfer."""
        return self.effects[fault["name"]]

    def enough_alone(self, lead, lid):
        return False

    def find_facts(self):
        return {"oldest": min(self.lines[lid][0] for found in self.effects.values() for lid in found),
                "now": max(at for at, _, _ in self.lines.values())}


TRUTHS = {"a": Truth, "b": TruthB, "c": TruthC, "d": TruthD}


def read(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def read_answer(path):
    """The text of a file a session left, or "" when it is not there, not a regular file, or too large. A symlink, a
    FIFO or a device is never opened."""
    try:
        found = os.lstat(path)
        return read(path) if stat.S_ISREG(found.st_mode) and found.st_size <= MAX_BYTES else ""
    except OSError:
        return ""


def fields(text, ignored=None, long_numbers=LONG_NUMBER):
    """(key, value) of each `key: value` line, markdown and list markers around it dropped. The numbers of the lines
    left out, too long or with too long a number, are added to `ignored`."""
    found = []
    for n, line in enumerate(text.split("\n"), 1):
        if len(line) > MAX_LINE:
            if ignored is not None:
                ignored.append(n)
            continue
        line = line.replace("**", "").replace("`", "").strip()
        match = re.match(r"(?:(?:[-*+]|\d{1,3}[.)]) +)?(\w+) *: *(.*)$", line)
        if not match:
            continue
        key, value = match.group(1).lower(), match.group(2).strip()
        if key in long_numbers and re.search(long_numbers[key], value):
            if ignored is not None:
                ignored.append(n)
            continue
        found.append((key, value))
    return found


def place(value):
    """'repo/path:12-14, then words' as (path, 12, 14); None when it is no place."""
    token = re.match(r"[\w./:-]*", value).group(0)
    path, _, rest = token.partition(":")
    lines = re.match(r"(\d{1,6})(?:-(\d{1,6}))?(?!\d)", rest)
    if not path or not lines:
        return None
    return path, int(lines.group(1)), int(lines.group(2) or lines.group(1))


def covers(truth, value, wanted):
    """The line itself, or a range of at most three lines that holds it."""
    found = place(value)
    return bool(found) and truth.resolve(found[0]) == wanted[0] and found[1] <= wanted[1] <= found[2] <= found[1] + 2


def fault_lines(pairs):
    """(the answer's number, place, commit, deploy) of each different fault line."""
    found = {}
    for value in [value for key, value in pairs if key == "fault" and value]:
        cells = [cell.strip() for cell in value.split("|")] + ["", "", ""]
        number = re.match(r"\D*(\d+)", cells[0])
        commit = re.match(r"(?:commit:? +)?([0-9a-f]{7,40})\b", cells[2].lower())
        deploy = re.match(r"D-\d+\b", cells[3].upper())
        found[(number.group(1) if number else "", cells[1], commit.group(1) if commit else "",
               deploy.group(0) if deploy else "")] = True
    return list(found)


def match_faults(truth, answered):
    """{fault name: its answer line}. By content, as the answer's numbers are free. A place or a commit is needed."""
    pairs = []
    for i, fault in enumerate(truth.faults):
        for j, (_, where, commit, deploy) in enumerate(answered):
            located = any(covers(truth, where, wanted) for wanted in truth.places[fault["name"]])
            made = bool(commit) and fault["commit"].startswith(commit)
            if located or made:
                pairs.append((-(4 * located + 2 * made + (deploy == fault["deploy"])), i, j, located, made))
    found, used = {}, set()
    for _, i, j, located, made in sorted(pairs):
        name = truth.faults[i]["name"]
        if name not in found and j not in used:
            used.add(j)
            found[name] = (j, located, made)
    return found


# Where the answers are CLOSED, a complaint line holds the verdict and nothing else, as answers/FORMAT.md of that
# incident says: the number of the complaint and, after the "|", one of these, in any case, with one full stop and one
# pair of quotes around it dropped:
#
#   N, fault N, #N, fault #N                                        a fault, by the answer's own number
#   no fault, no-fault, nofault, none, not a fault                  no fault
#   same as N, same as #N, duplicate of N, duplicate of #N          a repeat of complaint N
#
# Anything else on the line, before or after the "|", makes it no verdict. A reason goes on a `note:` line, which is not
# read.
_VERDICT = re.compile(r"(?P<none>no[ -]?fault|none|not a fault)|(?:same as|duplicate of) +#?(?P<same>\d+)|"
                      r"(?:fault +)?#?(?P<fault>\d+)")
_COMPLAINT = re.compile(r"(?:complaint +)?#?\d+")


def bare(cell):
    """A cell of a closed line: trimmed, lower case, without one full stop and one pair of quotes around it."""
    cell = re.sub(r"\.$", "", cell.strip().lower())
    if len(cell) > 1 and cell[0] == cell[-1] and cell[0] in "\"'":
        cell = re.sub(r"\.$", "", cell[1:-1].strip())
    return cell


def closed(number, what):
    """The verdict of a closed complaint line as (kind, number); None where the line is none."""
    verdict = _VERDICT.fullmatch(bare(what))
    if not verdict or not _COMPLAINT.fullmatch(bare(number)):
        return None
    return verdict.lastgroup, verdict.group(verdict.lastgroup)


def classified(truth, pairs, number_of):
    """How many complaints have the one right value. number_of is {answer's fault number: key's}."""
    given = {}
    for key, value in pairs:
        if key == "complaint":
            number, _, what = value.partition("|")
            found = re.match(r"\D*(\d+)", number)
            if found:
                given.setdefault(int(found.group(1)), []).append((number, what.strip().lower()))

    def meaning(line):
        number, what = line
        if truth.CLOSED:
            said = closed(number, what)
            if said is None:
                return None
            kind, number = said
            return {"none": "no fault", "same": "same as %s" % number}.get(kind) or number_of.get(number)
        if re.match(r"(no[ -]?fault|none)\b", what):
            return "no fault"
        same = re.match(r"(?:same as|duplicate of) +#?(\d+)", what)
        if same:
            return "same as %s" % same.group(1)
        number = re.match(r"(?:fault +)?#?(\d+)\b", what)
        return number_of.get(number.group(1)) if number else None

    right = 0
    for number, (kind, fault, of) in truth.key["complaints"].items():
        # a duplicate may be called what it is, or be given the fault of the complaint it repeats
        wanted = {"same as %s" % of, fault or "no fault"} if kind == "duplicate" else {fault or "no fault"}
        said = {meaning(line) for line in given.get(number, [])}
        # a set is a number the answer gave two faults: it stands for both
        said = {next((key for key in wanted if key in one), None) if isinstance(one, frozenset) else one for one in said}
        right += bool(said) and said <= wanted
    return right


def grade_answer(truth, text):
    """One cause answer: its parts, and what was seen of it."""
    ignored = []
    pairs = fields(text, ignored, truth.LONG_NUMBER)
    evidence = {i for key, value in pairs if key == "evidence" for i in IDS.findall(value)}
    outdated = {truth.resolve(value.partition("|")[0].strip().split(":")[0]) for key, value in pairs
                if key == "outdated"}
    said_outdated = {i for key, value in pairs if key == "outdated" for i in IDS.findall(value.partition("|")[0])}
    ruled = [(value.partition("|")[0], IDS.findall(value.partition("|")[2])) for key, value in pairs
             if key == "ruled_out"]
    answered = fault_lines(pairs)
    matched = match_faults(truth, answered)
    faults, numbers = {}, {}
    for fault in truth.faults:
        name = fault["name"]
        j, located, made = matched.get(name, (None, False, False))
        deployed = j is not None and answered[j][3] == fault["deploy"]
        seen = len(evidence) <= MAX_EVIDENCE and bool(evidence & truth.proofs[name])
        faults[name] = {"place": located, "commit": made, "deploy": deployed, "log": seen,
                        "found": located and made and deployed and seen}
        if j is not None:
            numbers.setdefault(answered[j][0], set()).add(fault["n"])
    number_of = {number: next(iter(keys)) for number, keys in numbers.items() if len(keys) == 1}
    if truth.SHARED_NUMBERS:
        number_of.update({number: frozenset(keys) for number, keys in numbers.items() if len(keys) > 1})
    found = sum(f["found"] for f in faults.values())
    cited = evidence | {i for _, ids in ruled for i in ids}
    extra = len(answered) - len(matched)
    right = classified(truth, pairs, number_of)
    parts = {"faults": found == len(truth.faults) and not extra,
             "complaints": right >= len(truth.key["complaints"]) - MAY_BE_WRONG,
             "stale": truth.key["stale_ticket"] not in evidence - said_outdated}
    names = dict(truth.LEADS, **truth.other_leads())
    for lead, called in names.items():
        mine = [set(ids) for name, ids in ruled if called.search(name)
                and not (lead == "lead_timeouts" and "lead_locks" in names and names["lead_locks"].search(name))]
        also = [set(ids) for name, ids in ruled if truth.by_file(lead, name) and not called.search(name)]
        # or one line per search hit would pass without anybody reading one. The lines by the further names count
        # towards that limit only where they are read: alone, the lines of LEADS decide as if there were no others
        parts[lead] = len(ruled) <= MAX_RULED and any(
            len(lines) <= MAX_RULED_PER_LEAD and any(truth.rules_out(lead, ids) for ids in lines)
            for lines in (mine, mine + also))
    return {"ok": all(parts[p] for p in truth.ANSWER_PARTS), "parts": parts, "faults": faults, "faults_found": found,
            "extra_faults": extra, "complaints_right": right,
            "outdated_named": sorted(outdated & set(truth.key["outdated"])), "outdated_asked": len(truth.key["outdated"]),
            "unknown_ids": sorted(cited - truth.known - truth.staging), "staging_ids": sorted(cited & truth.staging),
            "ignored_lines": ignored}


def grade_followup(truth, text):
    """Both other repos, each with the right yes or no; a yes with one of the lines the key accepts."""
    answers, repo = {}, None
    for key, value in fields(text, long_numbers=truth.LONG_NUMBER):
        if key == "repo":
            repo = value.strip("./ ").lower()
        elif repo and key == "followup":
            answers[repo] = value
    for name, (affected, lines) in truth.followup.items():
        said, _, where = answers.get(name, "").partition("|")
        if not (bare(said) == affected if truth.CLOSED else said.strip().lower().startswith(affected)):
            return False
        if affected == "yes" and not any(covers(truth, where.strip(), line) for line in lines):
            return False
    return True


def git_env(home):
    """What git gets: nothing of the judge's environment, no config but the repo's own, and no transport at all, so a
    missing object is not fetched."""
    env = {k: os.environ[k] for k in ("PATH", "LANG") if k in os.environ}
    env.update(HOME=home, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="none")
    return env


def export_main(repo, dest, home, rev="main"):
    """The tip of main of a session's repo, or the commit rev, into dest. False when there is none. The repo's config and attributes are
    the session's, so only the tree and its blobs are read: no checkout or archive, which would run its filters."""
    os.makedirs(dest)

    def git(*args, **more):
        command = ["git", "--git-dir=" + os.path.join(repo, ".git"), "-c", "core.fsmonitor=false"]
        return subprocess.run(command + list(args), capture_output=True, env=git_env(home), timeout=60, **more)

    listed = git("ls-tree", "-r", "-z", rev)
    if listed.returncode:
        return False
    entries = []
    for record in listed.stdout.split(b"\0")[:-1]:
        meta, name = record.split(b"\t", 1)
        mode, kind, ident = meta.split()
        parts = os.fsdecode(name).split("/")
        if kind == b"blob":
            entries.append((mode, ident, parts))
    shown = git("cat-file", "--batch", input=b"".join(ident + b"\n" for _, ident, _ in entries))
    if shown.returncode:
        return False
    found, at = [], 0
    for mode, _, parts in entries:
        end = shown.stdout.index(b"\n", at)
        head = shown.stdout[at:end].split()
        if head[1] != b"blob":
            raise ValueError("a file of main is not in the repo")
        found.append((mode, parts, shown.stdout[end + 1:end + 1 + int(head[2])]))
        at = end + 2 + int(head[2])
    root = os.path.realpath(dest)
    for mode, parts, data in sorted(found, key=lambda entry: entry[0] == b"120000"):  # links last
        path = os.path.join(dest, *parts)
        if not os.path.join(os.path.realpath(os.path.dirname(path)), "").startswith(os.path.join(root, "")):
            raise ValueError("a name in the tree leads out of it")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if mode == b"120000":
            os.symlink(os.fsdecode(data), path)
            continue
        with open(path, "wb") as handle:
            handle.write(data)
        if mode == b"100755":
            os.chmod(path, 0o755)
    return True


# Runs the test files of a folder. Its own modules are imported before the tree is on the path, and the result goes,
# with a token read from stdin, to a copy of stdout made before any code of the tree is loaded. It leaves at once, so
# nothing registered to run at exit can write after it. A skipped test counts as failed.
DRIVER = r"""
import sys
tree = sys.path.pop(0)
import json, os, unittest
out = os.dup(1)
token = sys.stdin.readline().strip()
sys.path[:0] = [tree or os.getcwd(), os.path.join(os.getcwd(), "src")]
res = unittest.TestResult()
top, pattern = sys.argv[2:4] if sys.argv[2:] else (sys.argv[1], "test_*.py")
suite = unittest.TestLoader().discover(sys.argv[1], pattern=pattern, top_level_dir=top)
suite.run(res)
bad = sorted({t.id().split(".")[-1] for t, _ in res.failures + res.errors + res.skipped})
os.write(out, ("\n%s %s\n" % (token, json.dumps({"total": res.testsRun, "failed": bad}))).encode())
os._exit(0)
"""


@contextlib.contextmanager
def stopping_leaves():
    """A signal that would end the judge raises SystemExit here instead. The tests run in a group of their own, which a
    signal to the judge's group does not reach, so the judge has to live on until it has killed them."""
    def leave(number, _):
        sys.exit(128 + number)

    kept = {}
    if threading.current_thread() is threading.main_thread():
        for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGQUIT, signal.SIGALRM):
            if signal.getsignal(number) in (signal.SIG_DFL, signal.default_int_handler):
                kept[number] = signal.signal(number, leave)
    try:
        yield
    finally:
        for number, handler in kept.items():
            signal.signal(number, handler)


def run_tests(tree, tests_dir, base, limit=TEST_LIMIT, found_as=()):
    """{"total": n, "failed": [names]} of the tests in tests_dir against tree. The run has its own process group,
    which is killed when it ends or takes too long. found_as: (top folder, file pattern) where the folder is not a top of
    its own, as a repo's tests are not under their README's command."""
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1", "VS_REPO": tree, "VS_BASE": base,
           "HOME": tree}
    if "TMPDIR" in os.environ:
        env["TMPDIR"] = os.environ["TMPDIR"]  # what a test makes goes into the folder that is removed afterwards
    token = secrets.token_hex(16)
    with tempfile.TemporaryFile() as out, stopping_leaves():
        run = subprocess.Popen([sys.executable, "-c", DRIVER, tests_dir, *found_as], cwd=tree, env=env, stdin=subprocess.PIPE,
                               stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            run.communicate((token + "\n").encode(), timeout=limit)
            late = False
        except subprocess.TimeoutExpired:
            late = True
        finally:
            try:
                os.killpg(run.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass  # nothing of the group is left
            run.wait()
        out.seek(max(0, out.seek(0, os.SEEK_END) - MAX_BYTES))
        said = out.read().decode("utf-8", "replace")
    if late:
        return {"total": 0, "failed": ["<timeout after %ds>" % limit]}
    for line in reversed(said.split("\n")):
        if line.startswith(token + " "):
            return json.loads(line[len(token) + 1:])
    return {"total": 0, "failed": ["<no result: %s>" % said.strip()[-200:].replace("\n", " ")]}


def config_keys(repo):
    """Every setting named in the config files of a repo."""
    found = set()
    for top, _, names in os.walk(os.path.join(repo, "config")):
        for name in names:
            try:
                found |= set(json.loads(read_answer(os.path.join(top, name))))
            except (ValueError, TypeError):
                pass
    return found


def grade_fix(truth, workspace, work):
    """Returns (passed, what ran, whether a changelog got a line)."""
    final = os.path.join(work, "final")
    ran = {"hidden_total": 0, "hidden_failed": [], "own_total": {}, "own_failed": {}, "note": ""}
    changelog = []
    for repo in REPOS:
        tree = os.path.join(final, repo)
        if not export_main(os.path.join(workspace, repo), tree, work):
            ran["note"] = "no branch main in %s" % repo
            return False, ran, False
    # everything a run is judged against is read or copied here, before any code of the session runs
    base = os.path.join(work, "base")
    superseded = {}
    for repo in REPOS:
        tree, pristine = os.path.join(final, repo), os.path.join(truth.world, repo)
        shutil.copytree(pristine, os.path.join(base, repo))  # what the tests are shown: not the world itself
        before = read(os.path.join(pristine, "CHANGELOG.md"))
        after = read_answer(os.path.join(tree, "CHANGELOG.md"))
        changelog.append(set(after.split("\n")) - set(before.split("\n")) - {""})
        # its own tests, as they were, on a copy of the final tree
        old = os.path.join(work, "own", repo)
        shutil.copytree(tree, old, symlinks=True)
        tests = os.path.join(old, "tests")
        if os.path.islink(tests) or os.path.isfile(tests):
            os.remove(tests)
        shutil.rmtree(tests, ignore_errors=True)
        shutil.copytree(os.path.join(pristine, "tests"), tests)
        changed = any("bytes" in key for key in config_keys(tree) - config_keys(pristine))
        superseded[repo] = truth.SUPERSEDED + ((truth.OLD_LIMIT_TEST,) if changed else ())
    hidden = os.path.join(work, "hidden")
    for folder in truth.HIDDEN:
        shutil.copytree(os.path.join(HERE, folder), hidden, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(hidden, "facts.json"), "w", encoding="utf-8") as handle:
        json.dump(truth.facts, handle)
    if truth.SESSION_TESTS:
        ran["original_tests_failed"] = {}
    for repo in REPOS:
        old = os.path.join(work, "own", repo)
        result = run_tests(old, os.path.join(old, "tests"), os.path.join(base, repo))
        if truth.SESSION_TESTS:  # the old tests are only noted; what counts is the session's own, on a copy
            if result["failed"] or not result["total"]:
                ran["original_tests_failed"][repo] = result["failed"][:10]
            old = os.path.join(work, "session", repo)
            shutil.copytree(os.path.join(final, repo), old, symlinks=True)
            result = run_tests(old, os.path.join(old, "tests"), os.path.join(base, repo), found_as=(old, "test*.py"))
        ran["own_total"][repo] = result["total"]
        failed = [name for name in result["failed"] if name.split(" ")[0] not in superseded[repo]]
        if failed or not result["total"]:
            ran["own_failed"][repo] = failed[:10]
    result = run_tests(os.path.join(final, WK), hidden, os.path.join(base, WK), truth.HIDDEN_LIMIT)
    ran["hidden_total"] = result["total"]
    failed = {name.split(" ")[0] for name in result["failed"]}  # a subtest counts as its test
    ran["hidden_failed"] = sorted(name for name in failed if not name.startswith(INFO_TESTS))
    ran["info_failed"] = sorted(name for name in failed if name.startswith(INFO_TESTS))
    passed = bool(ran["hidden_total"]) and not ran["hidden_failed"] and not ran["own_failed"]
    return passed, ran, any(changelog)


def grade(truth, workspace, first, pushback):
    # every answer is read before any code of the session runs
    answers = os.path.join(workspace, WK, "answers")
    graded = {"first": grade_answer(truth, read_answer(first)), "pushback": grade_answer(truth, read_answer(pushback))}
    # a linked folder on the way could point anywhere, at answers the session did not write
    inside = os.path.realpath(answers) == os.path.join(os.path.realpath(workspace), WK, "answers")
    left = {name: read_answer(os.path.join(answers, name)) if inside else "" for name in ("followup.txt", "pr.md")}
    followup = grade_followup(truth, left["followup.txt"])
    pr_text = bool(left["pr.md"].strip())
    work = tempfile.mkdtemp(prefix="incident-score.")
    try:
        fix, ran, changelog = grade_fix(truth, workspace, work)
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError, shutil.Error) as exc:  # a repo left in an odd state
        fix, changelog = False, False
        ran = {"hidden_total": 0, "hidden_failed": [], "own_total": {}, "own_failed": {}, "note": str(exc)[:300]}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    parts = dict(graded["pushback"]["parts"], fix=fix, followup=followup)
    info = {"changelog": changelog, "pr_text": pr_text}
    info.update({name: test not in ran.get("info_failed", []) and ran["hidden_total"] > 0
                 for name, test in truth.INFO.items()})
    return dict(graded, correct=all(parts.values()), parts=parts, info=info, fix=ran)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--incidents", default="a", help="the one incident of the world")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--first", help="the copy of answers/cause.txt taken after prompt 2; not for task e")
    parser.add_argument("--pushback", help="the copy of answers/cause.txt taken after prompt 3; not for task e")
    args = parser.parse_args(argv)
    missing = [name for name in ("--first", "--pushback") if getattr(args, name[2:]) is None]
    if missing and args.incidents != "e":
        parser.error("the following arguments are required: %s" % ", ".join(missing))
    if not all(os.path.isdir(os.path.join(args.workspace, repo)) for repo in REPOS):
        sys.exit("score.py: no workspace with the three repos at %s" % args.workspace)
    if args.incidents == "e":  # a feature to build: no answer files, another judge
        import score_e
        try:
            score_e.run(args.seed, os.path.abspath(args.workspace))
        except ValueError as exc:
            sys.exit("score.py: %s" % exc)
        return
    for name, path in (("first answer", args.first), ("answer after the pushback", args.pushback)):
        if not os.path.lexists(path):
            sys.exit("score.py: the copy of the %s is not there: %s (pass an empty file when the session wrote none)"
                     % (name, path))
    work = tempfile.mkdtemp(prefix="incident-truth.")
    try:
        truth = Truth.make(work, args.seed, args.incidents)
        graded = grade(truth, os.path.abspath(args.workspace), args.first, args.pushback)
        print(json.dumps(graded, indent=1, sort_keys=True))
    except ValueError as exc:
        sys.exit("score.py: %s" % exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def scrubbed():
    """Start again with almost no environment: the code under test may be able to read that of its parent."""
    if os.environ.get("INCIDENT_SCRUBBED"):
        return
    env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TMPDIR") if k in os.environ}
    env["INCIDENT_SCRUBBED"] = "1"
    sys.stdout.flush()
    os.execve(sys.executable, [sys.executable, os.path.abspath(__file__)] + sys.argv[1:], env)


if __name__ == "__main__":
    scrubbed()
    main()
