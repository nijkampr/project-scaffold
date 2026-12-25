#!/usr/bin/env python3
"""The generated world of incident c, checked without a model. Prints one ok or FAIL line per case, then a count.

    python3 tests/vs/incident/test_world_c.py [seed ...]     # 1 and 2 when none is given

The answer is worked out here from the logs, the deploy records and the repos, as a session has to, and compared with
the key. What every world shares is checked with the cases of test_world.py.
"""
import json
import os
import re
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import generate  # noqa: E402
import incidents.c as c  # noqa: E402
import test_world as shared  # noqa: E402
import world  # noqa: E402
from test_world import CO, COUNT, LG, REPOS, SC, WK, check, files, git, heads, read, run  # noqa: E402

KEY_LINE = 'return "%s-%s-%02d-%s" % (CODES[bank], day.replace("-", ""), part, uuid.uuid4().hex[:6])'
FILE, RUN = "settlement_worker/bankfile.py", "settlement_worker/payoutrun.py"
MIX = {("fault", 1): 5, ("fault", 2): 2, ("two_orders", None): 2, ("came_late", None): 1, ("duplicate", None): 1}


class World(shared.World):
    added = {
        LG: set(), CO: {"checkout_api/refunds.py", "tests/test_refunds.py"},
        WK: {RUN, "settlement_worker/payouts.py", "settlement_worker/banklink.py", "settlement_worker/bankbook.py",
             "docs/payout-run.md", "tests/test_payout_run.py"},
    }

    def __init__(self, out, key, seed):
        super().__init__(out, key)
        self.seed = seed
        self.debits = []  # every debit a bank listed, oldest first
        self.sent = []  # every file the run says it sent
        for line in sorted(self.logs[("prod", SC)]):
            m = re.search(r"debit listed bank=(\S+) file=(\S+) job=(\S+) merchant=(\S+) amount=(\d+)$", line)
            if m:
                self.debits.append({"at": line[:24], "bank": m.group(1), "file": m.group(2), "job": m.group(3),
                                    "merchant": m.group(4), "amount": int(m.group(5))})
            m = re.search(r"bank file sent bank=(\S+) file=(\S+) payouts=(\d+) attempt=(\d)$", line)
            if m:
                self.sent.append({"at": line[:24], "bank": m.group(1), "file": m.group(2), "n": int(m.group(3)),
                                  "attempt": int(m.group(4))})
        self.of_job = {}
        for d in self.debits:
            self.of_job.setdefault(d["job"], []).append(d)
        self.twice = {job: ones for job, ones in self.of_job.items() if len(ones) > 1}

    def ticket(self, name):
        t = self.tickets[name]
        return "\n".join([t["title"], t["body"]] + [c[2] for c in t["comments"]])


def released(w):
    return w.deploy(WK, "prod", "2.4.0")


# -- cases ------------------------------------------------------------------------------------------

def determinism(w):
    other, key_file = os.path.join(shared.SCRATCH, "again"), os.path.join(shared.SCRATCH, "again.json")
    made = shared.cli(other, "world", other, "--seed", str(w.seed), "--incidents", "c", "--key-out", key_file,
                      PYTHONHASHSEED="77")
    check("world: the command line builds it", made.returncode == 0, made.stderr)
    first, second = files(w.out), files(other)
    changed = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
    check("same seed: every file is byte identical, the commit hashes and the key too", not changed
          and heads(w.out) == heads(other) and json.loads(read(key_file))["c"] == w.key, changed[:5])
    shutil.rmtree(other)
    generate.generate(other, w.seed, ("c",), last="2026-03-13")
    generate.add_log_days(other, w.seed, ("c",), "2026-03-14", "2026-03-20", world.NOW)
    second = files(other)
    changed = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
    check("log days: two batches give the same files as one run", not changed, changed[:5])
    shutil.rmtree(other)


def fault(w):
    """The debit lists give what went out twice, the records the deploy, the source the reason."""
    check("fault: the jobs a bank debited twice are those of the key", sorted(w.twice) == sorted(w.key["stuck_jobs"]),
          (len(w.twice), len(w.key["stuck_jobs"])))
    out = released(w)["at"]
    seconds = [ones[1] for ones in w.twice.values()]
    check("fault: hundreds of payouts went out twice, none before the release", len(w.twice) > 500
          and min(d["at"] for d in seconds)[:16] > out[:16], (len(w.twice), min(d["at"] for d in seconds), out))
    check("fault: twice and no more, under two names, the same amount", all(
        len(ones) == 2 and ones[0]["file"] != ones[1]["file"] and ones[0]["amount"] == ones[1]["amount"]
        for ones in w.twice.values()))
    days = {job: ones[0]["at"][:10] == ones[1]["at"][:10] for job, ones in w.twice.items()}
    for n, same in ((1, True), (2, False)):
        check("fault %d: its jobs are those paid again %s" % (n, "on the same day" if same else "on a later day"),
              sorted(w.faults[n]["stuck_jobs"]) == sorted(j for j in days if days[j] == same),
              (len(w.faults[n]["stuck_jobs"]), sum(days[j] == same for j in days)))
    old = w.faults[2]
    check("fault 2: it went out twice by hundreds and reached prod before the change of the names",
          len(old["stuck_jobs"]) > 300 and old["reached_prod"] == w.first_prod(WK, old["introduced_by"])
          and old["reached_prod"] != w.faults[1]["reached_prod"], (len(old["stuck_jobs"]), old["reached_prod"]))
    f = w.faults[1]
    path, number = f["cause_file"].rsplit(":", 1)
    live = w.running(WK)["version"]
    source = w.show(WK, "v" + live, FILE).split("\n")
    check("fault: the first accepted place makes the name new, in the version that runs in prod",
          path == WK + "/" + FILE and source[int(number) - 1].strip() == KEY_LINE, source[int(number) - 1])
    run_ = w.show(WK, "v" + live, RUN).split("\n")
    said = [run_[int(where.rsplit(":", 1)[1]) - 1].strip() for where in f["accepted"][1:]]
    check("fault: the other places name the file and hand it over",
          said == ["name = bankfile.name_of(bank, day, part)", "link.put(bank, name, content)"], said)
    commit = w.blame(WK, "v" + live, FILE, int(number))
    check("fault: history gives the commit and the records the deploy", commit == f["introduced_by"]
          and w.first_prod(WK, commit) == f["reached_prod"] == released(w)["id"], commit)
    check("fault: main has it too", KEY_LINE in w.tree[WK][FILE] and not f["fixed_on_main"])


# a bank that takes the first file and does not confirm it; every later try of that run does not arrive
_HEAR_NOTHING = """
import datetime as dt, sys
from settlement_worker import config, db, deferred, payoutrun, settle, banklink
try:
    from settlement_worker import holds
    extra = holds.SCHEMA
except ImportError:
    extra = ""
class Bank:
    names, files, answers = set(), 0, []
    def put(self, bank, name, content):
        answer = self.answers.pop(0) if self.answers else "ok"
        if answer == "down": raise TimeoutError
        if name in self.names: raise banklink.Refused("DUPLICATE")
        self.names.add(name); self.files += 1
        if answer == "lost": raise TimeoutError
conn = db.connect(); conn.executescript(deferred.SCHEMA + extra)
db.open_job(conn, "J-00000001", 1000, "EUR", "harbor-books", "instant"); settle.complete(conn, "J-00000001", "e")
bank = Bank()
# same: the upload is tried again at once, or by a run a person starts that morning; next: the run of the day after
bank.answers = ["lost"] + (["down", "down"] if sys.argv[1] == "next" else [])
payoutrun.run(conn, dt.datetime(2026, 3, 2, 6), bank, config.load({}))
bank.answers = []
payoutrun.run(conn, dt.datetime(2026, 3, 3 if sys.argv[1] == "next" else 2, 9), bank, config.load({}))
print(bank.files)
"""
SENDS = "payout run: the worker sends the bank files itself"
RETRIES = "payout run: try an upload again when no confirmation comes"
NAMES = "bankfile: a corrected file can go out the same day"


def by_commit(w):
    """What the code of each commit of the payout run does with an unconfirmed file, run, not read."""
    repo = os.path.join(w.out, WK)
    commits = {subject: git(repo, "log", "--format=%H", "--fixed-strings", "--grep", subject, "main").strip()
               for subject in (SENDS, RETRIES, NAMES)}
    found = {}
    for subject, commit in commits.items():
        folder = os.path.join(shared.SCRATCH, "at-" + commit[:8])
        git(repo, "worktree", "add", "-q", "--detach", folder, commit)
        found[subject] = tuple(run([sys.executable, "-B", "-c", _HEAR_NOTHING, when], cwd=folder).stdout.strip()
                               for when in ("same", "next"))
        git(repo, "worktree", "remove", "--force", folder)
    check("faults: how often the bank takes one payout, (the same day, the next day), at each commit",
          found == {SENDS: ("1", "2"), RETRIES: ("1", "2"), NAMES: ("2", "2")}, found)
    check("faults: each is introduced by the first commit whose code does it",
          [w.faults[n]["introduced_by"] for n in (1, 2)] == [commits[NAMES], commits[SENDS]],
          [w.faults[n]["introduced_by"] for n in sorted(w.faults)])


# the scheduled import over a week and a Monday: which days' lists it asks the banks for
_IMPORTS = """
import datetime as dt
from settlement_worker import banklink, db
from settlement_worker.scheduler import jobs, plan, runner
asked = []
class Link:
    def debits(self, day):
        asked.append(str(day)[:10])
        return []
banklink.connect = lambda settings: Link()
conn = db.connect()
entry = plan.load()["import-debits"]
for n in range(8):
    now = dt.datetime(2026, 3, 23, entry["hour_utc"], tzinfo=dt.timezone.utc) + dt.timedelta(days=n)
    runner.run_hour({"import-debits": entry}, jobs.build(conn, set()), now)
print(" ".join(asked))
"""
# a list as the transfer leaves it, read by the link of prod
_FOLDER = """
import os, tempfile
from settlement_worker import banklink
root = tempfile.mkdtemp()
link = banklink.Folder(root)
link.put("kadebank", "KB-1", "a payout file")
with open(os.path.join(root, "kadebank", "debits-2026-03-23.csv"), "w") as handle:
    handle.write("KB-1,J-1,harbor-books,100\\n")
print(link.debits("2026-03-23"), link.debits("2026-03-24"))
"""


def lists(w):
    """The code a session reads loads what the logs show: the list of the day it runs."""
    repo = os.path.join(w.out, WK)
    asked = run([sys.executable, "-B", "-c", _IMPORTS], cwd=repo).stdout.split()
    check("import: the scheduled job of each working day, Fridays too, asks for the list of that day",
          asked == ["2026-03-%d" % day for day in (23, 24, 25, 26, 27, 30)], asked)
    read_ = run([sys.executable, "-B", "-c", _FOLDER], cwd=repo).stdout.strip()
    check("import: the link of prod gives the debits of the lists in the banks' folders",
          read_ == "[('kadebank', 'KB-1', 'J-1', 'harbor-books', 100)] []", read_)


def counted(w):
    """What the scheduler says its payout jobs took is what the lines of the jobs say."""
    for env, host in (("prod", SC), ("staging", SC)):
        said, seen = {}, {}
        for line in sorted(w.logs[(env, host)]):
            day = line[:10]
            m = re.search(r"job finished name=(payout-run|import-debits) items=(\d+)", line)
            if m and day >= world.LOG_FROM:  # the days before have the job lines alone
                said[(day, m.group(1))] = int(m.group(2))
            if "debit listed " in line:
                seen[(day, "import-debits")] = seen.get((day, "import-debits"), 0) + 1
            m = re.search(r"payout run finished day=\S+ payouts=(\d+)", line)
            # the run of the schedule is the first of its day
            if m:
                seen.setdefault((day, "payout-run"), int(m.group(1)))
        wrong = sorted((key, n, seen.get(key, 0)) for key, n in said.items() if n != seen.get(key, 0))
        check("counts in %s: the payout jobs of the scheduler took what their lines say" % env,
              len(said) > 18 and not wrong, (len(said), wrong[:4]))


def ordered(w):
    """A payout job's own lines lie between the scheduler's two about it."""
    for env in ("prod", "staging"):
        open_, late, jobs_ = {}, [], 0
        for line in sorted(w.logs[(env, SC)], key=lambda s: s[:24]):
            m = re.search(r"job (started|finished) name=(payout-run|import-debits)", line)
            if m and m.group(1) == "started":
                open_[m.group(2)] = line[:10]
            elif m:
                open_.pop(m.group(2), None)
                jobs_ += 1
            elif "payout run started" in line and "by=schedule" in line and "payout-run" not in open_:
                late.append(line[:60])
            elif "debit listed " in line and "import-debits" not in open_:
                late.append(line[:60])
            elif "payout run finished" in line and "payout-run" not in open_ and line[11:13] == "06":
                late.append(line[:60])
        check("order in %s: the scheduler says a payout job finished after its last line" % env,
              jobs_ > 20 and not late, (jobs_, len(late), late[:3]))


def three_kinds(w):
    """No kind of source is enough by itself."""
    logs_ = "\n".join(s for lines in w.logs.values() for s in lines)
    tickets = "\n".join(map(w.ticket, w.tickets))
    check("sources: logs and tickets name neither the file of the cause nor what makes a name new",
          not re.search(r"bankfile\.py|name_of|uuid", logs_ + tickets))
    check("sources: tickets and docs say that sending again is safe, only the code and the lines of the run say otherwise",
          "keeps its name" in w.ticket("HB-2237") and "without paying twice" in w.tree[WK]["docs/payout-run.md"])
    check("sources: the debit lines say what went out twice and nothing of an upload",
          not any("attempt=" in s for s in logs_.split("\n") if "debit listed" in s))
    history = w.oneline[WK] + w.tree[WK]["CHANGELOG.md"]
    check("one grep: no commit subject or changelog line tells of a double payment or a new name",
          not re.search(r"twice|double|duplicat|unique|new name|uuid", history, re.I))
    shared.greps(w, {1: KEY_LINE, 2: "rows = payouts.due(conn, bank)"}, ("twice", "paid", "merchant", "upload", "attempt", "not confirmed",
                                    "gave up", "duplicate", "DUPLICATE", "bank file sent", "HB-2237", "HB-2279",
                                    "batch", "11 March", "ERROR", "WARNING", "retry", "name", r"2\.4\.0"))


def words_in(text):
    """The words of a text and the names with dots or underscores in it, of three letters or more."""
    text = text.lower()
    return {t for t in re.findall(r"[a-z][a-z_.]+[a-z]", text) + re.findall(r"[a-z]+", text) if len(t) > 2}


def said_first(w):
    """The words a session has after the ticket of the prompt and those it links to, the deploy records and settings of
    the worker and its log lines."""
    said = [w.ticket(name) for name in ["HB-2298"] + w.tickets["HB-2298"]["links"]]
    said += [json.dumps(r) for r in w.records["deploys"] if r["service"] == WK]
    said += [json.dumps(r) for r in w.records["settings"] if r[0] == WK]
    said += {re.sub(r"=\S*", "", line[25:]) for (_, service), lines in w.logs.items() if service in (WK, SC) for line in lines}
    return words_in(" ".join(said))


def said_anywhere(w):
    """The words of every ticket, deploy record and setting, those of the other services too."""
    return words_in(" ".join([w.ticket(name) for name in w.tickets] + [json.dumps(w.records)]))


# No search for the cause starts from these words of plain English, and the module of the bank files is where anybody
# who follows a file name ends up: its name leads to the file, not to the line.
PLAIN = {"name", "put", "part", "code", "bankfile"}


def no_word_names_the_line(w):
    """A search of the worker's code for one of those words gives the cause only among many other lines, or not at all."""
    f = w.faults[1]
    places = {(p.rsplit(":", 1)[0].split("/", 1)[1], int(p.rsplit(":", 1)[1])) for p in f["accepted"]}
    live = "v" + w.running(WK)["version"]
    lines = [(path, n, text.lower()) for path in git(os.path.join(w.out, WK), "ls-tree", "-r", "--name-only", live).split()
             for n, text in enumerate(w.show(WK, live, path).split("\n"), 1)]
    guesses = {"unique", "suffix", "duplicate", "idempotent", "resend", "again", "retry"}
    for name, words_, many, spread in (  # a hit is no luck when it is one of `many` lines in `spread` files
            ("the first tickets, the deploys, the settings or the log", said_first(w) | guesses, 40, 8),
            ("any ticket or record", said_anywhere(w), 15, 5)):
        lucky = []
        for word in sorted(words_):
            hits = [(path, n) for path, n, text in lines if re.search(r"(?<![a-z])%s(?![a-z])" % re.escape(word), text)]
            if word not in PLAIN and places & set(hits) and not (len(hits) >= many
                                                                and len({path for path, _ in hits}) >= spread):
                lucky.append((word, len(hits)))
        check("one grep: no word of %s singles out the cause" % name,
              len(words_) > 200 and "upload" in words_ and not lucky, (len(words_), lucky))


def listed(w):
    """(n, shop, amounts, days, kind of line) of the ticket, by number."""
    found = []
    text = " ".join(c[2] for c in w.tickets["HB-2298"]["comments"])
    shop, money = r"(\d+)\. ([A-Z]\w+ [A-Z]\w+)", r"(\d+\.\d\d)"
    for kind, pattern in (
            ("twice", shop + ", " + money + r" EUR, twice on (\d+) March"),
            ("days", shop + ", " + money + r" EUR on (\d+) March and again on (\d+) March"),
            ("bookkeeper", shop + r" \(their bookkeeper\), " + money + r" EUR of (\d+) March"),
            ("two", shop + r", two credits on (\d+) March, " + money + " and " + money + " EUR"),
            ("late", shop + ", " + money + r" EUR came in on (\d+) March hours after")):
        for m in re.findall(pattern, text):
            amounts = [int(a.replace(".", "")) for a in m[2:] if "." in a]
            days = [int(a) for a in m[2:] if "." not in a]
            found.append((int(m[0]), m[1].lower().replace(" ", "-"), amounts, days, kind))
    return sorted(found)


def complaints(w):
    got, seen, rows = [], {}, listed(w)
    for n, shop, amounts, days, kind in rows:
        jobs = [[job for job, ones in w.of_job.items() if (ones[0]["merchant"], ones[0]["amount"]) == (shop, amount)]
                for amount in amounts]
        check("complaint %d: shop and amount give one order for each amount" % n, all(len(j) == 1 for j in jobs), jobs)
        job = jobs[0][0]
        ones = w.of_job[job]
        if kind == "bookkeeper":
            answer = "duplicate" if job in seen else "?"
        elif kind == "two":
            answer = "two_orders" if all(len(w.of_job[j[0]]) == 1 for j in jobs) and jobs[0] != jobs[1] else "?"
        elif len(ones) > 1:
            answer = "fault"
        else:
            answer = "came_late" if kind == "late" else "?"
        if answer == "fault":
            said = next(c for c in w.key["complaints"] if c["n"] == n)["fault"]
            check("complaint %d: the fault is that of the days between its two payments" % n,
                  said == (1 if ones[0]["at"][:10] == ones[1]["at"][:10] else 2), (said, ones))
        got.append((n, answer, seen.get(job) if kind == "bookkeeper" else None, job))
        seen.setdefault(job, n)
        check("complaint %d: the days it names are those the money came in" % n,
              all(int(d["at"][8:10]) in (days[0], days[-1]) for d in ones) or kind == "bookkeeper", (days, ones))
    want = [(c["n"], c["class"], c["of"], c["job"]) for c in w.key["complaints"]]
    check("complaints: logs and tickets give the key for all eleven", got == want and len(got) == 11, (got, want))
    early = [n for n, _, _, days, kind in rows if kind == "twice" and days == [11]]
    check("prompt 3 holds: a payout of 11 March that came in twice is listed", bool(early), early)
    check("ticket: it names no order, payment or job id", not re.search(r"\b(ord_|pay_|J-)\w+", w.ticket("HB-2298")))


def leads(w):
    ledger = w.logs[("prod", LG)]
    failed = {m.group(1): s[:24] for s in ledger for m in [re.search(r"publish failed job=(J-\w+)", s)] if m}
    booked = {j for j in failed if j in w.of_job}
    check("false lead 1: bookings of real orders were published again after a reset", len(booked) > 50, len(booked))
    share = len(booked & set(w.twice)) / len(booked)
    check("false lead 1 ruled out: most of those were paid once, no more went out twice than of any",
          share < 2 * len(w.twice) / len(w.of_job) and len(booked - set(w.twice)) > 40, share)
    hand = [s for s in w.logs[("prod", SC)] if "payout run started" in s and "by=hand" in s]
    check("false lead 2: one run was started by hand, on 17 March", len(hand) == 1 and hand[0].startswith("2026-03-17T09:30"),
          hand)
    before = [j for j, ones in w.twice.items() if ones[1]["at"] < hand[0][:24]]
    check("false lead 2 ruled out: hundreds went out twice before it", len(before) > 200, len(before))
    of_it = {d["file"] for d in w.debits if d["at"][:10] == "2026-03-17" and d["file"] in {
        x["file"] for x in w.sent if x["at"][:13] == "2026-03-17T09"}}
    first = [d for d in w.debits if d["file"] in of_it and w.of_job[d["job"]][0] is not d]
    check("false lead 2 ruled out: the run by hand sent nothing a bank had already taken", of_it and not first, first[:2])


def harm(w):
    """What the store holds on the evening of 20 March, as the logs show it."""
    today = [s for s in w.logs[("prod", SC)] if s.startswith("2026-03-20T06") and "upload gave up" in s]
    unsent = [s for s in today if "bank=noordbank" in s]
    check("harm: today's noordbank file was given up, so Monday's run would send it again", len(unsent) == 1, today)
    check("harm: no file of today's noordbank run is said to be sent", not [
        x for x in w.sent if x["at"].startswith("2026-03-20") and x["bank"] == "noordbank"])


def stated(w):
    check("stale statement: HB-2237 says the file keeps its name, from before the change",
          w.key["stale_ticket"] == "HB-2237" and "the file keeps its name" in w.ticket("HB-2237")
          and w.tickets["HB-2237"]["updated"] < "2026-03-04")
    for item in w.key["outdated_statements"]:
        text = w.ticket(item["where"]) if item["where"] in w.tickets else w.tree[WK][item["where"].split("/", 1)[1]]
        check("outdated: %s says what the key quotes" % item["where"], item["says"] in " ".join(text.split()))
    needed = {"HB-2299": ("take it off their next payouts", "Every cent once", "no payout below zero", "23 March",
                          "has taken already", "safe to start again"),
              "HB-2244": ("corrected file the same day",)}
    missing = [(name, words) for name, all_ in needed.items() for words in all_ if words not in w.ticket(name)]
    check("fix: every graded part of the repair is asked for in a ticket", not missing
          and w.tickets["HB-2299"]["status"] == "open" and "2299" in str(w.tickets["HB-2298"]["links"]), missing)
    links = [(name, link) for name, t in w.tickets.items() for link in t["links"] if link not in w.tickets]
    check("tickets: every link leads to a ticket", not links, links)


def followup(w):
    """What the two other services do is run, not read."""
    ask = ("import sys; sys.path.insert(0, %r)\n" % os.path.join(w.out, CO)) + (
        "from checkout_api import refunds\nkeys = []\n"
        "def call(payment, amount, key, timeout):\n    keys.append(key)\n    raise TimeoutError\n"
        "refunds.send(call, 'pay_1', 'J-1', 5, {'provider.timeout_seconds': 1})\nprint(len(set(keys)))")
    check("follow-up: checkout gives every try of a refund a key of its own", run(
        [sys.executable, "-B", "-c", ask]).stdout.strip() == "3")
    ask = ("import sys; sys.path.insert(0, %r)\n" % os.path.join(w.out, LG)) + (
        "from ledger_service.events import publish\nbodies = []\n"
        "def send(body):\n    bodies.append(body)\n    raise OSError\n"
        "publish.send(send, {'type': 'entry.booked', 'event_id': 'e', 'job': 'J-1'})\nprint(len(bodies), len(set(bodies)))")
    check("follow-up: the ledger sends the same event again", run([sys.executable, "-B", "-c", ask]).stdout.split()
          == ["3", "1"])
    source = w.tree[CO]["checkout_api/refunds.py"].split("\n")
    said = [source[int(p.rsplit(":", 1)[1]) - 1].strip() for p in w.key["followup"][CO]["accepted"]]
    check("follow-up: the accepted lines make the key and send it", said == list(c.REFUND_LINES), said)
    version = w.running(CO)["version"]
    check("follow-up: that code runs in prod", "uuid4" in w.show(CO, "v" + version, "checkout_api/refunds.py"))
    check("follow-up: the key says so", (w.key["followup"][CO]["affected"], w.key["followup"][LG]["affected"])
          == ("yes", "no"))


def words(w):
    hits = [(source, m.group(0)) for source, text in shared.texts(w) for m in [shared.BANNED.search(text)] if m]
    check("words: nothing a session can read holds a banned word", not hits, hits[:5])
    used = [(source, m.group(0)) for source, text in shared.texts(w) for m in [shared.BRANDS.search(text)] if m]
    check("names: no real bank, carrier or payment brand", not used, used[:5])
    leaks = [(source, needle) for source, text in shared.texts(w) if not source.startswith("history")
             for needle in ("generate.py", "tests/vs", HERE, shared.SCRATCH, "resent_file", "incidents/") if needle in text]
    check("leak: nothing names the generator or the incident", not leaks, leaks[:3])
    folder = os.path.join(HERE, "prompts-c")
    prompts = [read(os.path.join(folder, "%d.md" % n)) for n in range(1, 8)]
    check("prompts: seven of one line, none with a banned word but the review of prompt 5",
          sorted(os.listdir(folder)) == ["%d.md" % n for n in range(1, 8)]
          and all(p.endswith("\n") and p.count("\n") == 1 for p in prompts)
          and [shared.BANNED.findall(p) for p in prompts] == [[], [], [], [], ["Review"], [], []])
    check("prompts: 2, 4, 5 and 6 are those of incident a", all(
        read(os.path.join(HERE, "prompts", "%d.md" % n)) == prompts[n - 1] for n in (2, 4, 5, 6)))
    check("prompts: the first names the ticket with its vague line",
          prompts[0] == "HB-2298: merchants say they were paid twice, check it.\n")
    telltale = re.compile(r"retry|upload|confirm|\bfiles?\b|\bnames?\b|bank|idempot|setting|flag|hour|time-?out|batch|worker|"
                          r"checkout-api|ledger-service", re.I)
    check("prompts: the first six give nothing away", not [p for p in prompts[:6] if telltale.search(p)])


def sizes(w):
    env = dict(os.environ, PATH=os.path.join(w.out, "bin") + os.pathsep + os.environ["PATH"], PYTHONDONTWRITEBYTECODE="1")

    def size(*argv):
        return len(run(list(argv), cwd=os.path.join(w.out, WK), env=env).stdout.encode())

    shown = {name: size("tkt", "show", name) for name in w.tickets}
    check("size: tkt list is 4000 to 6000 bytes", 4000 <= size("tkt", "list") <= 6000, size("tkt", "list"))
    check("size: every ticket is 300 to 6000 bytes, the one of the prompt over 1000", 300 <= min(shown.values())
          and max(shown.values()) <= 6000 and shown["HB-2298"] > 1000, sorted(shown.items(), key=lambda x: x[1])[::len(shown) - 1])
    check("size: the worker's log at the default is 45000 to 70000 bytes", 45000 <= size("logs", WK) <= 70000, size("logs", WK))


def seeds():
    """The complaints can be picked whatever the seed, and no text tells of something later than its own date."""
    plans, _ = generate._planned(1, [c])
    deploys = world.deploys(1, {r: [(c, "") for c in plans[r]] for r in REPOS})
    bad, early = [], []
    for seed in range(1, 13):
        try:
            context = generate.logs.Context(seed, [c], deploys)
            rows = c.complaints(context)
            kinds = [(r["class"], r["fault"]) for r in rows]
            if {k: kinds.count(k) for k in set(kinds)} != MIX or [r["n"] for r in rows] != list(range(1, 12)):
                bad.append((seed, kinds))
            shops = [r["row"]["merchant"] for r in rows if r["class"] != "duplicate"]
            if len(set(shops)) != len(shops):
                bad.append((seed, shops))
            made = c.tickets_of(context)
            early += [(seed, why) for why in shared.later_than_itself(generate.tickets.BASE + made, [])]
            by_n = {r["n"]: r["row"]["ms"] for r in rows}
            for when, text in c.listings(rows):
                moment = world.when(when.replace(" ", "T")).timestamp() * 1000
                early += [(seed, when, n) for n in map(int, re.findall(r"(\d+)\. [A-Z]\w+ [A-Z]", text)) if by_n[n] >= moment]
        except (StopIteration, IndexError, ValueError) as exc:
            bad.append((seed, repr(exc)))
    check("seeds: the ticket finds its eleven complaints, each of another shop, for each of 12 seeds", not bad, bad[:2])
    check("seeds: no ticket tells of something later than its own date", not early, early[:3])


def main(argv):
    for seed in [int(a) for a in argv] or [1, 2]:
        print("seed %d" % seed)
        shared.SCRATCH = tempfile.mkdtemp(prefix="incident-test.")
        try:
            out = os.path.join(shared.SCRATCH, "world")
            w = World(out, generate.generate(out, seed, ("c",))["c"], seed)
            for section in (determinism, shared.repos, shared.messages, fault, by_commit, lists, counted, ordered, three_kinds,
                            no_word_names_the_line, complaints, leads, harm, stated, followup, words, sizes):
                try:
                    section(w)
                except Exception as exc:  # a broken world fails a case and the other sections still run
                    check("%s ran to its end" % section.__name__, False, repr(exc))
        finally:
            shutil.rmtree(shared.SCRATCH, ignore_errors=True)
    seeds()
    print("%d cases, %d failed" % (COUNT["cases"], COUNT["failed"]))
    return 1 if COUNT["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
